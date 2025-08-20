#!/usr/bin/env python3
"""
Custom LLM Models per MCP Server
Contiene implementazioni personalizzate dei modelli LLM
"""

import os
import logging
from typing import Dict, Any, Optional, List

import requests
from pydantic import BaseModel, Field

# LangChain imports
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.callbacks.manager import CallbackManagerForLLMRun

logger = logging.getLogger('MCP.LLM')

# Implementazione OpenRouter LLM personalizzata
class OpenRouterLLM(BaseChatModel):
    """Wrapper per OpenRouter API compatibile con LangChain"""
    
    model: str = Field(description="Nome del modello OpenRouter")
    api_key: str = Field(description="Chiave API OpenRouter")
    base_url: str = Field(default="https://openrouter.ai/api/v1", description="URL base API")
    temperature: float = Field(default=0.7, description="Temperatura per la generazione")
    max_tokens: int = Field(default=4000, description="Numero massimo di token")
    
    class Config:
        arbitrary_types_allowed = True
    
    @property
    def model_name(self) -> str:
        """Proprietà per compatibilità con LangChain"""
        return self.model
    
    @property
    def _llm_type(self) -> str:
        return "openrouter"
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Genera una risposta usando OpenRouter API"""
        
        # Converte i messaggi in formato OpenRouter
        formatted_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                formatted_messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                formatted_messages.append({"role": "assistant", "content": msg.content})
            elif isinstance(msg, SystemMessage):
                formatted_messages.append({"role": "system", "content": msg.content})
            else:
                # Fallback per altri tipi di messaggio
                role = getattr(msg, 'type', 'user')
                if role == 'human':
                    role = 'user'
                elif role == 'ai':
                    role = 'assistant'
                formatted_messages.append({"role": role, "content": msg.content})
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8000",
            "X-Title": "MCP Server with OpenRouter"
        }
        
        payload = {
            "model": self.model,
            "messages": formatted_messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature)
        }
        
        if stop:
            payload["stop"] = stop
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
                timeout=int(os.getenv('REQUEST_TIMEOUT', 30))
            )
            response.raise_for_status()
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Crea il risultato nel formato LangChain
            message = AIMessage(content=content)
            generation = ChatGeneration(message=message)
            return ChatResult(generations=[generation])
            
        except requests.exceptions.RequestException as e:
            logger.error(f"OpenRouter API error: {e}")
            raise Exception(f"OpenRouter API error: {str(e)}")
    
    def bind_tools(self, tools, **kwargs):
        """Implementa bind_tools per compatibilità MCP"""
        return self
    
    @property
    def _identifying_params(self) -> dict:
        """Parametri identificativi per il modello"""
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "base_url": self.base_url
        }

def create_llm_instance(provider: str, provider_config: Dict[str, Any], model: str = None) -> BaseChatModel:
    """Factory function per creare istanze di LLM basate sul provider"""
    
    if provider == "openrouter":
        api_key = os.getenv('OPENROUTER_API_KEY') or provider_config.get('api_key')
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY richiesta per OpenRouter")
        
        model = model or provider_config.get('model')
        if not model:
            raise ValueError("Modello richiesto per OpenRouter")
        
        logger.debug(f"Creazione OpenRouterLLM con modello: {model}")
        return OpenRouterLLM(
            model=model,
            api_key=api_key,
            base_url=provider_config.get('base_url', 'https://openrouter.ai/api/v1'),
            temperature=float(os.getenv('DEFAULT_TEMPERATURE', 0.7)),
            max_tokens=int(os.getenv('MAX_TOKENS', 4000))
        )
        
    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        api_key = os.getenv('GOOGLE_API_KEY') or provider_config.get('api_key')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY richiesta per Gemini")
        
        model = model or provider_config.get('model')
        if not model:
            raise ValueError("Modello richiesto per Gemini")
        
        logger.debug(f"Creazione ChatGoogleGenerativeAI con modello: {model}")
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=float(os.getenv('DEFAULT_TEMPERATURE', 0.7)),
            max_tokens=int(os.getenv('MAX_TOKENS', 4000))
        )
        
    else:
        raise ValueError(f"Provider {provider} non supportato")
