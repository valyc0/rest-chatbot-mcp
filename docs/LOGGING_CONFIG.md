# 📊 Configurazione Logging MCP Server

## Problema Risolto

Il sistema di logging del MCP Server ora supporta la configurazione del troncamento dei messaggi di log, risolvendo il problema dei messaggi troncati come:

```
📊 DATA SYSTEM_PROMPT | Sei un AI esperta di analisi DB Oracle... (length: 3231)
```

## 🚀 Soluzioni Rapide

### Opzione 1: Script Automatico
```bash
# Disabilita completamente il troncamento
./configure-logging.sh no-truncate

# Messaggi lunghi (5000 caratteri)
./configure-logging.sh long

# Configurazione standard (200 caratteri)
./configure-logging.sh standard

# Visualizza configurazione corrente
./configure-logging.sh show
```

### Opzione 2: Modifica Diretta del File .env

Modifica il file `.env` e cambia queste variabili:

**Per disabilitare il troncamento:**
```bash
LOG_DISABLE_TRUNCATION=true
```

**Per aumentare la lunghezza:**
```bash
LOG_TRUNCATE_LENGTH=5000
LOG_DISABLE_TRUNCATION=false
```

**Per configurazione standard:**
```bash
LOG_TRUNCATE_LENGTH=200
LOG_DISABLE_TRUNCATION=false
```

## 📋 Variabili di Configurazione nel .env

Il file `.env` contiene ora tutte le configurazioni di logging:

```bash
# ====================================
# CONFIGURAZIONE LOGGING SISTEMA
# ====================================

# Directory dei log
LOG_DIR=logs

# Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL=INFO

# Giorni di backup da mantenere per la rotazione automatica
LOG_MAX_BACKUP_DAYS=30

# Output su console (true/false)
LOG_CONSOLE_OUTPUT=true

# ====================================
# CONFIGURAZIONE TRONCAMENTO MESSAGGI
# ====================================

# Lunghezza massima dei messaggi di log (in caratteri)
# Default: 200 caratteri. Aumenta per messaggi più lunghi
# Esempi: 1000, 5000 per messaggi lunghi
LOG_TRUNCATE_LENGTH=200

# Disabilita completamente il troncamento (true/false)
# Se true, tutti i messaggi vengono loggati integralmente
# ATTENZIONE: può generare file di log molto grandi!
LOG_DISABLE_TRUNCATION=false
```

## 🔍 Esempi di Output

### Con Troncamento (Default)
```
2025-08-20 12:33:04,840 | EFDDB173 | INFO | MCP.MCP_QUERY | log_data:269 | 📊 DATA SYSTEM_PROMPT | Sei un AI esperta di analisi DB Oracle... (length: 3231)
```

### Senza Troncamento
```
2025-08-20 12:33:04,840 | EFDDB173 | INFO | MCP.MCP_QUERY | log_data:269 | 📊 DATA SYSTEM_PROMPT | Sei un AI esperta di analisi DB Oracle.
Il tuo compito è analizzare esclusivamente le tabelle FRAUD_CONTROL, FRAUD_CONTROL_DESTINATION e FRAUD_CONTROL_ORIGIN dell'utente ORACLEUSR tramite MCP, per verificare la presenza di record duplicati o potenzialmente problematici.

Segui questi step precisi:

1. **ANALISI STRUTTURA TABELLE**
   - Elenca tutte le colonne di ogni tabella
   - Identifica le chiavi primarie e foreign key
   - Verifica i tipi di dato

2. **RICERCA DUPLICATI**
   - Cerca record completamente duplicati in ogni tabella
   - Identifica duplicati parziali (stesso contenuto ma ID diversi)
   - Controlla duplicati cross-tabella se applicabile

[... messaggio completo ...]
```

## ⚠️ Considerazioni

- **File grandi**: Disabilitare il troncamento può generare file di log molto voluminosi
- **Performance**: Messaggi molto lunghi possono impattare le performance di I/O
- **Monitoraggio**: Usa `tail -f logs/mcp_unified.log` per monitorare in tempo reale
- **Rotazione**: I log vengono ruotati automaticamente ogni giorno

## 🛠️ Test della Configurazione

```bash
# 1. Modifica il file .env per disabilitare il troncamento
./configure-logging.sh no-truncate

# 2. Riavvia il server
./start.sh

# 3. Testa con una query
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "conta i record della tabella piu grande",
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "user_id": "user1"
  }'

# 4. Verifica i log completi
tail -f logs/mcp_unified.log | grep "DATA SYSTEM_PROMPT"
```

## 📖 Documentazione Completa

Per maggiori dettagli vedere `LOGGING_SYSTEM.md`.
