#!/usr/bin/env python3
"""
Sistema di logging unificato con ID univoco per tracciare le chiamate
"""

import os
import logging
import logging.handlers
import uuid
import threading
import time
from datetime import datetime
from pathlib import Path
from contextvars import ContextVar
from typing import Optional

# Context variable per l'ID della richiesta corrente
request_id_context: ContextVar[Optional[str]] = ContextVar('request_id', default=None)


class RequestIDFilter(logging.Filter):
    """
    Filtro che aggiunge l'ID della richiesta a ogni record di log
    """
    def filter(self, record):
        # Ottieni l'ID della richiesta dal context
        request_id = request_id_context.get()
        
        # Se non c'è un ID, generane uno generico
        if request_id is None:
            request_id = "SYSTEM"
        
        # Aggiungi l'ID al record
        record.request_id = request_id
        return True


class UnifiedRotatingFileHandler(logging.handlers.TimedRotatingFileHandler):
    """
    Handler personalizzato per rotazione giornaliera del log unificato con supporto per dimensione massima
    """
    def __init__(self, filename, max_size_mb=None, **kwargs):
        # Imposta la rotazione giornaliera a mezzanotte
        super().__init__(filename, when='midnight', interval=1, **kwargs)
        self.suffix = "%Y-%m-%d"
        self.max_size_mb = max_size_mb
        self.max_size_bytes = max_size_mb * 1024 * 1024 if max_size_mb else None
        self.size_counter = 0
        
    def shouldRollover(self, record):
        """
        Determina se deve essere eseguita la rotazione.
        Rotazione per tempo (ereditata) O per dimensione del file.
        """
        # Prima controlla la rotazione temporale (eredita dalla classe padre)
        if super().shouldRollover(record):
            return True
        
        # Poi controlla la rotazione per dimensione
        if self.max_size_bytes and self.stream:
            # Calcola la dimensione attuale del file
            current_size = self.stream.tell() if hasattr(self.stream, 'tell') else 0
            msg_size = len(self.format(record).encode('utf-8'))
            
            # Se aggiungendo questo record supereremmo la dimensione massima
            if current_size + msg_size >= self.max_size_bytes:
                return True
        
        return False
        
    def doRollover(self):
        """Esegue la rotazione del file di log"""
        if self.stream:
            self.stream.close()
            self.stream = None
        
        # Determina se è una rotazione temporale o per dimensione
        current_time = int(time.time())
        is_time_rollover = current_time >= self.rolloverAt
        
        if is_time_rollover:
            # Rotazione temporale (giornaliera)
            rollover_time = int(self.rolloverAt - self.interval)
            timestamp = datetime.fromtimestamp(rollover_time).strftime(self.suffix)
            dst_name = self.rotation_filename(self.baseFilename + "." + timestamp)
            self.size_counter = 0  # Reset contatore dimensione per nuovo giorno
        else:
            # Rotazione per dimensione
            timestamp = datetime.now().strftime(self.suffix)
            self.size_counter += 1
            dst_name = self.rotation_filename(f"{self.baseFilename}.{timestamp}.part{self.size_counter:03d}")
        
        # Se il file di destinazione esiste, rimuovilo
        if os.path.exists(dst_name):
            os.remove(dst_name)
        
        # Rinomina il file corrente
        if os.path.exists(self.baseFilename):
            os.rename(self.baseFilename, dst_name)
        
        # Elimina i vecchi file di log se necessario
        if self.backupCount > 0:
            self.deleteOldFiles()
        
        # Apri un nuovo file di log
        if not self.delay:
            self.stream = self._open()
        
        # Ricalcola il prossimo rollover temporale solo se era una rotazione temporale
        if is_time_rollover:
            new_rollover_at = self.computeRollover(current_time)
            while new_rollover_at <= current_time:
                new_rollover_at = new_rollover_at + self.interval
            self.rolloverAt = new_rollover_at
    
    def deleteOldFiles(self):
        """Elimina i file di log vecchi mantenendo solo il numero specificato in backupCount"""
        dir_name, base_name = os.path.split(self.baseFilename)
        file_names = os.listdir(dir_name)
        result = []
        
        # Trova tutti i file di log rotati
        prefix = base_name + "."
        for file_name in file_names:
            if file_name.startswith(prefix):
                suffix = file_name[len(prefix):]
                try:
                    # Verifica pattern: YYYY-MM-DD o YYYY-MM-DD.partXXX
                    if ".part" in suffix:
                        # File con rotazione per dimensione: YYYY-MM-DD.partXXX
                        date_part = suffix.split(".part")[0]
                        datetime.strptime(date_part, self.suffix)
                    else:
                        # File con solo rotazione temporale: YYYY-MM-DD
                        datetime.strptime(suffix, self.suffix)
                    
                    result.append(os.path.join(dir_name, file_name))
                except ValueError:
                    # Ignora file che non seguono il pattern atteso
                    continue
        
        # Ordina per data di creazione (più vecchi prima)
        result.sort(key=lambda x: os.path.getctime(x))
        
        # Elimina i file più vecchi se superano backupCount
        if len(result) >= self.backupCount:
            for s in result[:len(result) - self.backupCount + 1]:
                os.remove(s)


def setup_unified_logging(
    log_dir: str = "logs",
    log_level: str = "INFO",
    max_backup_days: int = 30,
    console_output: bool = True,
    log_truncate_length: int = None,
    disable_truncation: bool = False,
    max_file_size_mb: int = None,
    log_disabled: bool = False
):
    """
    Configura il sistema di logging unificato con ID richiesta
    
    Args:
        log_dir: Directory per i file di log
        log_level: Livello di logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        max_backup_days: Numero massimo di giorni di backup da mantenere
        console_output: Se stampare anche su console
        log_truncate_length: Lunghezza massima per i messaggi di log (None = default 200)
        disable_truncation: Se True, disabilita completamente il troncamento
        max_file_size_mb: Dimensione massima per ogni file di log in MB (None = illimitato)
        log_disabled: Se True, disabilita completamente tutto il logging
    """
    
    # Se il logging è disabilitato, configura solo un NullHandler
    if log_disabled:
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.CRITICAL + 1)  # Livello più alto possibile
        
        # Rimuovi tutti i handler esistenti
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Aggiungi solo un NullHandler per evitare warning
        null_handler = logging.NullHandler()
        root_logger.addHandler(null_handler)
        
        return {
            'unified_logger': root_logger,
            'log_file': None,
            'log_dir': None,
            'truncate_length': 0,
            'disable_truncation': True,
            'max_file_size_mb': None,
            'log_disabled': True
        }
    
    # Crea la directory dei log se non esiste
    log_path = Path(log_dir)
    log_path.mkdir(exist_ok=True)
    
    # Formato unificato con ID richiesta
    unified_format = '%(asctime)s | %(request_id)s | %(levelname)s | %(name)s | %(funcName)s:%(lineno)d | %(message)s'
    
    # Converte il livello di log da stringa
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Configura il logger root
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    
    # Rimuovi tutti i handler esistenti
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Formatter unificato
    formatter = logging.Formatter(unified_format)
    
    # Filtro per aggiungere l'ID richiesta
    request_filter = RequestIDFilter()
    
    # Handler per file unificato con rotazione giornaliera
    unified_log_file = log_path / "mcp_unified.log"
    file_handler = UnifiedRotatingFileHandler(
        filename=str(unified_log_file),
        max_size_mb=max_file_size_mb,
        backupCount=max_backup_days,
        encoding='utf-8'
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(request_filter)
    root_logger.addHandler(file_handler)
    
    # Handler per console (opzionale)
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(formatter)
        console_handler.addFilter(request_filter)
        root_logger.addHandler(console_handler)
    
    # Log di avvio del sistema
    logger = logging.getLogger(__name__)
    logger.info("=" * 100)
    logger.info("🚀 SISTEMA DI LOGGING UNIFICATO INIZIALIZZATO")
    logger.info("=" * 100)
    logger.info(f"📁 File log unificato: {unified_log_file}")
    logger.info(f"📊 Livello log: {log_level}")
    logger.info(f"🗓️  Backup giorni: {max_backup_days}")
    logger.info(f"� Dimensione max file: {'Illimitata' if not max_file_size_mb else f'{max_file_size_mb} MB'}")
    logger.info(f"�🖥️  Console output: {console_output}")
    logger.info(f"✂️  Troncamento: {'Disabilitato' if disable_truncation else f'{log_truncate_length or 200} caratteri'}")
    logger.info(f"🔍 Formato: ID_RICHIESTA | LIVELLO | LOGGER | FUNZIONE:LINEA | MESSAGGIO")
    logger.info("=" * 100)
    
    # Salva le configurazioni di troncamento globalmente
    import builtins
    builtins._LOG_TRUNCATE_LENGTH = log_truncate_length or 200
    builtins._LOG_DISABLE_TRUNCATION = disable_truncation
    
    return {
        'unified_logger': root_logger,
        'log_file': unified_log_file,
        'log_dir': log_path,
        'truncate_length': log_truncate_length or 200,
        'disable_truncation': disable_truncation,
        'max_file_size_mb': max_file_size_mb
    }


def generate_request_id() -> str:
    """Genera un ID univoco per la richiesta"""
    return str(uuid.uuid4())[:8].upper()


def set_request_id(request_id: str):
    """Imposta l'ID della richiesta corrente nel context"""
    request_id_context.set(request_id)


def get_request_id() -> Optional[str]:
    """Ottiene l'ID della richiesta corrente"""
    return request_id_context.get()


def clear_request_id():
    """Pulisce l'ID della richiesta corrente"""
    request_id_context.set(None)


class RequestLogger:
    """
    Context manager per tracciare una richiesta completa
    """
    
    def __init__(self, operation_name: str = "REQUEST", custom_id: str = None):
        self.operation_name = operation_name
        self.request_id = custom_id or generate_request_id()
        self.logger = logging.getLogger(f"MCP.{operation_name}")
        self.start_time = None
        
    def __enter__(self):
        # Imposta l'ID della richiesta nel context
        set_request_id(self.request_id)
        self.start_time = datetime.now()
        
        self.logger.info(f"🚀 START {self.operation_name} | ID: {self.request_id}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(f"✅ END {self.operation_name} | ID: {self.request_id} | Duration: {duration:.3f}s")
        else:
            self.logger.error(f"❌ ERROR {self.operation_name} | ID: {self.request_id} | Duration: {duration:.3f}s | Error: {str(exc_val)}")
        
        # Pulisci l'ID della richiesta
        clear_request_id()
    
    def log_step(self, step_name: str, data: any = None, level: str = "INFO"):
        """Logga un step intermedio"""
        logger_method = getattr(self.logger, level.lower(), self.logger.info)
        
        if data:
            if isinstance(data, dict):
                data_str = " | ".join([f"{k}={v}" for k, v in data.items()])
                logger_method(f"🔄 STEP {step_name} | {data_str}")
            else:
                logger_method(f"🔄 STEP {step_name} | {data}")
        else:
            logger_method(f"🔄 STEP {step_name}")
    
    def log_timing(self, operation: str, duration: float, details: dict = None):
        """Logga timing di un'operazione"""
        details_str = ""
        if details:
            details_str = " | " + " | ".join([f"{k}={v}" for k, v in details.items()])
        
        self.logger.info(f"⏱️  TIMING {operation} | Duration: {duration:.3f}s{details_str}")
    
    def log_data(self, data_type: str, data: any, truncate: int = None):
        """Logga dati con possibile troncamento configurabile"""
        # Ottieni le configurazioni globali di troncamento
        import builtins
        disable_truncation = getattr(builtins, '_LOG_DISABLE_TRUNCATION', False)
        default_truncate_length = getattr(builtins, '_LOG_TRUNCATE_LENGTH', 200)
        
        # Se il troncamento è disabilitato, logga tutto
        if disable_truncation:
            if isinstance(data, str):
                data_str = data
            else:
                data_str = str(data)
            self.logger.info(f"📊 DATA {data_type} | {data_str}")
            return
        
        # Usa il valore di truncate fornito o quello di default
        actual_truncate = truncate if truncate is not None else default_truncate_length
        
        if isinstance(data, str):
            if len(data) > actual_truncate:
                data_str = f"{data[:actual_truncate]}... (length: {len(data)})"
            else:
                data_str = data
        else:
            data_str = str(data)
            if len(data_str) > actual_truncate:
                data_str = f"{data_str[:actual_truncate]}... (truncated)"
        
        self.logger.info(f"📊 DATA {data_type} | {data_str}")


# Funzioni di utilità per logging rapido
def log_http_request(method: str, url: str, headers: dict, body: str = None):
    """Logga una richiesta HTTP"""
    logger = logging.getLogger("HTTP.REQUEST")
    logger.info(f"🌐 HTTP {method} {url}")
    
    if headers:
        # Maschera headers sensibili
        safe_headers = {}
        for key, value in headers.items():
            if any(sensitive in key.lower() for sensitive in ['authorization', 'api-key', 'token']):
                safe_headers[key] = "***MASKED***"
            else:
                safe_headers[key] = value
        
        headers_str = " | ".join([f"{k}: {v}" for k, v in safe_headers.items()])
        logger.debug(f"📋 HEADERS | {headers_str}")
    
    if body:
        if len(body) > 500:
            logger.debug(f"📦 BODY | {body[:500]}... (length: {len(body)})")
        else:
            logger.debug(f"📦 BODY | {body}")


def log_http_response(status_code: int, response_data: str = None, duration: float = None):
    """Logga una risposta HTTP"""
    logger = logging.getLogger("HTTP.RESPONSE")
    
    duration_str = f" | Duration: {duration:.3f}s" if duration else ""
    logger.info(f"📤 HTTP RESPONSE {status_code}{duration_str}")
    
    if response_data:
        if len(response_data) > 500:
            logger.debug(f"📦 RESPONSE | {response_data[:500]}... (length: {len(response_data)})")
        else:
            logger.debug(f"📦 RESPONSE | {response_data}")


def log_mcp_operation(operation: str, details: dict = None):
    """Logga un'operazione MCP"""
    logger = logging.getLogger("MCP.OPERATION")
    
    details_str = ""
    if details:
        details_str = " | " + " | ".join([f"{k}={v}" for k, v in details.items()])
    
    logger.info(f"🤖 MCP {operation}{details_str}")


# Configurazione globale
_unified_logging_setup = None
_env_file_watcher = None

def get_unified_logger():
    """Ottiene il logger unificato"""
    return logging.getLogger()


def reload_logging_configuration(force: bool = False):
    """
    Ricarica la configurazione del logging dalle variabili d'ambiente
    
    Args:
        force: Se True, forza il reload anche se già configurato
    """
    global _unified_logging_setup
    
    # Se force=True, reset della configurazione
    if force:
        # Chiudi tutti gli handler esistenti
        root_logger = logging.getLogger()
        for handler in root_logger.handlers[:]:
            handler.close()
            root_logger.removeHandler(handler)
        
        # Reset della configurazione
        _unified_logging_setup = None
        
        # Log del reload (temporaneo, prima di riconfigurare)
        temp_logger = logging.getLogger(__name__)
        temp_logger.info("🔄 RELOADING LOGGING CONFIGURATION...")
    
    # Ricarica .env file se esiste
    try:
        from dotenv import load_dotenv
        load_dotenv(override=True)  # override=True per ricaricare le variabili
    except ImportError:
        pass
    
    # Ottieni configurazioni da variabili d'ambiente
    log_truncate_length = os.getenv('LOG_TRUNCATE_LENGTH')
    if log_truncate_length:
        try:
            log_truncate_length = int(log_truncate_length)
        except ValueError:
            log_truncate_length = None
    
    disable_truncation = os.getenv('LOG_DISABLE_TRUNCATION', 'false').lower() == 'true'
    
    # Ottieni flag per disabilitare completamente il logging
    log_disabled = os.getenv('LOG_DISABLED', 'false').lower() == 'true'
    
    # Ottieni dimensione massima file
    max_file_size_mb = os.getenv('LOG_MAX_FILE_SIZE_MB')
    if max_file_size_mb:
        try:
            max_file_size_mb = int(max_file_size_mb)
        except ValueError:
            max_file_size_mb = None
    
    _unified_logging_setup = setup_unified_logging(
        log_dir=os.getenv('LOG_DIR', 'logs'),
        log_level=os.getenv('LOG_LEVEL', 'INFO'),
        max_backup_days=int(os.getenv('LOG_MAX_BACKUP_DAYS', '30')),
        console_output=os.getenv('LOG_CONSOLE_OUTPUT', 'true').lower() == 'true',
        log_truncate_length=log_truncate_length,
        disable_truncation=disable_truncation,
        max_file_size_mb=max_file_size_mb,
        log_disabled=log_disabled
    )
    
    # Log del successo del reload (solo se logging non è disabilitato)
    if not log_disabled:
        logger = logging.getLogger(__name__)
        logger.info("✅ CONFIGURAZIONE LOGGING RICARICATA CORRETTAMENTE")
    
    return _unified_logging_setup


def ensure_unified_logging():
    """Assicura che il logging unificato sia configurato"""
    global _unified_logging_setup
    if _unified_logging_setup is None:
        return reload_logging_configuration(force=False)
    return _unified_logging_setup


def start_env_file_watcher(env_file_path: str = ".env"):
    """
    Avvia il monitoraggio del file .env per reload automatico
    
    Args:
        env_file_path: Percorso del file .env da monitorare
    """
    global _env_file_watcher
    
    try:
        import watchdog
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler
        
        class EnvFileHandler(FileSystemEventHandler):
            def on_modified(self, event):
                if not event.is_directory and event.src_path.endswith(env_file_path):
                    logger = logging.getLogger(__name__)
                    logger.info(f"📁 FILE .env MODIFICATO: {event.src_path}")
                    try:
                        reload_logging_configuration(force=True)
                        logger.info("🔄 AUTO-RELOAD LOGGING COMPLETATO")
                    except Exception as e:
                        logger.error(f"❌ ERRORE AUTO-RELOAD LOGGING: {e}")
        
        if _env_file_watcher is None:
            _env_file_watcher = Observer()
            _env_file_watcher.schedule(EnvFileHandler(), path=".", recursive=False)
            _env_file_watcher.start()
            
            logger = logging.getLogger(__name__)
            logger.info(f"👁️  MONITORAGGIO FILE .env AVVIATO: {env_file_path}")
    
    except ImportError:
        logger = logging.getLogger(__name__)
        logger.warning("⚠️  Watchdog non disponibile - auto-reload disabilitato. Installa con: pip install watchdog")
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"❌ ERRORE AVVIO MONITORAGGIO FILE: {e}")


def stop_env_file_watcher():
    """Ferma il monitoraggio del file .env"""
    global _env_file_watcher
    
    if _env_file_watcher is not None:
        _env_file_watcher.stop()
        _env_file_watcher.join()
        _env_file_watcher = None
        
        logger = logging.getLogger(__name__)
        logger.info("🛑 MONITORAGGIO FILE .env FERMATO")


def get_current_logging_config():
    """
    Restituisce la configurazione corrente del logging
    
    Returns:
        Dict con la configurazione attuale
    """
    return {
        'log_dir': os.getenv('LOG_DIR', 'logs'),
        'log_level': os.getenv('LOG_LEVEL', 'INFO'),
        'max_backup_days': int(os.getenv('LOG_MAX_BACKUP_DAYS', '30')),
        'max_file_size_mb': os.getenv('LOG_MAX_FILE_SIZE_MB'),
        'console_output': os.getenv('LOG_CONSOLE_OUTPUT', 'true').lower() == 'true',
        'log_truncate_length': os.getenv('LOG_TRUNCATE_LENGTH', '200'),
        'disable_truncation': os.getenv('LOG_DISABLE_TRUNCATION', 'false').lower() == 'true',
        'is_configured': _unified_logging_setup is not None,
        'watcher_active': _env_file_watcher is not None
    }
