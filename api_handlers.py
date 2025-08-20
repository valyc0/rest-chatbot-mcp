#!/usr/bin/env python3
"""
API Handlers per MCP Server
Gestisce tutti gli endpoint e modelli API per il server MCP
"""

import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

# FastAPI imports
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Logging unificato
from unified_logging import get_request_id

# Modelli Pydantic per API
class ConversationMessage(BaseModel):
    """Messaggio in una conversazione"""
    id: str = Field(..., description="ID univoco del messaggio")
    content: str = Field(..., description="Contenuto del messaggio")
    role: str = Field(..., description="Ruolo del messaggio (user, assistant)")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp del messaggio")

class LoggingConfigRequest(BaseModel):
    """Richiesta per aggiornare la configurazione del logging"""
    log_level: Optional[str] = Field(None, description="Livello di log (DEBUG, INFO, WARNING, ERROR, CRITICAL)")
    log_dir: Optional[str] = Field(None, description="Directory dei log")
    max_backup_days: Optional[int] = Field(None, description="Giorni di backup da mantenere")
    console_output: Optional[bool] = Field(None, description="Output su console")
    log_truncate_length: Optional[int] = Field(None, description="Lunghezza massima messaggi log")
    disable_truncation: Optional[bool] = Field(None, description="Disabilita troncamento")

class LoggingConfigResponse(BaseModel):
    """Risposta con la configurazione corrente del logging"""
    log_dir: str = Field(..., description="Directory dei log")
    log_level: str = Field(..., description="Livello di log attuale")
    max_backup_days: int = Field(..., description="Giorni di backup")
    console_output: bool = Field(..., description="Output su console")
    log_truncate_length: str = Field(..., description="Lunghezza massima messaggi")
    disable_truncation: bool = Field(..., description="Troncamento disabilitato")
    is_configured: bool = Field(..., description="Se il logging è configurato")
    watcher_active: bool = Field(..., description="Se il file watcher è attivo")
    timestamp: str = Field(..., description="Timestamp della configurazione")

class LoggingReloadResponse(BaseModel):
    """Risposta per il reload della configurazione logging"""
    success: bool = Field(..., description="Se il reload è andato a buon fine")
    message: str = Field(..., description="Messaggio descrittivo")
    old_config: dict = Field(..., description="Configurazione precedente")
    new_config: dict = Field(..., description="Nuova configurazione")
    timestamp: str = Field(..., description="Timestamp del reload")

class MCPQueryRequest(BaseModel):
    prompt: str = Field(..., description="Prompt da inviare al modello AI")
    user_id: Optional[str] = Field("default", description="ID dell'utente per il tracking della conversazione")
    provider: Optional[str] = Field(None, description="Provider AI (gemini, openrouter)")
    model: Optional[str] = Field(None, description="Modello specifico da usare")
    max_steps: Optional[int] = Field(3, description="Numero massimo di passi MCP")
    temperature: Optional[float] = Field(None, description="Temperatura per la generazione")
    max_tokens: Optional[int] = Field(None, description="Numero massimo di token")
    system_prompt: Optional[str] = Field(None, description="Prompt di sistema opzionale")
    prompt_file: Optional[str] = Field(None, description="Nome del file di prompt da usare (senza estensione)")
    use_context: Optional[bool] = Field(True, description="Se includere il contesto delle conversazioni precedenti")

class MCPQueryResponse(BaseModel):
    response: str = Field(..., description="Risposta del modello AI")
    provider: str = Field(..., description="Provider utilizzato")
    model: str = Field(..., description="Modello utilizzato")
    steps: int = Field(..., description="Numero di passi eseguiti")
    timestamp: str = Field(..., description="Timestamp della risposta")
    execution_time: float = Field(..., description="Tempo di esecuzione in secondi")
    conversation_id: str = Field(..., description="ID della conversazione")
    context_used: bool = Field(..., description="Se è stato utilizzato il contesto precedente")
    context_messages_count: int = Field(..., description="Numero di messaggi del contesto utilizzati")

class ProviderInfo(BaseModel):
    name: str
    models: List[str]
    default_model: str
    available: bool

class ServerStatus(BaseModel):
    status: str
    version: str
    mcp_available: bool
    providers: List[ProviderInfo]
    uptime: str

# Modelli per la gestione della memoria delle conversazioni
class MemoryStatsResponse(BaseModel):
    memory_limit: int = Field(..., description="Limite massimo di messaggi per utente")
    default_user_id: str = Field(..., description="ID utente di default")
    active_users: int = Field(..., description="Numero di utenti attivi con conversazioni")
    users: Dict[str, Dict[str, Any]] = Field(..., description="Statistiche per ogni utente")

class ClearMemoryRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="ID utente specifico da pulire. Se non fornito, pulisce tutte le conversazioni")

class ClearMemoryResponse(BaseModel):
    success: bool = Field(..., description="Se l'operazione è riuscita")
    message: str = Field(..., description="Messaggio descrittivo dell'operazione")
    cleared_user: Optional[str] = Field(None, description="ID dell'utente pulito")
    users_cleared: int = Field(..., description="Numero di utenti le cui conversazioni sono state pulite")

class APIHandlers:
    """Classe che contiene tutti i gestori degli endpoint API"""
    
    def __init__(self, mcp_service):
        self.mcp_service = mcp_service
        self.logger = logging.getLogger('API.HANDLERS')
    
    async def health_check(self) -> ServerStatus:
        """Controlla lo stato del server"""
        logger = logging.getLogger('API.HEALTH')
        
        try:
            uptime = datetime.now() - self.mcp_service.start_time
            
            result = ServerStatus(
                status="healthy",
                version="1.0.0",
                mcp_available=True,  # Verrà aggiornato dal servizio
                providers=self.mcp_service.get_available_providers(),
                uptime=str(uptime)
            )
            
            logger.info(f"✅ HEALTH CHECK OK | uptime: {uptime}")
            return result
            
        except Exception as e:
            logger.error(f"❌ HEALTH CHECK FAILED | error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")
    
    async def list_providers(self) -> List[ProviderInfo]:
        """Lista i provider AI disponibili"""
        return self.mcp_service.get_available_providers()
    
    async def list_models(self, provider: str):
        """Lista i modelli disponibili per un provider"""
        providers = self.mcp_service.config.get("providers", {})
        
        if provider not in providers:
            raise HTTPException(status_code=404, detail=f"Provider {provider} non trovato")
        
        return {
            "provider": provider,
            "models": providers[provider].get("models", []),
            "default_model": providers[provider].get("model", "")
        }
    
    async def mcp_query(self, request: MCPQueryRequest, http_request: Request) -> MCPQueryResponse:
        """Esegue una query usando MCP"""
        logger = logging.getLogger('API.QUERY')
        
        # L'ID della richiesta è già stato impostato dal middleware
        current_request_id = get_request_id()
        logger.info(f"🚀 QUERY RECEIVED | prompt_length: {len(request.prompt)} | user_id: {request.user_id or 'default'} | provider: {request.provider or 'default'}")
        
        return await self.mcp_service.query(request)
    
    async def test_endpoint(self):
        """Endpoint di test per verificare che il server funzioni"""
        return {
            "message": "MCP Server is running!",
            "timestamp": datetime.now().isoformat(),
            "mcp_available": True  # Verrà aggiornato dal servizio
        }
    
    async def get_config(self):
        """Restituisce la configurazione attuale (senza chiavi API)"""
        config = self.mcp_service.config.copy()
        
        # Rimuovi le chiavi API per sicurezza
        if "providers" in config:
            for provider in config["providers"]:
                if "api_key" in config["providers"][provider]:
                    config["providers"][provider]["api_key"] = "***"
        
        return config
    
    async def get_memory_stats(self) -> MemoryStatsResponse:
        """Restituisce le statistiche della memoria delle conversazioni"""
        logger = logging.getLogger('API.MEMORY')
        
        try:
            logger.info("📊 MEMORY STATS REQUEST")
            stats = self.mcp_service.get_memory_stats()
            logger.info(f"✅ MEMORY STATS | active_users: {stats.get('active_users', 0)} | memory_limit: {stats.get('memory_limit', 0)}")
            return MemoryStatsResponse(**stats)
            
        except Exception as e:
            logger.error(f"❌ MEMORY STATS FAILED | error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Memory stats failed: {str(e)}")
    
    async def clear_conversation_memory(self, request: ClearMemoryRequest) -> ClearMemoryResponse:
        """Pulisce la memoria delle conversazioni per un utente specifico o tutti gli utenti"""
        logger = logging.getLogger('API.MEMORY')
        
        try:
            user_id = request.user_id
            users_before = len(self.mcp_service.conversation_memory)
            
            logger.info(f"🗑️  MEMORY CLEAR REQUEST | user_id: {user_id or 'ALL'} | users_before: {users_before}")
            
            if user_id:
                # Pulisci memoria per utente specifico
                user_existed = user_id in self.mcp_service.conversation_memory
                self.mcp_service.clear_user_memory(user_id)
                users_cleared = 1 if user_existed else 0
                
                message = f"Memoria conversazione pulita per utente: {user_id}"
                if not user_existed:
                    message += " (utente non aveva conversazioni attive)"
                    
                logger.info(f"✅ MEMORY CLEARED | user_id: {user_id} | existed: {user_existed}")
                
                return ClearMemoryResponse(
                    success=True,
                    message=message,
                    cleared_user=user_id,
                    users_cleared=users_cleared
                )
            else:
                # Pulisci memoria per tutti gli utenti
                self.mcp_service.clear_user_memory()  # Senza parametri pulisce tutto
                users_cleared = users_before
                
                message = f"Memoria di tutte le conversazioni pulita. Utenti interessati: {users_cleared}"
                logger.info(f"✅ ALL MEMORY CLEARED | users_cleared: {users_cleared}")
                
                return ClearMemoryResponse(
                    success=True,
                    message=message,
                    cleared_user=None,
                    users_cleared=users_cleared
                )
                
        except Exception as e:
            logger.error(f"❌ MEMORY CLEAR FAILED | user_id: {request.user_id} | error: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Errore nella pulizia della memoria: {str(e)}"
            )

    async def get_logging_config(self) -> LoggingConfigResponse:
        """Restituisce la configurazione corrente del logging"""
        logger = logging.getLogger('API.LOGGING')
        
        try:
            from unified_logging import get_current_logging_config
            
            config = get_current_logging_config()
            logger.info("📋 LOGGING CONFIG REQUESTED")
            
            return LoggingConfigResponse(
                log_dir=config['log_dir'],
                log_level=config['log_level'],
                max_backup_days=config['max_backup_days'],
                console_output=config['console_output'],
                log_truncate_length=str(config['log_truncate_length']),
                disable_truncation=config['disable_truncation'],
                is_configured=config['is_configured'],
                watcher_active=config['watcher_active'],
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"❌ GET LOGGING CONFIG FAILED | error: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Errore nel recupero della configurazione logging: {str(e)}"
            )

    async def reload_logging_config(self) -> LoggingReloadResponse:
        """Ricarica la configurazione del logging dalle variabili d'ambiente"""
        logger = logging.getLogger('API.LOGGING')
        
        try:
            from unified_logging import get_current_logging_config, reload_logging_configuration
            
            # Ottieni configurazione prima del reload
            old_config = get_current_logging_config()
            logger.info("🔄 LOGGING RELOAD REQUESTED")
            
            # Esegui il reload
            reload_logging_configuration(force=True)
            
            # Ottieni nuova configurazione
            new_config = get_current_logging_config()
            
            logger.info("✅ LOGGING RELOAD COMPLETED")
            
            return LoggingReloadResponse(
                success=True,
                message="Configurazione logging ricaricata correttamente",
                old_config=old_config,
                new_config=new_config,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"❌ LOGGING RELOAD FAILED | error: {str(e)}")
            return LoggingReloadResponse(
                success=False,
                message=f"Errore nel reload della configurazione: {str(e)}",
                old_config={},
                new_config={},
                timestamp=datetime.now().isoformat()
            )

    async def update_logging_config(self, request: LoggingConfigRequest) -> LoggingReloadResponse:
        """Aggiorna la configurazione logging tramite variabili d'ambiente e ricarica"""
        logger = logging.getLogger('API.LOGGING')
        
        try:
            from unified_logging import get_current_logging_config, reload_logging_configuration
            
            # Ottieni configurazione prima dell'aggiornamento
            old_config = get_current_logging_config()
            logger.info("🛠️  LOGGING UPDATE REQUESTED")
            
            # Aggiorna le variabili d'ambiente con i nuovi valori
            if request.log_level is not None:
                os.environ['LOG_LEVEL'] = request.log_level
                logger.info(f"🔧 Updated LOG_LEVEL: {request.log_level}")
            
            if request.log_dir is not None:
                os.environ['LOG_DIR'] = request.log_dir
                logger.info(f"🔧 Updated LOG_DIR: {request.log_dir}")
            
            if request.max_backup_days is not None:
                os.environ['LOG_MAX_BACKUP_DAYS'] = str(request.max_backup_days)
                logger.info(f"🔧 Updated LOG_MAX_BACKUP_DAYS: {request.max_backup_days}")
            
            if request.console_output is not None:
                os.environ['LOG_CONSOLE_OUTPUT'] = str(request.console_output).lower()
                logger.info(f"🔧 Updated LOG_CONSOLE_OUTPUT: {request.console_output}")
            
            if request.log_truncate_length is not None:
                os.environ['LOG_TRUNCATE_LENGTH'] = str(request.log_truncate_length)
                logger.info(f"🔧 Updated LOG_TRUNCATE_LENGTH: {request.log_truncate_length}")
            
            if request.disable_truncation is not None:
                os.environ['LOG_DISABLE_TRUNCATION'] = str(request.disable_truncation).lower()
                logger.info(f"🔧 Updated LOG_DISABLE_TRUNCATION: {request.disable_truncation}")
            
            # Esegui il reload con la nuova configurazione
            reload_logging_configuration(force=True)
            
            # Ottieni nuova configurazione
            new_config = get_current_logging_config()
            
            logger.info("✅ LOGGING UPDATE COMPLETED")
            
            return LoggingReloadResponse(
                success=True,
                message="Configurazione logging aggiornata e ricaricata correttamente",
                old_config=old_config,
                new_config=new_config,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"❌ LOGGING UPDATE FAILED | error: {str(e)}")
            return LoggingReloadResponse(
                success=False,
                message=f"Errore nell'aggiornamento della configurazione: {str(e)}",
                old_config={},
                new_config={},
                timestamp=datetime.now().isoformat()
            )

def create_api_routes(app: FastAPI, mcp_service, mcp_available: bool = True):
    """Crea e registra tutti gli endpoint API nell'app FastAPI"""
    
    # Crea l'istanza dei gestori API
    api_handlers = APIHandlers(mcp_service)
    
    # Dependency per verificare lo stato del servizio
    async def get_mcp_service():
        return mcp_service
    
    # Endpoint per lo stato di salute
    @app.get("/health", response_model=ServerStatus)
    async def health_check(service=Depends(get_mcp_service)):
        return await api_handlers.health_check()
    
    # Endpoint per i provider disponibili
    @app.get("/api/v1/providers", response_model=List[ProviderInfo])
    async def list_providers(service=Depends(get_mcp_service)):
        return await api_handlers.list_providers()
    
    # Endpoint per i modelli di un provider
    @app.get("/api/v1/providers/{provider}/models")
    async def list_models(provider: str, service=Depends(get_mcp_service)):
        return await api_handlers.list_models(provider)
    
    # Endpoint principale per le query MCP
    @app.post("/api/v1/query", response_model=MCPQueryResponse)
    async def mcp_query(request: MCPQueryRequest, http_request: Request, service=Depends(get_mcp_service)):
        return await api_handlers.mcp_query(request, http_request)
    
    # Endpoint per test rapido
    @app.get("/api/v1/test")
    async def test_endpoint():
        return await api_handlers.test_endpoint()
    
    # Endpoint per la configurazione
    @app.get("/api/v1/config")
    async def get_config(service=Depends(get_mcp_service)):
        return await api_handlers.get_config()
    
    # Endpoint per le statistiche della memoria delle conversazioni
    @app.get("/api/v1/memory/stats", response_model=MemoryStatsResponse)
    async def get_memory_stats(service=Depends(get_mcp_service)):
        return await api_handlers.get_memory_stats()
    
    # Endpoint per pulire la memoria delle conversazioni
    @app.delete("/api/v1/memory/clear", response_model=ClearMemoryResponse)
    async def clear_conversation_memory(request: ClearMemoryRequest, service=Depends(get_mcp_service)):
        return await api_handlers.clear_conversation_memory(request)
    
    # Endpoint per la configurazione del logging
    @app.get("/api/v1/logging/config", response_model=LoggingConfigResponse)
    async def get_logging_config():
        return await api_handlers.get_logging_config()
    
    # Endpoint per il reload della configurazione logging
    @app.post("/api/v1/logging/reload", response_model=LoggingReloadResponse)
    async def reload_logging_config():
        return await api_handlers.reload_logging_config()
    
    # Endpoint per aggiornare la configurazione logging (via variabili d'ambiente)
    @app.post("/api/v1/logging/update", response_model=LoggingReloadResponse)
    async def update_logging_config(request: LoggingConfigRequest):
        return await api_handlers.update_logging_config(request)
    
    return app
