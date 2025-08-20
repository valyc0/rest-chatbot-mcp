# 📚 Indice Documentazione MCP Server

Documentazione completa per il sistema MCP Server e le sue configurazioni.

## 📋 Guide di Configurazione

### 🔧 File .env e Variabili d'Ambiente
- **[ENV_CONFIGURATION.md](ENV_CONFIGURATION.md)** - 📋 Guida completa a tutte le variabili `.env`
  - API Keys (OpenRouter, Google Gemini)
  - Configurazione server (host, porta, debug)
  - Sistema di logging (livelli, directory, rotazione)
  - Configurazione AI (timeout, token, temperatura)
  - Sistema memoria conversazioni

### 📊 Sistema di Logging
- **[LOGGING_CONFIG.md](LOGGING_CONFIG.md)** - 🚀 Configurazione rapida del logging
  - Soluzioni per messaggi troncati
  - Script di configurazione automatica
  - Esempi pratici
- **[LOGGING_SYSTEM.md](LOGGING_SYSTEM.md)** - 📖 Documentazione completa del sistema di logging
  - Architettura del sistema
  - File di log generati
  - Rotazione e backup automatici
- **[LOGGING_DEFAULTS.md](LOGGING_DEFAULTS.md)** - 🏭 Valori di default del sistema
- **[LOGGING_DISABLE.md](LOGGING_DISABLE.md)** - 🚫 **Come disabilitare completamente i log**
  - Script automatico per disable/enable
  - Configurazione manuale
  - Ottimizzazione prestazioni

## 🚀 Guide Quick Start

### 📋 Configurazione Base
```bash
# 1. Copia il file di esempio
cp .env.example .env

# 2. Configura le API keys
nano .env

# 3. Avvia il server
./start.sh
```

### 📊 Configurazione Logging Rapida
```bash
# Messaggi completi (nessun troncamento)
./configure-logging.sh no-truncate

# Messaggi lunghi (5000 caratteri)
./configure-logging.sh long

# Configurazione standard (200 caratteri)
./configure-logging.sh standard

# Visualizza configurazione corrente
./configure-logging.sh show

# 🚫 DISABILITA COMPLETAMENTE I LOG (prestazioni ottimali)
./disable-logging.sh disable

# 🔄 Riabilita il logging
./disable-logging.sh enable

# 📊 Stato logging corrente
./disable-logging.sh status
```

## 🔍 Risoluzione Problemi Comuni

### 🚨 Messaggi Log Troncati
**Problema**: Vedi messaggi come `"Sei un AI esperta... (length: 3231)"`

**Soluzioni**:
1. **Rapida**: `./configure-logging.sh no-truncate`
2. **Manuale**: Imposta `LOG_DISABLE_TRUNCATION=true` nel `.env`
3. **Personalizzata**: Aumenta `LOG_TRUNCATE_LENGTH=5000` nel `.env`

**Documentazione**: [LOGGING_CONFIG.md](LOGGING_CONFIG.md)

### 🔑 Problemi API Keys
**Problema**: Errori di autenticazione API

**Soluzioni**:
1. Verifica chiavi nel file `.env`
2. Controlla formato chiavi (OpenRouter: `sk-or-v1-...`, Google: `AIza...`)
3. Testa connettività API

**Documentazione**: [ENV_CONFIGURATION.md](ENV_CONFIGURATION.md#-api-keys-obbligatorie)

### 🌐 Server Non Raggiungibile
**Problema**: Server non risponde

**Soluzioni**:
1. Verifica porta libera: `lsof -i :8000`
2. Controlla `MCP_SERVER_HOST` e `MCP_SERVER_PORT` nel `.env`
3. Verifica log di avvio: `tail -f logs/mcp_unified.log`

**Documentazione**: [ENV_CONFIGURATION.md](ENV_CONFIGURATION.md#-configurazione-server)

## 📖 File di Configurazione

### File Principali
- **`.env`** - Configurazione principale del sistema
- **`.env.example`** - Template con tutti i parametri disponibili
- **`mcp_config.json`** - Configurazione provider AI e server MCP

### Script di Utilità
- **`configure-logging.sh`** - Configurazione rapida del logging
- **`start.sh`** - Avvio del server MCP
- **`install.sh`** - Installazione dipendenze

## 🎯 Best Practices

### 🏭 Produzione
```bash
LOG_LEVEL=WARNING
LOG_TRUNCATE_LENGTH=200
MCP_SERVER_DEBUG=false
LOG_CONSOLE_OUTPUT=false
```

### 🧪 Sviluppo/Debug
```bash
LOG_LEVEL=DEBUG
LOG_DISABLE_TRUNCATION=true
MCP_SERVER_DEBUG=true
LOG_CONSOLE_OUTPUT=true
```

### 🔍 Troubleshooting
```bash
LOG_LEVEL=DEBUG
LOG_DISABLE_TRUNCATION=true
REQUEST_TIMEOUT=120
```

## 📞 Supporto

- **Issues**: [GitHub Issues](https://github.com/valyc0/db-ready/issues)
- **Documentazione**: File `.md` in questa directory
- **Log System**: Controlla sempre `logs/mcp_unified.log` per errori dettagliati
