#!/usr/bin/env python3
"""
MCP Server con supporto per Gemini e OpenRouter
Server HTTP che espone API per interagire con MCP usando diversi provider AI
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import traceback
from collections import defaultdict, deque

# FastAPI imports
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Environment and utilities
from dotenv import load_dotenv

# Caricate le variabili d'ambiente
load_dotenv()

# Configurazione sistema di logging unificato
from unified_logging import (
    setup_unified_logging,
    RequestLogger,
    generate_request_id,
    set_request_id,
    get_request_id,
    log_http_request,
    log_http_response,
    log_mcp_operation,
    ensure_unified_logging,
    start_env_file_watcher,
    stop_env_file_watcher
)

# Middleware HTTP unificato
from unified_http_middleware import UnifiedHTTPLoggingMiddleware

# Importazioni moduli personalizzati
from custom_llm_models import OpenRouterLLM, create_llm_instance
from api_handlers import create_api_routes, MCPQueryRequest, MCPQueryResponse, ProviderInfo

# Inizializza il sistema di logging unificato
logging_setup = ensure_unified_logging()

logger = logging.getLogger('MCP.SERVER')

# Importazioni MCP e LangChain
try:
    from mcp_use import MCPAgent, MCPClient
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.language_models.chat_models import BaseChatModel
    MCP_AVAILABLE = True
    logger.info("MCP e LangChain disponibili")
except ImportError as e:
    logger.error(f"MCP o LangChain non disponibili: {e}")
    MCP_AVAILABLE = False

# Importazioni aggiuntive per connessioni HTTP/SSE
import aiohttp
from urllib.parse import urljoin, urlparse

# Servizio MCP principale

# Servizio MCP principale
class MCPService:
    """Servizio per gestire operazioni MCP con supporto multi-provider"""
    
    def __init__(self, config_file: str = "mcp_config.json"):
        self.client = None
        self.agent = None
        self.llm = None
        self.initialized = False
        self.config_file = config_file
        self.config = self._load_config()
        self.start_time = datetime.now()
        
        # Tracciamento del provider e modello attualmente inizializzati
        self.current_provider = None
        self.current_model = None
        
        # Tracciamento dell'ultimo utente per reset automatico
        self.last_user_id = None
        
        # Sistema di memoria per conversazioni per utente
        # Struttura: {user_id: deque([{role, content, timestamp}], maxlen=limit)}
        self.conversation_memory = defaultdict(lambda: deque(
            maxlen=int(os.getenv('CONVERSATION_MEMORY_LIMIT', 30))
        ))
        self.memory_limit = int(os.getenv('CONVERSATION_MEMORY_LIMIT', 30))
        self.default_user_id = os.getenv('DEFAULT_USER_ID', 'default')
        
        logger.info(f"Sistema memoria conversazioni inizializzato - Limite: {self.memory_limit} messaggi per utente")
        
    def _load_config(self) -> Dict[str, Any]:
        """Carica la configurazione dal file JSON"""
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Config file {self.config_file} not found")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing config file: {e}")
            return {}
    
    def _load_prompt_from_file(self, prompt_name: str) -> Optional[str]:
        """Carica un prompt da file nella directory prompts/"""
        prompt_file = f"prompts/{prompt_name}.txt"
        try:
            if os.path.exists(prompt_file):
                with open(prompt_file, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    logger.info(f"Prompt caricato da file: {prompt_file}")
                    return content
            else:
                logger.debug(f"File prompt non trovato: {prompt_file}")
                return None
        except Exception as e:
            logger.error(f"Errore nel caricamento del prompt da {prompt_file}: {e}")
            return None
    
    def _add_message_to_memory(self, user_id: str, role: str, content: str):
        """Aggiunge un messaggio alla memoria dell'utente"""
        if not user_id:
            user_id = self.default_user_id
            
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        }
        
        # Aggiunge alla deque che automaticamente mantiene il limite
        self.conversation_memory[user_id].append(message)
        
        logger.debug(f"Messaggio aggiunto alla memoria per utente {user_id}. "
                    f"Messaggi totali: {len(self.conversation_memory[user_id])}")
    
    def _get_conversation_context(self, user_id: str) -> List[Dict[str, str]]:
        """Recupera il contesto delle conversazioni per un utente"""
        if not user_id:
            user_id = self.default_user_id
            
        messages = list(self.conversation_memory.get(user_id, []))
        
        logger.debug(f"Recuperati {len(messages)} messaggi dal contesto per utente {user_id}")
        return messages
    
    def _build_context_prompt(self, user_id: str, current_prompt: str) -> str:
        """Costruisce un prompt includendo il contesto delle conversazioni precedenti"""
        context_messages = self._get_conversation_context(user_id)
        
        if not context_messages:
            logger.debug("Nessun contesto precedente trovato")
            return current_prompt
        
        # Costruisce il contesto
        context_parts = ["=== CONTESTO CONVERSAZIONE PRECEDENTE ==="]
        
        for msg in context_messages:
            role_label = "UTENTE" if msg["role"] == "user" else "ASSISTENTE"
            context_parts.append(f"{role_label}: {msg['content']}")
        
        context_parts.extend([
            "=== FINE CONTESTO ===",
            "",
            f"DOMANDA CORRENTE: {current_prompt}"
        ])
        
        context_prompt = "\n".join(context_parts)
        
        logger.debug(f"Contesto costruito con {len(context_messages)} messaggi precedenti")
        return context_prompt
    
    def clear_user_memory(self, user_id: str = None):
        """Pulisce la memoria delle conversazioni per un utente specifico o tutti"""
        if user_id:
            if user_id in self.conversation_memory:
                # Rimuovi completamente la chiave dal defaultdict invece di svuotare solo la deque
                del self.conversation_memory[user_id]
                logger.info(f"Memoria cancellata per utente: {user_id}")
            else:
                logger.info(f"Nessuna memoria trovata per utente: {user_id}")
        else:
            self.conversation_memory.clear()
            logger.info("Memoria di tutte le conversazioni cancellata")
        
        # IMPORTANTE: Ricrea l'MCPAgent per resettare anche la sua memoria interna
        self._reset_mcp_agent()
    
    def _check_and_reset_for_user_change(self, user_id: str):
        """Resetta l'MCPAgent se è cambiato l'utente rispetto all'ultima query"""
        if not user_id:
            user_id = self.default_user_id
            
        if self.last_user_id is not None and self.last_user_id != user_id:
            logger.info(f"🔄 CAMBIO UTENTE rilevato: {self.last_user_id} -> {user_id}")
            logger.info("🔄 Resetting MCPAgent per isolamento tra utenti...")
            self._reset_mcp_agent()
        
        self.last_user_id = user_id
    
    def _reset_mcp_agent(self):
        """Reset della memoria dell'MCPAgent senza ricreare la connessione MCP"""
        if MCP_AVAILABLE and hasattr(self, 'agent') and self.agent is not None:
            try:
                logger.info("🔄 Reset memoria MCPAgent mantenendo connessione MCP esistente")
                
                # Reset della memoria interna dell'agent senza ricreare il client
                if hasattr(self.agent, 'reset') and callable(getattr(self.agent, 'reset')):
                    self.agent.reset()
                    logger.info("✅ Memoria MCPAgent resettata tramite metodo reset()")
                elif hasattr(self.agent, 'memory') and hasattr(self.agent.memory, 'clear'):
                    self.agent.memory.clear()
                    logger.info("✅ Memoria MCPAgent resettata tramite memory.clear()")
                elif hasattr(self.agent, 'chat_history'):
                    self.agent.chat_history.clear()
                    logger.info("✅ Memoria MCPAgent resettata tramite chat_history.clear()")
                else:
                    # Fallback: ricrea solo l'agent con client esistente
                    logger.info("🔄 Fallback: ricreo MCPAgent con client esistente")
                    self.agent = MCPAgent(llm=self.llm, client=self.client)
                    logger.info("✅ MCPAgent ricreato con client esistente")
                
            except Exception as e:
                logger.error(f"❌ Errore nel reset memoria MCP: {e}")
                logger.error(traceback.format_exc())
        else:
            logger.warning("⚠️  Impossibile resettare MCP: agent non inizializzato")
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Restituisce statistiche sulla memoria delle conversazioni"""
        # Filtra automaticamente gli utenti con deque vuote per sicurezza
        active_memory = {user_id: messages for user_id, messages in self.conversation_memory.items() if messages}
        
        stats = {
            "memory_limit": self.memory_limit,
            "default_user_id": self.default_user_id,
            "active_users": len(active_memory),
            "users": {}
        }
        
        for user_id, messages in active_memory.items():
            stats["users"][user_id] = {
                "message_count": len(messages),
                "last_message_time": messages[-1]["timestamp"] if messages else None
            }
        
        return stats
    
    def get_available_providers(self) -> List[ProviderInfo]:
        """Restituisce la lista dei provider disponibili"""
        providers = []
        
        for provider_name, provider_config in self.config.get("providers", {}).items():
            # Verifica se il provider è disponibile
            available = False
            
            if provider_name == "gemini":
                api_key = os.getenv('GOOGLE_API_KEY') or provider_config.get('api_key')
                available = bool(api_key and MCP_AVAILABLE)
            elif provider_name == "openrouter":
                api_key = os.getenv('OPENROUTER_API_KEY') or provider_config.get('api_key')
                available = bool(api_key and MCP_AVAILABLE)
            
            providers.append(ProviderInfo(
                name=provider_name,
                models=provider_config.get('models', []),
                default_model=provider_config.get('model', ''),
                available=available
            ))
        
        return providers
    
    def _create_mcp_client(self):
        """Crea il client MCP appropriato basato sulla configurazione"""
        try:
            # Controlla se ci sono server con URL (per 1MCP Agent)
            mcp_servers = self.config.get("mcpServers", {})
            
            # Cerca server con URL (connessioni HTTP/SSE)
            for server_name, server_config in mcp_servers.items():
                if server_config.get("disabled", False):
                    continue
                    
                if "url" in server_config:
                    url = server_config["url"]
                    
                    logger.info(f"Configurando client HTTP per server: {server_name} -> {url}")
                    
                    # Usa il formato corretto per mcp-use con HTTP/SSE
                    config_dict = {
                        "mcpServers": {
                            server_name: {
                                "url": url
                            }
                        }
                    }
                    
                    # Aggiungi headers se presenti
                    if "headers" in server_config:
                        config_dict["mcpServers"][server_name]["headers"] = server_config["headers"]
                    
                    logger.info(f"Creando client MCP con configurazione: {config_dict}")
                    return MCPClient.from_dict(config_dict)
            
            # Se non ci sono server con URL, usa il client tradizionale
            if not os.path.exists(self.config_file):
                logger.warning(f"File di configurazione MCP non trovato: {self.config_file}")
                return MCPClient()
            else:
                logger.info("Usando client MCP tradizionale")
                return MCPClient.from_config_file(self.config_file)
                
        except Exception as e:
            logger.error(f"Errore nella creazione del client MCP: {e}")
            return MCPClient()  # Fallback a client vuoto
    
    async def _initialize_mcp_server(self):
        """Inizializza il server MCP una sola volta (indipendente dal modello)"""
        if not MCP_AVAILABLE:
            logger.error("MCP non disponibile. Installare con: pip install mcp-use langchain-openai langchain-google-genai")
            return False
            
        try:
            # Inizializza solo il client MCP (server-side)
            logger.info("Inizializzazione server MCP...")
            self.client = self._create_mcp_client()
            logger.info("Server MCP inizializzato con successo")
            return True
            
        except Exception as e:
            logger.error(f"Errore durante l'inizializzazione del server MCP: {e}")
            logger.error(traceback.format_exc())
            return False

    async def _configure_llm_model(self, provider: str = None, model: str = None):
        """Configura o riconfigura il modello LLM senza reinizializzare il server MCP"""
        try:
            # Usa provider e modello dalla configurazione o dai parametri
            provider = provider or self.config.get("default_provider", "gemini")
            
            if provider not in self.config.get("providers", {}):
                logger.error(f"Provider {provider} non configurato")
                return False
                
            provider_config = self.config["providers"][provider]
            model = model or provider_config.get("model")
            
            # Configura il modello LLM usando la factory function
            logger.debug(f"Configurazione LLM per provider: {provider}")
            
            self.llm = create_llm_instance(provider, provider_config, model)
            logger.debug(f"LLM creato: {type(self.llm).__name__} con modello: {model}")
            
            # Ricrea l'agent MCP solo con il nuovo LLM (riutilizza il client esistente)
            logger.debug("Riconfigurazione MCPAgent con nuovo LLM")
            if MCP_AVAILABLE:
                self.agent = MCPAgent(llm=self.llm, client=self.client)
            else:
                logger.error("MCP non disponibile per la creazione dell'agent")
                return False
            
            # Salva i valori correnti quando chiamato direttamente per riconfigurazione
            if hasattr(self, 'initialized') and self.initialized:
                self._current_provider = provider
                self._current_model = model
            
            logger.info(f"Modello LLM configurato: provider={provider}, model={model}")
            logger.debug(f"Tipo LLM finale: {type(self.llm).__name__}")
            return True
            
        except Exception as e:
            logger.error(f"Errore durante la configurazione del modello LLM: {e}")
            logger.error(traceback.format_exc())
            return False

    async def initialize(self, provider: str = None, model: str = None):
        """Inizializza il servizio MCP (server + modello)"""
        try:
            # Inizializza il server MCP solo se non già fatto
            if not hasattr(self, 'client') or self.client is None:
                mcp_success = await self._initialize_mcp_server()
                if not mcp_success:
                    return False
            
            # Configura il modello LLM
            llm_success = await self._configure_llm_model(provider, model)
            if not llm_success:
                return False
            
            # Salva i valori correnti per il tracking delle modifiche
            self._current_provider = provider or self.config.get("default_provider", "gemini")
            self._current_model = model or self.config.get("providers", {}).get(self._current_provider, {}).get("model")
                
            self.initialized = True
            logger.info(f"MCP Service completamente inizializzato con provider={self._current_provider}, model={self._current_model}")
            return True
            
        except Exception as e:
            logger.error(f"Errore durante l'inizializzazione: {e}")
            logger.error(traceback.format_exc())
            return False
    
    async def query(self, request: MCPQueryRequest) -> MCPQueryResponse:
        """Esegue una query usando MCP con logging unificato"""
        
        # Usa il RequestLogger per tracciare tutta l'operazione
        with RequestLogger("MCP_QUERY", get_request_id()) as req_logger:
            
            # Determina user_id (usa default se non specificato)
            user_id = request.user_id or self.default_user_id
            
            # IMPORTANTE: Controlla se è cambiato l'utente e resetta l'agent se necessario
            self._check_and_reset_for_user_change(user_id)
            
            # Determina provider e modello che verranno utilizzati
            target_provider = request.provider or self.config.get("default_provider", "unknown")
            target_model = request.model or self.config.get("providers", {}).get(target_provider, {}).get("model", "unknown")
            
            # Log dei parametri della richiesta
            req_logger.log_step("QUERY_PARAMS", {
                "user_id": user_id,
                "provider": target_provider,
                "model": target_model,
                "max_steps": request.max_steps,
                "temperature": request.temperature,
                "use_context": request.use_context,
                "prompt_length": len(request.prompt)
            })
            
            req_logger.log_data("ORIGINAL_PROMPT", request.prompt)
            
            try:
                # ================== INIZIALIZZAZIONE MCP ==================
                # Il server MCP viene inizializzato solo una volta e riutilizzato
                if not self.initialized:
                    req_logger.log_step("MCP_INITIALIZATION_START", {
                        "provider": target_provider,
                        "model": target_model,
                        "first_initialization": True
                    })
                    
                    init_start = datetime.now()
                    success = await self.initialize(request.provider, request.model)
                    init_time = (datetime.now() - init_start).total_seconds()
                    
                    if not success:
                        req_logger.log_step("MCP_INITIALIZATION_FAILED", level="ERROR")
                        raise HTTPException(status_code=500, detail="Impossibile inizializzare il servizio MCP")
                    
                    req_logger.log_timing("MCP_INITIALIZATION", init_time)
                    req_logger.log_step("MCP_INITIALIZATION_SUCCESS")
                else:
                    # Server MCP già inizializzato, verifica se serve cambiare modello/provider
                    req_logger.log_step("MCP_REUSE_EXISTING", {
                        "provider": target_provider,
                        "model": target_model,
                        "mcp_already_initialized": True
                    })
                    
                    # Verifica se il provider/modello richiesto è diverso da quello attuale
                    need_reconfigure = False
                    current_provider = getattr(self, '_current_provider', None)
                    current_model = getattr(self, '_current_model', None)
                    
                    if request.provider and request.provider != current_provider:
                        need_reconfigure = True
                        req_logger.log_step("PROVIDER_CHANGE_DETECTED", {
                            "from": current_provider,
                            "to": request.provider
                        })
                    
                    if request.model and request.model != current_model:
                        need_reconfigure = True
                        req_logger.log_step("MODEL_CHANGE_DETECTED", {
                            "from": current_model, 
                            "to": request.model
                        })
                    
                    # Riconfigura solo il modello LLM se necessario (non il server MCP)
                    if need_reconfigure:
                        req_logger.log_step("RECONFIGURING_LLM_ONLY", {
                            "new_provider": request.provider,
                            "new_model": request.model
                        })
                        
                        reconfig_start = datetime.now()
                        llm_success = await self._configure_llm_model(request.provider, request.model)
                        reconfig_time = (datetime.now() - reconfig_start).total_seconds()
                        
                        if not llm_success:
                            req_logger.log_step("LLM_RECONFIGURATION_FAILED", level="ERROR")
                            raise HTTPException(status_code=500, detail="Impossibile riconfigurare il modello LLM")
                        
                        # Aggiorna i valori correnti
                        self._current_provider = request.provider or target_provider
                        self._current_model = request.model or target_model
                        
                        req_logger.log_timing("LLM_RECONFIGURATION", reconfig_time)
                        req_logger.log_step("LLM_RECONFIGURATION_SUCCESS")
                
                # Log del modello configurato
                model_info = {}
                if hasattr(self.llm, 'model'):
                    model_info['configured_model'] = self.llm.model
                elif hasattr(self.llm, 'model_name'):
                    model_info['configured_model'] = self.llm.model_name
                model_info['llm_type'] = type(self.llm).__name__
                
                req_logger.log_step("LLM_CONFIG", model_info)
                
                # ================== PREPARAZIONE PROMPT ==================
                req_logger.log_step("PROMPT_PREPARATION_START")
                prep_start = datetime.now()
                
                # Prepara il prompt di sistema
                system_prompt = request.system_prompt
                
                # Caricamento prompt da file
                if request.prompt_file:
                    req_logger.log_step("LOADING_PROMPT_FILE", {"file": request.prompt_file})
                    file_prompt = self._load_prompt_from_file(request.prompt_file)
                    if file_prompt:
                        system_prompt = file_prompt
                        req_logger.log_step("PROMPT_FILE_LOADED", {"file": f"{request.prompt_file}.txt"})
                    else:
                        req_logger.log_step("PROMPT_FILE_NOT_FOUND", {"file": f"{request.prompt_file}.txt"}, "WARNING")
                
                # Prompt di default
                elif not system_prompt:
                    default_prompt = self._load_prompt_from_file("default")
                    if default_prompt:
                        system_prompt = default_prompt
                        req_logger.log_step("DEFAULT_PROMPT_LOADED")
                
                # Gestione del contesto delle conversazioni
                context_used = False
                context_messages_count = 0
                query_text = request.prompt
                context_messages = []
                
                if request.use_context:
                    req_logger.log_step("CONTEXT_BUILDING_START")
                    context_messages = self._get_conversation_context(user_id)
                    if context_messages:
                        query_text = self._build_context_prompt(user_id, request.prompt)
                        context_used = True
                        context_messages_count = len(context_messages)
                        req_logger.log_step("CONTEXT_APPLIED", {
                            "messages_count": context_messages_count,
                            "user_id": user_id
                        })
                    else:
                        req_logger.log_step("NO_CONTEXT_FOUND", {"user_id": user_id})
                
                # Aggiungi system prompt
                if system_prompt:
                    query_text = f"System: {system_prompt}\n\nUser: {query_text}"
                    req_logger.log_step("SYSTEM_PROMPT_APPLIED")
                    req_logger.log_data("SYSTEM_PROMPT", system_prompt)
                
                prep_time = (datetime.now() - prep_start).total_seconds()
                req_logger.log_timing("PROMPT_PREPARATION", prep_time, {
                    "final_length": len(query_text),
                    "context_messages": context_messages_count
                })
                
                req_logger.log_data("FINAL_QUERY", query_text)
                
                # Salva la domanda dell'utente nella memoria
                self._add_message_to_memory(user_id, "user", request.prompt)
                req_logger.log_step("MEMORY_UPDATED", {"role": "user", "user_id": user_id})
                
                # ================== ESECUZIONE QUERY MCP ==================
                req_logger.log_step("MCP_EXECUTION_START", {
                    "max_steps": request.max_steps or self.config.get("max_steps", 3),
                    "agent_type": type(self.agent).__name__
                })
                
                query_start = datetime.now()
                
                # Esegui la query MCP
                result = await self.agent.run(
                    query=query_text,
                    max_steps=request.max_steps or self.config.get("max_steps", 3)
                )
                
                query_time = (datetime.now() - query_start).total_seconds()
                
                req_logger.log_timing("MCP_EXECUTION", query_time, {
                    "response_length": len(result),
                    "max_steps": request.max_steps or self.config.get("max_steps", 3)
                })
                
                req_logger.log_data("MCP_RESULT", result)
                
                # Salva la risposta dell'assistente nella memoria
                self._add_message_to_memory(user_id, "assistant", result)
                req_logger.log_step("MEMORY_UPDATED", {"role": "assistant", "user_id": user_id})
                
                # ================== PREPARAZIONE RISPOSTA ==================
                used_provider = request.provider or self.config.get("default_provider", "unknown")
                used_model = request.model or self.config.get("providers", {}).get(used_provider, {}).get("model", "unknown")
                
                req_logger.log_step("RESPONSE_PREPARATION", {
                    "provider_used": used_provider,
                    "model_used": used_model,
                    "context_used": context_used,
                    "context_messages_count": context_messages_count
                })
                
                response = MCPQueryResponse(
                    response=result,
                    provider=used_provider,
                    model=used_model,
                    steps=request.max_steps or self.config.get("max_steps", 3),
                    timestamp=datetime.now().isoformat(),
                    execution_time=query_time,
                    conversation_id=user_id,
                    context_used=context_used,
                    context_messages_count=context_messages_count
                )
                
                req_logger.log_step("QUERY_SUCCESS", {
                    "total_execution_time": query_time,
                    "response_length": len(result)
                })
                
                return response
                
            except HTTPException:
                # Rilancia HTTPException così come sono
                raise
            except Exception as e:
                req_logger.log_step("QUERY_ERROR", {
                    "error_type": type(e).__name__,
                    "error_message": str(e)
                }, "ERROR")
                
                # Log stack trace completo
                import traceback
                stack_trace = traceback.format_exc()
                req_logger.log_data("STACK_TRACE", stack_trace, truncate=1000)
                
                raise HTTPException(status_code=500, detail=f"Errore durante l'esecuzione: {str(e)}")

# Inizializza il servizio MCP
mcp_service = MCPService()

# Crea l'app FastAPI
app = FastAPI(
    title="MCP Server",
    description="Server HTTP per interagire con MCP usando Gemini e OpenRouter",
    version="1.0.0"
)

# Aggiungi middleware per logging HTTP unificato
app.add_middleware(UnifiedHTTPLoggingMiddleware)

# Aggiungi CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registra tutti gli endpoint API
create_api_routes(app, mcp_service, MCP_AVAILABLE)

if __name__ == "__main__":
    # Configurazione del server
    host = os.getenv('MCP_SERVER_HOST', '0.0.0.0')
    port = int(os.getenv('MCP_SERVER_PORT', 8000))
    debug = os.getenv('MCP_SERVER_DEBUG', 'true').lower() == 'true'
    
    logger.info(f"Avvio MCP Server su {host}:{port}")
    logger.info(f"MCP disponibile: {MCP_AVAILABLE}")
    
    # Avvia il monitoraggio del file .env per hot reload automatico
    try:
        start_env_file_watcher(".env")
        logger.info("👁️  File watcher per .env avviato - hot reload attivo")
    except Exception as e:
        logger.warning(f"⚠️  Impossibile avviare file watcher: {e}")
        logger.warning("🔄 Hot reload disabilitato - usa endpoint API per reload manuale")
    
    # Avvia il server
    uvicorn.run(
        "mcp_server:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info" if debug else "warning"
    )
