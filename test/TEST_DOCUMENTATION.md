# Sistema di Test Completo - REST Chatbot MCP

## Descrizione

Questo documento descrive il sistema di test completo per il progetto REST Chatbot MCP, inclusi test specifici per le funzionalità richieste:

- Query specifiche con **Gemini** e **Gemini-2.5-flash**
- Test delle query: "elenca i record nella tabella FRAUD_CONTROL"
- Test delle query: "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437"
- Test del sistema memoria conversazioni
- Test del reset memoria
- Test delle statistiche del sistema

## File di Test

### `test_complete_system.py`
Script Python principale che esegue tutti i test del sistema in modo automatico e completo.

**Caratteristiche:**
- Test completi di tutti i componenti del sistema
- Output colorato e dettagliato per ogni test
- Gestione degli errori e retry automatici
- Statistiche complete dei risultati
- Test paralleli per verificare le performance
- Cleanup automatico della memoria dopo i test

### `run_complete_test.sh`
Script bash di avvio che facilita l'esecuzione dei test con controlli preliminari.

**Caratteristiche:**
- Verifica automatica dello stato del server
- Controllo delle dipendenze Python
- Output colorato e informativo
- Gestione degli errori e suggerimenti per la risoluzione

## Prerequisiti

Prima di eseguire i test, assicurati che:

1. **Server MCP sia in esecuzione:**
   ```bash
   cd /workspace/db-ready/rest-chatbot-mcp
   ./start.sh
   ```

2. **Database Oracle sia configurato e accessibile**

3. **Chiavi API siano configurate nel file `.env`:**
   - `GOOGLE_API_KEY` per Gemini
   - `OPENROUTER_API_KEY` per OpenRouter

4. **Dipendenze Python siano installate:**
   ```bash
   pip install aiohttp asyncio
   ```

## Esecuzione dei Test

### Metodo 1: Script di Avvio (Raccomandato)
```bash
cd /workspace/db-ready/rest-chatbot-mcp
./run_complete_test.sh
```

### Metodo 2: Diretto
```bash
cd /workspace/db-ready/rest-chatbot-mcp
python3 test_complete_system.py
```

## Categorie di Test

### 1. 🏥 Test Stato Server
- Verifica che il server sia in esecuzione
- Controllo della salute del sistema
- Verifica uptime e configurazione

### 2. 🔌 Test Provider e Modelli
- Elenca tutti i provider disponibili (Gemini, OpenRouter)
- Verifica disponibilità dei modelli
- Conferma presenza di **gemini-2.5-flash**

### 3. 🗄️ Test Connettività Database
- Verifica connessione al database Oracle
- Test query di base per confermare l'accesso
- Verifica struttura tabella FRAUD_CONTROL

### 4. 🤖 Test Query Gemini Specifiche
- **Query 1:** "elenca i record nella tabella FRAUD_CONTROL" con Gemini standard
- **Query 2:** "elenca i record nella tabella FRAUD_CONTROL" con **Gemini-2.5-flash**
- **Query 3:** "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437" con Gemini
- **Query 4:** "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437" con **Gemini-2.5-flash**

Ogni query viene testata per:
- Successo dell'esecuzione
- Tempo di risposta
- Contenuto rilevante nella risposta
- Numero di step MCP eseguiti

### 5. 🧠 Test Sistema Memoria
- **Statistiche iniziali:** lettura stato memoria
- **Creazione conversazione:** messaggi multipli con contesto
- **Verifica contesto:** controllo che i messaggi precedenti vengano utilizzati
- **Reset utente specifico:** pulizia memoria di un singolo utente
- **Verifica reset:** conferma che l'utente sia stato rimosso
- **Reset completo:** pulizia di tutta la memoria
- **Verifica reset completo:** conferma memoria vuota

### 6. 🚀 Test Funzionalità Avanzate
- Query con contesto personalizzato
- Query complesse multi-step
- Gestione degli errori

### 7. ⚡ Test Performance e Affidabilità
- Query parallele per testare la concorrenza
- Query con timeout esteso
- Verifica stabilità sotto carico

## Output dei Test

### Formato Output
I test producono output colorato e strutturato:

```
🧪 TEST COMPLETO SISTEMA REST CHATBOT MCP
================================================================================
🕐 Inizio test: 2025-01-22 15:30:45
🔗 URL Server: http://localhost:8000
🆔 Test User ID: test_user_complete
================================================================================

============================================================
🧪 1. CONTROLLO STATO SERVER
============================================================

📋 Server Health Check
✅ Server Health Check - Status: healthy
  📊 MCP Available: True
  📊 Uptime: 0:45:23.123456
  📊 Providers: 3
```

### Codici di Uscita
- **0:** Tutti i test completati con successo
- **1:** Alcuni test sono falliti
- **130:** Test interrotti dall'utente

### Riepilogo Finale
Alla fine viene mostrato un riepilogo completo:

```
📊 RIEPILOGO TEST
============================================================
Test totali: 42
✅ Successi: 40
❌ Fallimenti: 2

🎉 TEST COMPLETATI CON SUCCESSO! (95.2%)
```

## Analisi Risultati

### Test delle Query Gemini
I test verificano specificamente:

1. **Connessione ai modelli Gemini:**
   - Gemini-1.5-flash (standard)
   - **Gemini-2.5-flash** (richiesto)

2. **Query database FRAUD_CONTROL:**
   - Verifica che la query raggiunga il database
   - Controllo che la risposta contenga riferimenti alla tabella
   - Misurazione tempi di risposta

3. **Query blocco chiamate:**
   - Verifica che i numeri specifici siano menzionati nella risposta
   - Controllo che il sistema comprenda la richiesta di blocco
   - Validazione della logica di gestione delle chiamate

### Test Sistema Memoria
I test verificano:

1. **Persistenza delle conversazioni:**
   - I messaggi vengono salvati correttamente
   - Il contesto viene utilizzato per query successive
   - Le statistiche riflettono lo stato reale

2. **Reset funzionalità:**
   - Reset di utenti specifici funziona
   - Reset completo pulisce tutta la memoria
   - Le statistiche vengono aggiornate correttamente

## Troubleshooting

### Server Non Raggiungibile
```bash
# Verifica che il server sia avviato
./start.sh

# Controlla i log
tail -f logs/mcp_unified.log

# Verifica la porta
lsof -i :8000
```

### Errori Database
```bash
# Verifica connessione Oracle
sqlplus ORACLEUSR/ORACLEUSR@localhost:1521:xe

# Controlla configurazione MCP
cat mcp_config.json | jq '.mcpServers."jdbc-oracle"'
```

### Errori API Keys
```bash
# Verifica file .env
cat .env | grep -E "(GOOGLE_API_KEY|OPENROUTER_API_KEY)"

# Test manuale API Gemini
curl -H "Authorization: Bearer $GOOGLE_API_KEY" \
     https://generativelanguage.googleapis.com/v1beta/models
```

### Test Specifici Falliti
Se alcuni test specifici falliscono:

1. **Query Gemini-2.5-flash:** Verifica che il modello sia disponibile nell'account Google AI
2. **Database FRAUD_CONTROL:** Controlla che la tabella esista nel database Oracle
3. **Sistema memoria:** Verifica che non ci siano problemi di concorrenza

## Personalizzazione

### Aggiungere Nuovi Test
Per aggiungere nuovi test, modifica `test_complete_system.py`:

```python
async def test_my_custom_feature(self):
    """Test personalizzato"""
    self.print_test_step("Test Funzionalità Personalizzata")
    
    try:
        response = await self.execute_query(
            prompt="La mia query personalizzata",
            provider="gemini",
            model="gemini-2.5-flash"
        )
        
        self.results.add_success("Test personalizzato")
        
    except Exception as e:
        self.results.add_failure("Test personalizzato", str(e))
```

### Configurare Timeout
Modifica le variabili di configurazione nel file:

```python
# Timeout per le richieste HTTP
BASE_URL = "http://localhost:8000"

# Timeout per query complesse
async with aiohttp.ClientSession(
    timeout=aiohttp.ClientTimeout(total=120)  # 2 minuti
):
```

## Log e Debug

I test generano log dettagliati in:
- **Console:** Output in tempo reale colorato
- **Sistema unificato:** `logs/mcp_unified.log`
- **Debug API:** Response complete delle query

Per debug avanzato:
```bash
# Abilita debug dettagliato
export LOG_LEVEL=DEBUG

# Esegui test con output verbose
python3 test_complete_system.py 2>&1 | tee test_results.log
```

## Integrazione CI/CD

Il sistema di test può essere integrato in pipeline CI/CD:

```yaml
# Esempio GitHub Actions
test_mcp_system:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v2
    - name: Setup Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'
    - name: Install dependencies
      run: pip install -r requirements.txt
    - name: Start MCP Server
      run: ./start.sh &
    - name: Run complete tests
      run: ./run_complete_test.sh
```

## Conclusioni

Questo sistema di test fornisce una copertura completa di tutte le funzionalità del REST Chatbot MCP, con particolare attenzione alle specifiche richieste:

- ✅ Test query database FRAUD_CONTROL con Gemini e Gemini-2.5-flash
- ✅ Test query blocco chiamate con entrambi i modelli
- ✅ Test completo sistema memoria e reset
- ✅ Test statistiche e monitoraggio
- ✅ Test performance e affidabilità

I test sono progettati per essere:
- **Automatici:** Esecuzione senza intervento manuale
- **Completi:** Copertura di tutti i componenti critici
- **Informativi:** Output dettagliato per debug
- **Affidabili:** Gestione robusta degli errori
- **Scalabili:** Facile aggiunta di nuovi test
