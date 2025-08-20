# Sistema di Logging Dettagliato MCP Server

## 📊 Overview

Il sistema di logging è stato completamente ridisegnato per fornire tracciamento dettagliato di:
- Tutte le richieste HTTP complete (headers, body, response)
- Ogni interazione MCP step-by-step
- Tempi di esecuzione granulari
- Errori dettagliati con stack trace

## 📁 File di Log

### 🔥 Nuovi Log Dettagliati

1. **`mcp_http_requests.log`** - Richieste HTTP Complete
   - Headers completi (con mascheramento dati sensibili)
   - Body di richiesta e risposta
   - Tempi di esecuzione dettagliati
   - Status code e informazioni client

2. **`mcp_interactions_detailed.log`** - Interazioni MCP Complete
   - Sessioni MCP complete con ID univoci
   - Step-by-step delle operazioni MCP
   - Interazioni LLM con messaggi completi
   - Chiamate tool MCP con argomenti e risultati
   - Timing granulare per ogni operazione

### 📋 Log Esistenti Migliorati

3. **`mcp_api_requests.log`** - Log API Strutturati
   - Formato strutturato per parsing automatico
   - Metriche per provider, modelli, utenti
   - Statistiche di successo/errore

4. **`mcp_performance.log`** - Metriche Performance
   - Tempi di preparazione query
   - Tempi di esecuzione AI
   - Breakdown dettagliato delle operazioni

5. **`mcp_server.log`** - Log Generale
   - Log applicazione standard
   - Debug e informazioni generali

6. **`mcp_server_errors.log`** - Solo Errori
   - Errori e critical con stack trace completi
   - Facilita il troubleshooting

## 🔄 Rotazione Log

- **Frequenza**: Giornaliera a mezzanotte
- **Formato**: `nome_file.log.YYYY-MM-DD`
- **Retention**: 30 giorni (configurabile)
- **Compressione**: Automatica per file vecchi

## ⚙️ Configurazione

### Variabili Ambiente (.env)

```bash
# Directory dei log
LOG_DIR=logs

# Livello di logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
LOG_LEVEL=INFO

# Giorni di backup da mantenere
LOG_MAX_BACKUP_DAYS=30

# Output su console
LOG_CONSOLE_OUTPUT=true

# ====================================
# CONFIGURAZIONE TRONCAMENTO MESSAGGI
# ====================================

# Lunghezza massima dei messaggi di log (in caratteri)
# Default: 200 caratteri. Aumenta per messaggi più lunghi
LOG_TRUNCATE_LENGTH=200

# Disabilita completamente il troncamento (true/false)
# Se true, tutti i messaggi vengono loggati integralmente
# ATTENZIONE: può generare file di log molto grandi!
LOG_DISABLE_TRUNCATION=false

# Rotazione dei log
LOG_ROTATION=daily
```

### Configurazioni Predefinite

Il sistema include tre configurazioni predefinite:

1. **`.env.example`** - Configurazione standard con troncamento a 200 caratteri
2. **`.env.no-truncate`** - Disabilita completamente il troncamento
3. **`.env.long-messages`** - Aumenta il troncamento a 5000 caratteri

### Configurazione Logging Dettagliato

Il middleware HTTP logga automaticamente:
- ✅ Headers completi (con mascheramento API keys)
- ✅ Body richiesta/risposta (JSON formattato)
- ✅ Timing preciso
- ✅ Informazioni client (IP, User-Agent)

**Messaggi di log configurabili:**
- 📊 **DATA ORIGINAL_PROMPT** - Prompt originale dell'utente
- 📊 **DATA SYSTEM_PROMPT** - System prompt applicato
- 📊 **DATA FINAL_QUERY** - Query finale inviata al modello
- 📊 **DATA MCP_RESULT** - Risultato restituito dal modello

## 🛠️ Gestione Log

### Script di Gestione

```bash
# Monitoring dei log unificati in tempo reale
tail -f logs/mcp_unified.log

# Cerca per ID richiesta specifico
grep 'ABC12345' logs/mcp_unified.log

# Visualizza solo errori
grep 'ERROR' logs/mcp_unified.log

# Filtra query MCP
grep 'MCP_QUERY' logs/mcp_unified.log

# Pulizia automatica log (rotazione giornaliera con retention di 30 giorni)
# La pulizia è automatica tramite il sistema di rotazione
```

### Monitoraggio in Tempo Reale

```bash
# Log generale
tail -f logs/mcp_server.log

# Richieste HTTP complete
tail -f logs/mcp_http_requests.log

# Interazioni MCP dettagliate
tail -f logs/mcp_interactions_detailed.log

# Solo errori
tail -f logs/mcp_server_errors.log

# Performance
tail -f logs/mcp_performance.log
```

## 🔍 Esempio di Log Dettagliato

### HTTP Request Log
```
🔵 RICHIESTA HTTP IN ARRIVO - ID: a1b2c3d4
📅 Timestamp: 2025-08-18T15:30:45.123456
🌐 Metodo: POST
📍 URL: http://localhost:8000/api/v1/query
🔗 Path: /api/v1/query
❓ Query Params: {}
💻 Client IP: 127.0.0.1
🖥️ User Agent: curl/7.68.0
📋 Headers:
  content-type: application/json
  authorization: ***MASKED***
📦 Body:
{
  "prompt": "Come posso migliorare le performance?",
  "provider": "gemini",
  "model": "gemini-2.5-flash",
  "max_steps": 3
}
```

### MCP Interaction Log
```
🚀 NUOVA SESSIONE MCP - ID: a1b2c3d4
👤 User ID: default
🤖 Provider: gemini
🧠 Model: gemini-2.5-flash
📅 Start Time: 2025-08-18T15:30:45.123456
📝 Original Prompt (35 chars): Come posso migliorare le performance?

🔄 STEP 1 START - MCP_INITIALIZATION
⏰ Step Start Time: 2025-08-18T15:30:45.200000
📊 Step Data:
{
  "provider": "gemini",
  "model": "gemini-2.5-flash",
  "reinitialize": false
}

✅ STEP 1 END - MCP_INITIALIZATION
⏱️ Execution Time: 0.150s
🎯 Result: Inizializzazione completata con successo
```

## 🧪 Test del Sistema

Esegui il test completo del logging:

```bash
# Avvia il server MCP
python mcp_server.py

# In un altro terminale, esegui i test
python test_unified_logging.py
```

## 📊 Analisi Log

### Parsing Automatico

I log sono strutturati per parsing automatico:

```bash
# Conteggio richieste per provider
grep "provider=" logs/mcp_api_requests.log | sort | uniq -c

# Tempi di esecuzione medi
grep "execution_time=" logs/mcp_api_requests.log | \
  sed 's/.*execution_time=\([0-9.]*\)s.*/\1/' | \
  awk '{sum+=$1; n++} END {print "Media:", sum/n "s"}'

# Errori più frequenti
grep "ERROR" logs/mcp_server_errors.log | \
  sed 's/.*ERROR - //' | sort | uniq -c | sort -nr
```

### Dashboard Monitoring

I log possono essere integrati con:
- **ELK Stack** (Elasticsearch, Logstash, Kibana)
- **Grafana + Loki**
- **Prometheus** per metriche
- **Splunk** per analisi avanzate

## 🚨 Troubleshooting

### Problemi Comuni

1. **Log non vengono creati**
   - Verifica permessi directory `logs/`
   - Controlla variabile `LOG_DIR` in `.env`

2. **Rotazione non funziona**
   - Verifica che il processo abbia permessi di scrittura
   - Controlla `LOG_MAX_BACKUP_DAYS` in `.env`

3. **Log troppo voluminosi**
   - Riduci `LOG_LEVEL` a `WARNING` o `ERROR`
   - Aumenta frequenza di pulizia
   - Riduci `LOG_TRUNCATE_LENGTH`

4. **Messaggi troncati**
   - Aumenta `LOG_TRUNCATE_LENGTH` (es. 5000)
   - Oppure imposta `LOG_DISABLE_TRUNCATION=true`
   - Usa configurazioni predefinite `.env.long-messages` o `.env.no-truncate`

### Gestione Troncamento Messaggi

#### Configurazioni Disponibili:

```bash
# Configurazione standard (200 caratteri)
cp .env.example .env

# Messaggi lunghi (5000 caratteri)
cp .env.long-messages .env

# Nessun troncamento (ATTENZIONE: file molto grandi!)
cp .env.no-truncate .env
```

#### Esempi di Output:

**Con troncamento (default 200 caratteri):**
```
📊 DATA SYSTEM_PROMPT | Sei un AI esperta di analisi DB Oracle... (length: 3231)
```

**Senza troncamento:**
```
📊 DATA SYSTEM_PROMPT | Sei un AI esperta di analisi DB Oracle.
Il tuo compito è analizzare esclusivamente le tabelle FRAUD_CONTROL, FRAUD_CONTROL_DESTINATION e FRAUD_CONTROL_ORIGIN dell'utente ORACLEUSR tramite MCP, per verificare la presenza di record duplicati o potenzialmente problematici...
```

### Debug Logging

Per debug estremo, imposta:
```bash
LOG_LEVEL=DEBUG
LOG_DISABLE_TRUNCATION=true
```

Questo abiliterà logging molto dettagliato di ogni operazione interna con messaggi completi.

## 🔒 Sicurezza

### Mascheramento Dati Sensibili

Il sistema maschera automaticamente:
- ✅ API Keys (`authorization`, `api-key`)
- ✅ Token di autenticazione
- ✅ Password nei payload
- ✅ Secrets nelle configurazioni

### Best Practices

1. **Non loggare in produzione con DEBUG**
2. **Ruota regolarmente i log**
3. **Limita accesso ai file di log**
4. **Monitora dimensioni dei log**
5. **Backup dei log critici**

---

🎯 **Il sistema di logging è ora completo e pronto per il monitoraggio avanzato di tutte le operazioni MCP!**
