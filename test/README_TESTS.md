# 🧪 Sistema di Test Completo per REST Chatbot MCP

## Overview

Ho creato un sistema di test completo per validare tutte le funzionalità del sistema REST Chatbot MCP, con particolare focus sui requisiti specifici:

- ✅ Query con **Gemini** e **Gemini-2.5-flash**
- ✅ Test query: `"elenca i record nella tabella FRAUD_CONTROL"`
- ✅ Test query: `"vorrei bloccare le chiamate dal numero 33820491435 al 33820491437"`
- ✅ Test sistema **memoria** conversazioni
- ✅ Test **reset** memoria
- ✅ Test **statistiche** del sistema

## 📁 File Creati

| File | Descrizione |
|------|-------------|
| `test_complete_system.py` | **Script principale** - Test completo di tutto il sistema |
| `run_complete_test.sh` | **Script di avvio** - Esegue test con controlli preliminari |
| `quick_test.py` | **Test rapido** - Solo le funzionalità specifiche richieste |
| `example_test.sh` | **Test di esempio** - Demo veloce del sistema |
| `view_responses.py` | **🆕 Visualizzatore risposte** - Mostra risposte complete salvate |
| `TEST_DOCUMENTATION.md` | **Documentazione completa** - Guida dettagliata |

## 🚀 Esecuzione Rapida

### Test Completo (Raccomandato)
```bash
cd /workspace/db-ready/rest-chatbot-mcp
./run_complete_test.sh
```

### Test Rapido delle Funzionalità Specifiche
```bash
cd /workspace/db-ready/rest-chatbot-mcp
python3 quick_test.py
```

### Test di Esempio/Demo
```bash
cd /workspace/db-ready/rest-chatbot-mcp
./example_test.sh
```

### 🆕 Visualizza Risposte Complete
```bash
# Lista tutti i file di risposte salvati
python3 view_responses.py -l

# Visualizza il file più recente
python3 view_responses.py -r

# Cerca un termine specifico in tutte le risposte
python3 view_responses.py -s "FRAUD_CONTROL"

# Visualizza un file specifico
python3 view_responses.py -f test_responses_20250819_143022.txt
```

## 🔧 Prerequisiti

1. **Server MCP attivo:**
   ```bash
   ./start.sh
   ```

2. **Database Oracle configurato** (per test FRAUD_CONTROL)

3. **Chiavi API configurate** nel file `.env`:
   - `GOOGLE_API_KEY` per Gemini
   - `OPENROUTER_API_KEY` per OpenRouter

## 📋 Test Specifici Implementati

### 1. Query Database FRAUD_CONTROL
```python
# Test con Gemini standard
"elenca i record nella tabella FRAUD_CONTROL" → Gemini 1.5-flash

# Test con Gemini-2.5-flash
"elenca i record nella tabella FRAUD_CONTROL" → Gemini-2.5-flash
```

### 2. Query Blocco Chiamate
```python
# Test con Gemini standard  
"vorrei bloccare le chiamate dal numero 33820491435 al 33820491437" → Gemini

# Test con Gemini-2.5-flash
"vorrei bloccare le chiamate dal numero 33820491435 al 33820491437" → Gemini-2.5-flash
```

### 3. Sistema Memoria
- ✅ Lettura statistiche memoria
- ✅ Creazione conversazioni con contesto
- ✅ Reset memoria utente specifico
- ✅ Reset memoria completo
- ✅ Verifica persistenza e cleanup

### 📊 Output dei Test

I test ora mostrano **risposte complete** e le salvano automaticamente in file per consultazione successiva:

```
🔍 Query 1: Lista record FRAUD_CONTROL con Gemini
✅ Query FRAUD_CONTROL con Gemini
  📊 Tempo esecuzione: 3.45s
  � Passi eseguiti: 5
  📊 Lunghezza risposta: 1247
  📝 RISPOSTA COMPLETA:
================================================================================
La tabella FRAUD_CONTROL nel database Oracle contiene le seguenti informazioni...
[RISPOSTA COMPLETA VISIBILE]
================================================================================

� Risposte salvate in: test_responses_20250819_143022.txt
� Numero risposte salvate: 8
```

### 🆕 File di Output Automatici

Ogni esecuzione dei test crea automaticamente file con tutte le risposte complete:

- **`test_responses_[timestamp].txt`** - Dal test completo
- **`quick_test_responses_[timestamp].txt`** - Dal quick test

### � Visualizzazione Risposte

Usa il nuovo script `view_responses.py` per:

```bash
# Lista tutti i file di risposte
python3 view_responses.py -l

# Visualizza il file più recente  
python3 view_responses.py -r

# Cerca "FRAUD_CONTROL" in tutte le risposte
python3 view_responses.py -s "FRAUD_CONTROL"

# Filtra per query specifiche
python3 view_responses.py -f [file] -q "blocco chiamate"

# Limita numero di risposte visualizzate
python3 view_responses.py -r -n 3
```

## 🎯 Validazioni Implementate

### Per Query FRAUD_CONTROL:
- ✅ Verifica connessione al database Oracle
- ✅ Controllo che la risposta contenga riferimenti alla tabella
- ✅ Misurazione tempo di esecuzione
- ✅ Confronto performance tra Gemini standard e 2.5-flash
- ✅ Verifica numero di step MCP eseguiti

### Per Query Blocco Chiamate:
- ✅ Verifica che i numeri specifici (33820491435, 33820491437) siano menzionati
- ✅ Controllo comprensione della richiesta di blocco
- ✅ Validazione risposta logica e pertinente
- ✅ Test con entrambi i modelli Gemini

### Per Sistema Memoria:
- ✅ Test persistenza conversazioni multi-utente
- ✅ Verifica utilizzo contesto nelle query successive
- ✅ Test reset selettivo per utente specifico
- ✅ Test reset completo di tutta la memoria
- ✅ Validazione statistiche accurate pre/post operazioni

## 🛠️ Troubleshooting

### Server Non Raggiungibile
```bash
# Verifica e avvia server
./start.sh

# Controlla stato
curl http://localhost:8000/health
```

### Errori Database Oracle
```bash
# Test connessione diretta
sqlplus ORACLEUSR/ORACLEUSR@localhost:1521:xe

# Verifica configurazione MCP
cat mcp_config.json | jq '.mcpServers."jdbc-oracle"'
```

### Errori Gemini API
```bash
# Verifica chiave API
echo $GOOGLE_API_KEY

# Test manuale
curl -H "Authorization: Bearer $GOOGLE_API_KEY" \
  https://generativelanguage.googleapis.com/v1beta/models
```

## 📈 Risultati Attesi

Un sistema funzionante dovrebbe mostrare:

- **95-100% successo** nei test di base (health, provider, memoria)
- **80-95% successo** nei test di query (dipende da database e API)
- **Tempi di risposta < 5s** per query semplici
- **Tempi di risposta < 15s** per query complesse
- **Memoria persistente** tra conversazioni
- **Reset funzionanti** per pulizia memoria

## 🔄 Integrazione CI/CD

I test sono progettati per integrazione in pipeline automatiche:

```bash
# Test exit codes:
# 0  = Tutti i test passati
# 1  = Alcuni test falliti  
# 130 = Interrotto dall'utente

./run_complete_test.sh
echo "Exit code: $?"
```

## 📝 Logs e Debug

### Log Unificato
```bash
tail -f logs/mcp_unified.log
```

### Debug Specifico
```bash
# Abilita logging dettagliato
export LOG_LEVEL=DEBUG

# Esegui con output completo
python3 test_complete_system.py 2>&1 | tee test_results.log
```

## 🎉 Conclusione

Il sistema di test fornisce:

1. **Copertura completa** di tutte le funzionalità richieste
2. **Test specifici** per Gemini e Gemini-2.5-flash
3. **Validazione robusta** del sistema memoria
4. **🆕 Risposte complete visibili** durante l'esecuzione
5. **🆕 Salvataggio automatico** di tutte le risposte in file
6. **🆕 Tool di visualizzazione** per analisi dettagliata
7. **Output dettagliato** per debugging
8. **Scripts pronti** per esecuzione immediata
9. **Documentazione completa** per manutenzione

### 🆕 Nuove Funzionalità Aggiunte:

- ✅ **Risposte complete sempre visibili** (no più troncamenti)
- ✅ **Salvataggio automatico** in file timestampati
- ✅ **Tool di ricerca** nelle risposte salvate
- ✅ **Filtri avanzati** per analisi specifica
- ✅ **Visualizzazione organizzata** con metadati

Tutti i test sono pronti per l'esecuzione e validano esattamente le funzionalità richieste:
- ✅ Query database FRAUD_CONTROL con entrambi i modelli Gemini
- ✅ Query blocco chiamate con numeri specifici
- ✅ Sistema memoria completo con reset e statistiche
- ✅ **Tutte le risposte complete sempre disponibili**
