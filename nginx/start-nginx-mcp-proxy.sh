#!/bin/bash

# Script per avviare NGINX Proxy per REST Chatbot MCP Server
# 
# Utilizzo: ./start-nginx-mcp-proxy.sh [BEARER_TOKEN] [HTTP_PORT] [HTTPS_PORT]
#
# Parametri:
#   BEARER_TOKEN  - Token di autenticazione (default: mcp-chatbot-2025)
#   HTTP_PORT     - Porta HTTP per MCP (default: 8080) 
#   HTTPS_PORT    - Porta HTTPS per MCP (default: 8443)
#
# Esempi:
#   ./start-nginx-mcp-proxy.sh
#   ./start-nginx-mcp-proxy.sh "my-custom-token-2025"
#   ./start-nginx-mcp-proxy.sh "my-token" 8080 8443

# Parametri configurabili
BEARER_TOKEN=${1:-"mcp-chatbot-2025"}
HTTP_PORT=${2:-"8080"}
HTTPS_PORT=${3:-"8443"}

echo "🚀 Avvio NGINX Proxy per REST Chatbot MCP Server..."
echo "Configurazione:"
echo "  - HTTP: http://localhost:80 (redirect a HTTPS)"
echo "  - HTTP MCP: http://localhost:$HTTP_PORT (con Bearer Token)"
echo "  - HTTPS: https://localhost:$HTTPS_PORT"
echo "  - Backend: http://localhost:8000 (REST Chatbot MCP Server)"
echo "  - Bearer Token: $BEARER_TOKEN"
echo ""

# Crea directory per i certificati SSL se non esiste
mkdir -p $(pwd)/ssl

# Genera il file nginx.conf dal template sostituendo il Bearer token e le porte
echo "🔧 Generazione configurazione nginx con Bearer token e porte personalizzate..."
sed -e "s/BEARER_TOKEN_PLACEHOLDER/$BEARER_TOKEN/g" \
    -e "s/HTTP_PORT_PLACEHOLDER/$HTTP_PORT/g" \
    -e "s/HTTPS_PORT_PLACEHOLDER/$HTTPS_PORT/g" \
    nginx.conf.template > nginx.conf
echo "✅ Configurazione nginx generata"

# Genera certificati SSL self-signed se non esistono
if [ ! -f "$(pwd)/ssl/nginx.crt" ] || [ ! -f "$(pwd)/ssl/nginx.key" ]; then
    echo "📋 Generazione certificati SSL self-signed..."
    
    # Crea il certificato SSL
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout $(pwd)/ssl/nginx.key \
        -out $(pwd)/ssl/nginx.crt \
        -subj "/C=IT/ST=Italy/L=City/O=Organization/OU=OrgUnit/CN=localhost"
    
    echo "✅ Certificati SSL generati"
else
    echo "✅ Certificati SSL già presenti"
fi

# Testa la configurazione nginx
echo "🔧 Test configurazione nginx..."
docker run --rm \
    -v $(pwd)/nginx.conf:/etc/nginx/nginx.conf:ro \
    -v $(pwd)/ssl:/etc/nginx/ssl:ro \
    nginx:alpine nginx -t

if [ $? -ne 0 ]; then
    echo "❌ Errore nella configurazione nginx"
    exit 1
fi

echo "✅ Configurazione nginx OK"

# Verifica che il servizio MCP REST Server sia in ascolto
echo "🔍 Verifica che il servizio MCP REST Server sia in ascolto su localhost:8000..."
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "⚠️  ATTENZIONE: Il servizio MCP REST Server non sembra essere in ascolto su localhost:8000"
    echo "   Assicurati che il servizio sia avviato prima di continuare"
    echo "   Puoi avviarlo con: ./start.sh"
    echo ""
fi

# Ferma eventuali container nginx esistenti
echo "🧹 Pulizia container precedenti..."
docker stop nginx-mcp-chatbot-proxy 2>/dev/null || true
docker rm nginx-mcp-chatbot-proxy 2>/dev/null || true

# Avvia NGINX in Docker
echo "🐳 Avvio container NGINX..."
docker run -d \
    --name nginx-mcp-chatbot-proxy \
    --network host \
    -v $(pwd)/nginx.conf:/etc/nginx/nginx.conf:ro \
    -v $(pwd)/ssl:/etc/nginx/ssl:ro \
    -p 80:80 \
    -p $HTTP_PORT:$HTTP_PORT \
    -p $HTTPS_PORT:$HTTPS_PORT \
    nginx:alpine

# Verifica che il container sia avviato
if [ $? -eq 0 ]; then
    echo "✅ NGINX Proxy avviato con successo!"
    echo ""
    echo "📡 Endpoint disponibili:"
    echo "  - HTTP:  http://localhost (redirect a HTTPS)"
    echo "  - HTTP MCP: http://localhost:$HTTP_PORT (con Bearer Token, senza SSL)"
    echo "  - HTTPS: https://localhost:$HTTPS_PORT"
    echo "  - Health HTTP: http://localhost:$HTTP_PORT/health (senza autenticazione)"
    echo "  - Health HTTPS: https://localhost:$HTTPS_PORT/health (senza autenticazione)"
    echo ""
    echo "🔐 Autenticazione Bearer Token:"
    echo "  Authorization: Bearer $BEARER_TOKEN"
    echo ""
    echo "📋 Esempio di utilizzo con curl (API REST):"
    echo "  # Test Health Check"
    echo "  curl http://localhost:$HTTP_PORT/health"
    echo ""
    echo "  # Query MCP con Bearer Token"
    echo "  curl -X POST http://localhost:$HTTP_PORT/api/v1/query \\"
    echo "    -H 'Authorization: Bearer $BEARER_TOKEN' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"prompt\":\"test query\",\"provider\":\"gemini\"}'"
    echo ""
    echo "  # Versione HTTPS (ignora certificato self-signed)"
    echo "  curl -k -X POST https://localhost:$HTTPS_PORT/api/v1/query \\"
    echo "    -H 'Authorization: Bearer $BEARER_TOKEN' \\"
    echo "    -H 'Content-Type: application/json' \\"
    echo "    -d '{\"prompt\":\"test query\",\"provider\":\"gemini\"}'"
    echo ""
    echo "📊 Per vedere i logs:"
    echo "  docker logs -f nginx-mcp-chatbot-proxy"
    echo ""
    echo "🛑 Per fermare:"
    echo "  docker stop nginx-mcp-chatbot-proxy && docker rm nginx-mcp-chatbot-proxy"
else
    echo "❌ Errore nell'avvio del container NGINX"
    exit 1
fi

# Mostra lo status del container
echo "📋 Status container:"
docker ps | grep nginx-mcp-chatbot-proxy
