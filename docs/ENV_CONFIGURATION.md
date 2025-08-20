# 📋 Guida Completa alle Variabili d'Ambiente (.env)

Questa guida documenta tutte le variabili di configurazione del MCP Server contenute nel file `.env`.

## 🔑 API Keys (Obbligatorie)

### `OPENROUTER_API_KEY`
- **Descrizione**: Chiave API per accedere ai servizi OpenRouter
- **Formato**: `sk-or-v1-...` (stringa alfanumerica)
- **Default**: Nessuno (obbligatoria)
- **Esempio**: `OPENROUTER_API_KEY=sk-or-v1-abc123...`
- **Come ottenerla**: [OpenRouter Dashboard](https://openrouter.ai/keys)

### `GOOGLE_API_KEY`
- **Descrizione**: Chiave API per accedere ai modelli Google Gemini
- **Formato**: `AIza...` (stringa alfanumerica)
- **Default**: Nessuno (obbligatoria)
- **Esempio**: `GOOGLE_API_KEY=AIzaSyBng2Dcz...`
- **Come ottenerla**: [Google AI Studio](https://aistudio.google.com/app/apikey)

## 🌐 Configurazione Server

### `MCP_SERVER_HOST`
- **Descrizione**: Indirizzo IP su cui il server si mette in ascolto
- **Valori possibili**: 
  - `0.0.0.0` = Ascolta su tutte le interfacce di rete
  - `127.0.0.1` = Solo localhost
  - IP specifico
- **Default**: `0.0.0.0`
- **Esempio**: `MCP_SERVER_HOST=127.0.0.1`

### `MCP_SERVER_PORT`
- **Descrizione**: Porta TCP su cui il server HTTP ascolta le richieste
- **Valori possibili**: Numero da 1024 a 65535
- **Default**: `8000`
- **Esempio**: `MCP_SERVER_PORT=3000`

### `MCP_SERVER_DEBUG`
- **Descrizione**: Abilita modalità debug del server
- **Valori possibili**: `true` | `false`
- **Default**: `true`
- **Effetti**:
  - `true`: Log dettagliati, stack trace completi
  - `false`: Log essenziali, produzione

## 📊 Sistema di Logging

### `LOG_DIR`
- **Descrizione**: Directory dove vengono salvati i file di log
- **Valori possibili**: Percorso relativo o assoluto
- **Default**: `logs`
- **Esempio**: `LOG_DIR=/var/log/mcp`
- **Note**: La directory viene creata automaticamente se non esiste

### `LOG_LEVEL`
- **Descrizione**: Livello minimo di logging da registrare
- **Valori possibili**: 
  - `DEBUG`: Tutti i messaggi (molto verboso)
  - `INFO`: Informazioni generali (default)
  - `WARNING`: Solo avvisi e errori
  - `ERROR`: Solo errori e critici
  - `CRITICAL`: Solo errori critici
- **Default**: `INFO`
- **Esempio**: `LOG_LEVEL=DEBUG`

### `LOG_MAX_BACKUP_DAYS`
- **Descrizione**: Numero di giorni di log da mantenere prima della pulizia automatica
- **Valori possibili**: Numero intero positivo
- **Default**: `30`
- **Esempio**: `LOG_MAX_BACKUP_DAYS=7`
- **Note**: I log vengono ruotati giornalmente a mezzanotte

### `LOG_CONSOLE_OUTPUT`
- **Descrizione**: Se stampare i log anche sulla console oltre che su file
- **Valori possibili**: `true` | `false`
- **Default**: `true`
- **Esempio**: `LOG_CONSOLE_OUTPUT=false`
- **Uso**: Utile per produzione dove non serve output console

## ✂️ Configurazione Troncamento Log

### `LOG_TRUNCATE_LENGTH`
- **Descrizione**: Lunghezza massima in caratteri per i messaggi di log prima del troncamento
- **Valori possibili**: Numero intero positivo
- **Default**: `200`
- **Esempi**:
  - `LOG_TRUNCATE_LENGTH=1000` (messaggi lunghi)
  - `LOG_TRUNCATE_LENGTH=5000` (messaggi molto lunghi)
- **Effetto**: Messaggi più lunghi vengono troncati con `... (length: N)`

### `LOG_DISABLE_TRUNCATION`
- **Descrizione**: Disabilita completamente il troncamento dei messaggi
- **Valori possibili**: `true` | `false`
- **Default**: `false`
- **Esempio**: `LOG_DISABLE_TRUNCATION=true`
- **⚠️ Attenzione**: Può generare file di log molto voluminosi!

## 🤖 Configurazione AI/LLM

### `REQUEST_TIMEOUT`
- **Descrizione**: Timeout in secondi per le richieste AI
- **Valori possibili**: Numero intero positivo
- **Default**: `30`
- **Esempio**: `REQUEST_TIMEOUT=60`
- **Note**: Aumentare per modelli lenti o connessioni instabili

### `MAX_TOKENS`
- **Descrizione**: Numero massimo di token per le risposte generate
- **Valori possibili**: Numero intero positivo
- **Default**: `4000`
- **Esempio**: `MAX_TOKENS=8000`
- **Note**: Valori più alti = risposte più lunghe ma costi maggiori

### `DEFAULT_TEMPERATURE`
- **Descrizione**: Temperatura default per la generazione di testo
- **Valori possibili**: Numero decimale da 0.0 a 2.0
- **Default**: `0.7`
- **Esempi**:
  - `0.1` = Risposte molto deterministiche
  - `0.7` = Buon bilanciamento (default)
  - `1.5` = Risposte molto creative
- **Formato**: `DEFAULT_TEMPERATURE=0.3`

## 💾 Sistema Memoria Conversazioni

### `CONVERSATION_MEMORY_LIMIT`
- **Descrizione**: Numero massimo di messaggi da ricordare per utente
- **Valori possibili**: Numero intero positivo
- **Default**: `30`
- **Esempio**: `CONVERSATION_MEMORY_LIMIT=50`
- **Note**: Valore più alto = più memoria ma più risorse usate

### `DEFAULT_USER_ID`
- **Descrizione**: ID utente di default quando non specificato
- **Valori possibili**: Stringa alfanumerica
- **Default**: `default`
- **Esempio**: `DEFAULT_USER_ID=system`
- **Note**: Usato per sessioni anonime

## 🔧 Configurazioni Rapide

### Per Sviluppo/Debug
```bash
LOG_LEVEL=DEBUG
LOG_DISABLE_TRUNCATION=true
MCP_SERVER_DEBUG=true
LOG_CONSOLE_OUTPUT=true
```

### Per Produzione
```bash
LOG_LEVEL=WARNING
LOG_TRUNCATE_LENGTH=200
MCP_SERVER_DEBUG=false
LOG_CONSOLE_OUTPUT=false
LOG_MAX_BACKUP_DAYS=7
```

### Per Debugging Avanzato
```bash
LOG_LEVEL=DEBUG
LOG_DISABLE_TRUNCATION=true
LOG_TRUNCATE_LENGTH=10000
REQUEST_TIMEOUT=120
```

## 🛠️ Script di Configurazione

Usa lo script incluso per configurazioni rapide:

```bash
# Configurazione standard
./configure-logging.sh standard

# Messaggi lunghi (5000 caratteri)
./configure-logging.sh long

# Nessun troncamento (debug)
./configure-logging.sh no-truncate

# Mostra configurazione corrente
./configure-logging.sh show

# Mostra tutti i default
./configure-logging.sh defaults
```

## 📖 Ordine di Priorità

Le configurazioni vengono applicate in questo ordine (dal più alto al più basso):

1. **Variabili d'ambiente del sistema** (`export LOG_LEVEL=DEBUG`)
2. **File `.env` del progetto**
3. **Default hardcoded nel codice**

## ✅ Validazione Configurazione

Per verificare che tutte le variabili siano corrette:

```bash
# Controlla configurazione logging
./configure-logging.sh show

# Testa avvio server (Ctrl+C per fermare)
./start.sh

# Verifica log
tail -f logs/mcp_unified.log
```

## 🚨 Troubleshooting

### Problemi Comuni

- **Server non si avvia**: Controlla `MCP_SERVER_PORT` (porta già in uso?)
- **API non funziona**: Verifica `OPENROUTER_API_KEY` e `GOOGLE_API_KEY`
- **Log troppo grandi**: Riduci `LOG_TRUNCATE_LENGTH` o `LOG_MAX_BACKUP_DAYS`
- **Timeout richieste**: Aumenta `REQUEST_TIMEOUT`

### Configurazione Minima

```bash
# Solo le variabili essenziali
OPENROUTER_API_KEY=your_key_here
GOOGLE_API_KEY=your_key_here
```

Tutte le altre variabili useranno i valori di default.
