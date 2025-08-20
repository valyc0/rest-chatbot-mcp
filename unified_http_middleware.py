#!/usr/bin/env python3
"""
Middleware HTTP semplificato per il sistema di logging unificato
"""

import json
import time
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import StreamingResponse
from datetime import datetime

from unified_logging import generate_request_id, set_request_id, clear_request_id


class UnifiedHTTPLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware semplificato che usa il sistema di logging unificato
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.logger = logging.getLogger('HTTP.MIDDLEWARE')
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Intercetta e logga ogni richiesta HTTP con ID univoco"""
        
        # Genera un ID univoco per la richiesta
        request_id = generate_request_id()
        start_time = time.time()
        
        # Imposta l'ID nel context
        set_request_id(request_id)
        
        # Cattura dettagli della richiesta
        method = request.method
        url = str(request.url)
        path = request.url.path
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "unknown")
        
        # Log richiesta in arrivo
        self.logger.info(f"📥 HTTP REQUEST {method} {path} | IP: {client_ip} | User-Agent: {user_agent[:50]}")
        
        # Log query params se presenti
        if request.query_params:
            query_str = " | ".join([f"{k}={v}" for k, v in request.query_params.items()])
            self.logger.debug(f"❓ QUERY PARAMS | {query_str}")
        
        # Log headers (solo in debug)
        if self.logger.isEnabledFor(logging.DEBUG):
            safe_headers = {}
            for key, value in request.headers.items():
                if any(sensitive in key.lower() for sensitive in ['authorization', 'api-key', 'token']):
                    safe_headers[key] = "***MASKED***"
                else:
                    safe_headers[key] = value
            
            headers_str = " | ".join([f"{k}: {v}" for k, v in safe_headers.items()])
            self.logger.debug(f"📋 HEADERS | {headers_str}")
        
        # Log body per POST/PUT/PATCH (solo in debug)
        if request.method in ["POST", "PUT", "PATCH"] and self.logger.isEnabledFor(logging.DEBUG):
            try:
                body_bytes = await request.body()
                if body_bytes:
                    body = body_bytes.decode("utf-8")
                    content_type = request.headers.get("content-type", "")
                    
                    if "application/json" in content_type:
                        try:
                            # Prova a formattare come JSON
                            body_obj = json.loads(body)
                            # Maschera campi sensibili
                            masked_body = self._mask_sensitive_data(body_obj)
                            body_str = json.dumps(masked_body, ensure_ascii=False)
                            if len(body_str) > 1000:
                                self.logger.debug(f"📦 BODY JSON | {body_str[:1000]}... (length: {len(body_str)})")
                            else:
                                self.logger.debug(f"📦 BODY JSON | {body_str}")
                        except:
                            if len(body) > 1000:
                                self.logger.debug(f"📦 BODY | {body[:1000]}... (length: {len(body)})")
                            else:
                                self.logger.debug(f"📦 BODY | {body}")
                    else:
                        if len(body) > 500:
                            self.logger.debug(f"📦 BODY | {body[:500]}... (length: {len(body)})")
                        else:
                            self.logger.debug(f"📦 BODY | {body}")
            except:
                self.logger.debug("📦 BODY | <unable to read>")
        
        # Aggiungi l'ID della richiesta al request state
        request.state.request_id = request_id
        request.state.start_time = start_time
        
        try:
            # Processa la richiesta
            response = await call_next(request)
            
            # Calcola tempo di esecuzione
            execution_time = time.time() - start_time
            
            # Log della risposta
            self.logger.info(f"📤 HTTP RESPONSE {response.status_code} | Duration: {execution_time:.3f}s")
            
            # Log response body solo in debug e per alcune response
            if (self.logger.isEnabledFor(logging.DEBUG) and 
                hasattr(response, 'body') and 
                not isinstance(response, StreamingResponse)):
                
                try:
                    if isinstance(response.body, bytes):
                        body = response.body.decode("utf-8")
                    else:
                        body = str(response.body)
                    
                    content_type = response.headers.get("content-type", "")
                    if "application/json" in content_type:
                        try:
                            body_obj = json.loads(body)
                            body_str = json.dumps(body_obj, indent=2, ensure_ascii=False)
                            if len(body_str) > 1000:
                                self.logger.debug(f"📦 RESPONSE JSON | {body_str[:1000]}... (length: {len(body_str)})")
                            else:
                                self.logger.debug(f"📦 RESPONSE JSON | {body_str}")
                        except:
                            if len(body) > 500:
                                self.logger.debug(f"📦 RESPONSE | {body[:500]}... (length: {len(body)})")
                            else:
                                self.logger.debug(f"📦 RESPONSE | {body}")
                    else:
                        if len(body) > 500:
                            self.logger.debug(f"📦 RESPONSE | {body[:500]}... (length: {len(body)})")
                        else:
                            self.logger.debug(f"📦 RESPONSE | {body}")
                except:
                    self.logger.debug("📦 RESPONSE | <unable to read>")
            
            return response
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # Log dell'errore
            self.logger.error(f"💥 HTTP ERROR {type(e).__name__} | Duration: {execution_time:.3f}s | Error: {str(e)}")
            
            raise e
        finally:
            # Non pulire l'ID qui perché potrebbe essere usato negli handler
            pass
    
    def _mask_sensitive_data(self, data):
        """Maschera dati sensibili nei log"""
        if isinstance(data, dict):
            masked = {}
            for key, value in data.items():
                if any(sensitive in key.lower() for sensitive in ['password', 'token', 'key', 'secret']):
                    masked[key] = "***MASKED***"
                elif isinstance(value, (dict, list)):
                    masked[key] = self._mask_sensitive_data(value)
                else:
                    masked[key] = value
            return masked
        elif isinstance(data, list):
            return [self._mask_sensitive_data(item) for item in data]
        else:
            return data
