# Nginx Proxy per rest-chatbot-mcp

Questa directory contiene la configurazione nginx per il server MCP REST che fornisce un proxy reverse sicuro con autenticazione Bearer token e supporto HTTPS.

## 🎯 Cosa fa Nginx

Nginx funziona come **proxy reverse** per il server MCP che gira sulla porta 8000, fornendo:

### 🔒 Sicurezza
- **Autenticazione Bearer Token**: Richiede token `mcp-chatbot-2025`
- **HTTPS con SSL/TLS**: Certificati SSL per connessioni sicure
- **Security Headers**: X-Frame-Options, X-XSS-Protection, HSTS
- **Redirect HTTP → HTTPS**: Forza l'uso di HTTPS

### 🌐 Configurazione Porte
- **Porta 80** (HTTP) → Redirect automatico a HTTPS porta 8443
- **Porta 8080** (HTTP) → Accesso diretto con autenticazione Bearer
- **Porta 8443** (HTTPS) → Accesso sicuro con SSL e autenticazione Bearer

### ⚡ Funzionalità Avanzate
- **Server-Sent Events (SSE)**: Supporto per streaming real-time
- **HTTP/2**: Protocollo ottimizzato per performance
- **Gzip Compression**: Compressione automatica delle risposte
- **CORS Headers**: Configurazione per accesso cross-origin
- **Health Check**: Endpoint `/health` senza autenticazione

## 🚀 Utilizzo

### Avvio del Proxy

```bash
# 1. Avvia il server MCP (porta 8000)
cd /workspace/db-ready/rest-chatbot-mcp
./start.sh

# 2. Avvia nginx proxy
cd nginx
sudo ./start-nginx-mcp-proxy.sh
```

### Stop del Proxy

```bash
cd nginx
sudo ./stop-nginx-mcp-proxy.sh
```

## 📡 Esempi di Chiamate cURL

### 🔓 HTTP (Porta 8080) - Con Bearer Token

```bash
# Health Check (senza autenticazione)
curl -X GET http://localhost:8080/health

# Query con autenticazione Bearer
curl -X POST http://localhost:8080/api/v1/query 
  -H "Authorization: Bearer mcp-chatbot-2025" 
  -H "Content-Type: application/json" 
  -d '{
    "prompt": "elenca le tabelle nel database",
    "provider": "gemini",
    "model": "gemini-2.5-flash"
  }'

# Lista provider
curl -X GET http://localhost:8080/api/v1/providers 
  -H "Authorization: Bearer mcp-chatbot-2025"
```

### 🔒 HTTPS (Porta 8443) - Sicuro con SSL

```bash
# Health Check (senza autenticazione)
curl -k -X GET https://localhost:8443/health

# Query sicura con Bearer token
curl -k -X POST https://localhost:8443/api/v1/query 
  -H "Authorization: Bearer mcp-chatbot-2025" 
  -H "Content-Type: application/json" 
  -d '{
    "prompt": "mostra i record della tabella utenti",
    "provider": "openrouter",
    "model": "deepseek/deepseek-chat-v3-0324:free",
    "max_steps": 10,
    "temperature": 0.1
  }'

# Configurazione attuale
curl -k -X GET https://localhost:8443/api/v1/config 
  -H "Authorization: Bearer mcp-chatbot-2025"

# Statistiche memoria conversazioni
curl -k -X GET https://localhost:8443/api/v1/memory/stats 
  -H "Authorization: Bearer mcp-chatbot-2025"
```

### 🚫 Esempi di Errori di Autenticazione

```bash
# Senza Bearer token (401 Unauthorized)
curl -X GET http://localhost:8080/api/v1/providers

# Con token sbagliato (401 Unauthorized)
curl -X GET http://localhost:8080/api/v1/providers 
  -H "Authorization: Bearer wrong-token"

# Redirect automatico HTTP → HTTPS (porta 80)
curl -X GET http://localhost/health
# Risposta: 301 Moved Permanently → https://localhost:8443/health
```

## 🔧 Configurazione SSL

### Certificati Self-Signed

Per generare certificati SSL per testing:

```bash
# Crea directory SSL
sudo mkdir -p /etc/nginx/ssl

# Genera certificato self-signed
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 
  -keyout /etc/nginx/ssl/nginx.key 
  -out /etc/nginx/ssl/nginx.crt 
  -subj "/C=IT/ST=Italy/L=Rome/O=MCP-Server/CN=localhost"

# Imposta permessi
sudo chmod 600 /etc/nginx/ssl/nginx.key
sudo chmod 644 /etc/nginx/ssl/nginx.crt
```

### Certificati Let's Encrypt (Produzione)

```bash
# Installa certbot
sudo apt update && sudo apt install certbot python3-certbot-nginx

# Ottieni certificato (sostituisci example.com)
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo crontab -e
# Aggiungi: 0 12 * * * /usr/bin/certbot renew --quiet
```

## 🔑 Gestione Bearer Token

### Token Attuale
Il token configurato è: `mcp-chatbot-2025`

### Cambiare Token

1. **Modifica nginx.conf**:
```bash
# Sostituisci "mcp-chatbot-2025" con il nuovo token
sed -i 's/mcp-chatbot-2025/nuovo-token-sicuro/g' nginx.conf
```

2. **Riavvia nginx**:
```bash
sudo ./stop-nginx-mcp-proxy.sh
sudo ./start-nginx-mcp-proxy.sh
```

### Token Sicuri

Genera token sicuri:
```bash
# Token random 32 caratteri
openssl rand -base64 32

# Token UUID
uuidgen

# Token con timestamp
echo "mcp-$(date +%Y%m%d)-$(openssl rand -hex 8)"
```

## 📊 Monitoraggio e Log

### Log di Nginx

```bash
# Log degli accessi
sudo tail -f /var/log/nginx/access.log

# Log degli errori
sudo tail -f /var/log/nginx/error.log

# Log filtrati per errori 401 (autenticazione)
sudo grep "401" /var/log/nginx/access.log

# Log delle chiamate autenticate
sudo grep "Bearer" /var/log/nginx/access.log
```

### Test della Configurazione

```bash
# Testa configurazione nginx
sudo nginx -t -c /workspace/db-ready/rest-chatbot-mcp/nginx/nginx.conf

# Ricarica configurazione senza restart
sudo nginx -s reload

# Test completo della configurazione
cd /workspace/db-ready/rest-chatbot-mcp
./test-nginx-setup.sh
```

## 🌍 Accessi Esterni

### Configurazione per Accesso Esterno

Per permettere accesso da altre macchine, modifica `nginx.conf`:

```nginx
server {
    listen 8443 ssl;
    server_name your-server-ip;  # Cambia da localhost
    # ... resto configurazione
}
```

### Firewall

```bash
# Apri porte necessarie
sudo ufw allow 8080/tcp
sudo ufw allow 8443/tcp

# Verifica porte aperte
sudo netstat -tlnp | grep nginx
```

## 🛡️ Sicurezza

### Rate Limiting

Aggiungi a `nginx.conf`:
```nginx
http {
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    
    server {
        location /api/ {
            limit_req zone=api burst=20 nodelay;
            # ... resto configurazione
        }
    }
}
```

### IP Whitelisting

```nginx
location / {
    allow 192.168.1.0/24;
    allow 10.0.0.0/8;
    deny all;
    # ... resto configurazione
}
```

### Headers di Sicurezza Aggiuntivi

```nginx
add_header Content-Security-Policy "default-src 'self'";
add_header Referrer-Policy "strict-origin-when-cross-origin";
add_header Permissions-Policy "geolocation=(), microphone=(), camera=()";
```

## 🔍 Risoluzione Problemi

### Errori Comuni

1. **SSL Certificate not found**:
```bash
# Verifica esistenza certificati
ls -la /etc/nginx/ssl/

# Genera certificati se mancanti (vedi sezione SSL)
```

2. **Permission denied**:
```bash
# Nginx deve girare come root per porte < 1024
sudo ./start-nginx-mcp-proxy.sh
```

3. **Porta già in uso**:
```bash
# Verifica cosa usa la porta
sudo lsof -i :8443
sudo lsof -i :8080

# Ferma altri servizi se necessario
```

4. **Server MCP non risponde**:
```bash
# Verifica che il server MCP sia attivo
curl http://localhost:8000/health

# Avvia server se necessario
cd .. && ./start.sh
```

## 📚 File nella Directory

- **`nginx.conf`** - Configurazione principale nginx
- **`nginx.conf.template`** - Template per personalizzazioni
- **`start-nginx-mcp-proxy.sh`** - Script avvio nginx
- **`stop-nginx-mcp-proxy.sh`** - Script stop nginx
- **`README.md`** - Questa documentazione

## 🎛️ Personalizzazione

### Cambiare Porte

Modifica in `nginx.conf`:
```nginx
# Porta HTTP
listen 8080;  # Cambia questa

# Porta HTTPS  
listen 8443 ssl;  # Cambia questa
```

### Aggiungere Basic Auth

```bash
# Crea file password
sudo htpasswd -c /etc/nginx/.htpasswd username

# Aggiungi a nginx.conf
auth_basic "Restricted";
auth_basic_user_file /etc/nginx/.htpasswd;
```

### Load Balancing

```nginx
upstream mcp_backend {
    server 127.0.0.1:8000 weight=3;
    server 127.0.0.1:8001 weight=2;
    server 127.0.0.1:8002 weight=1;
}
```

## Modalità di utilizzo

### Modalità 1: Connessione Diretta (Semplice)
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "http://localhost:3051/sse"
    }
  }
}
```

### Modalità 2: Tramite NGINX Proxy (Sicuro)
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "http://localhost:4080/sse",
      "headers": {
        "Authorization": "Bearer mcp-token-secret-2025"
      }
    }
  }
}
```

### Modalità 3: Tramite NGINX Proxy HTTPS (Più Sicuro)
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "https://localhost:4443/sse",
      "headers": {
        "Authorization": "Bearer mcp-token-secret-2025"
      },
      "rejectUnauthorized": false
    }
  }
}
```

## Configurazione NGINX (se usato)

- **Backend**: `http://localhost:3051/sse` (servizio 1MCP Agent)
- **Proxy HTTP**: `http://localhost:80` (redirect automatico a HTTPS)
- **Proxy HTTP MCP**: `http://localhost:4080` (con Bearer Token, senza SSL)
- **Proxy HTTPS**: `https://localhost:4443` (con Bearer Token e SSL)
- **Bearer Token**: `mcp-token-secret-2025`

## Come utilizzare

### Opzione A: Uso Diretto (Senza NGINX)

1. **Avviare il servizio 1MCP Agent**
```bash
cd /workspace/db-ready/1MCP-proxy/agent
npm start
# Il servizio sarà disponibile su http://localhost:3051/sse
```

2. **Configurare VS Code**
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "http://localhost:3051/sse"
    }
  }
}
```

### Opzione B: Uso con NGINX Proxy (Con Autenticazione)

1. **Avviare il servizio 1MCP Agent**
```bash
cd /workspace/db-ready/1MCP-proxy/agent
npm start
```

2. **Avviare NGINX Proxy**
```bash
cd /workspace/db-ready/1MCP-proxy/nginx

# Avvio con configurazione predefinita
./start-nginx-proxy.sh

# Avvio con Bearer token personalizzato
./start-nginx-proxy.sh "my-custom-token-2025"

# Avvio con token e porte personalizzate
./start-nginx-proxy.sh "my-token" 8080 8443
```

**Parametri dello script:**
- `BEARER_TOKEN`: Token di autenticazione (default: `mcp-token-secret-2025`)
- `HTTP_PORT`: Porta HTTP per MCP (default: `4080`)
- `HTTPS_PORT`: Porta HTTPS per MCP (default: `4443`)

3. **Configurare VS Code** (scegli una delle opzioni)

**HTTP con Bearer Token** (consigliato):
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "http://localhost:4080/sse",
      "headers": {
        "Authorization": "Bearer mcp-token-secret-2025"
      }
    }
  }
}
```

**HTTPS con Bearer Token** (più sicuro):
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "https://localhost:4443/sse",
      "headers": {
        "Authorization": "Bearer mcp-token-secret-2025"
      },
      "rejectUnauthorized": false
    }
  }
}
```

### Test delle connessioni

**Test connessione diretta:**
```bash
curl http://localhost:3051/sse
```

**Test con NGINX HTTP:**
```bash
# Con Bearer Token (dovrebbe funzionare)
curl -H "Authorization: Bearer mcp-token-secret-2025" http://localhost:4080/sse

# Senza Bearer Token (dovrebbe restituire 401)
curl http://localhost:4080/sse

# Health check (senza autenticazione)
curl http://localhost:4080/health
```

**Test con NGINX HTTPS:**
```bash
# Con Bearer Token (dovrebbe funzionare)
curl -k -H "Authorization: Bearer mcp-token-secret-2025" https://localhost:4443/sse

# Senza Bearer Token (dovrebbe restituire 401)
curl -k https://localhost:4443/sse

# Health check (senza autenticazione)
curl -k https://localhost:4443/health
```

### 4. Fermare NGINX Proxy (se utilizzato)
```bash
./stop-nginx-proxy.sh
```

## Quando usare NGINX Proxy

### ✅ Usa NGINX quando:
- Vuoi autenticazione Bearer Token
- Hai bisogno di HTTPS per sicurezza
- Vuoi logging centralizzato
- Devi esporre il servizio pubblicamente
- Hai bisogno di rate limiting o altre funzionalità proxy

### ✅ Usa connessione diretta quando:
- Stai sviluppando localmente
- Non hai bisogno di autenticazione
- Vuoi semplicità di configurazione
- Stai facendo debug o test

## Configurazione VS Code

### Connessione Diretta (Semplice)
Nel tuo `mcp_settings.json` o `settings.json`:
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "http://localhost:3051/sse"
    }
  }
}
```

### Con NGINX HTTP (Con Autenticazione)
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "http://localhost:4080/sse",
      "headers": {
        "Authorization": "Bearer mcp-token-secret-2025"
      }
    }
  }
}
```

### Con NGINX HTTPS (Più Sicuro)
```json
{
  "mcpServers": {
    "1mcp-agent": {
      "url": "https://localhost:4443/sse",
      "headers": {
        "Authorization": "Bearer mcp-token-secret-2025"
      },
      "rejectUnauthorized": false
    }
  }
}
```

## Sicurezza (solo se usi NGINX)

- **Certificati SSL**: Vengono generati automaticamente certificati self-signed
- **Bearer Token**: `mcp-token-secret-2025` (personalizzabile in `nginx.conf`)
- **HTTPS Only**: HTTP viene automaticamente reindirizzato a HTTPS (su porta 80)
- **Security Headers**: Configurati header di sicurezza standard
- **Autenticazione**: Richiesta per tutti gli endpoint tranne `/health`

## Personalizzazione

### Cambiare il Bearer Token
Modifica la riga in `nginx.conf`:
```nginx
if ($http_authorization !~ "^Bearer IL-TUO-TOKEN-QUI$") {
```

### Cambiare le porte
Modifica le porte nel comando docker in `start-nginx-proxy.sh`:
```bash
-p 8080:80 \
-p 8443:4443 \
```

## Troubleshooting

### Verificare i logs NGINX
```bash
docker logs -f nginx-mcp-proxy
```

### Verificare che il servizio backend sia in ascolto
```bash
curl http://localhost:3051/health
```

### Verificare i certificati SSL
```bash
ls -la ssl/
```

### Ricreare i certificati SSL
```bash
rm -rf ssl/
./start-nginx-proxy.sh
```

## Porte utilizzate

- **3051**: Servizio 1MCP Agent (backend)
- **80**: HTTP redirect a HTTPS (solo con NGINX)
- **4080**: HTTP con Bearer Token (solo con NGINX)
- **4443**: HTTPS con Bearer Token (solo con NGINX)

## File del progetto

### File del progetto

### File NGINX (opzionali)
- `nginx.conf.template` - Template di configurazione NGINX
- `nginx.conf` - Configurazione NGINX generata (non modificare manualmente)
- `start-nginx-proxy.sh` - Script di avvio con parametri personalizzabili
- `stop-nginx-proxy.sh` - Script di stop
- `ssl/nginx.crt` - Certificato SSL (generato automaticamente)
- `ssl/nginx.key` - Chiave privata SSL (generata automaticamente)

### File del servizio principale
- `../agent/` - Directory del servizio 1MCP Agent
- `../agent/package.json` - Configurazione Node.js
- `../agent/src/` - Codice sorgente del servizio
