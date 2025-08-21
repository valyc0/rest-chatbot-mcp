#!/bin/bash

# Script per fermare NGINX Proxy per REST Chatbot MCP Server

echo "🛑 Fermando NGINX Proxy per REST Chatbot MCP Server..."

# Ferma e rimuovi il container
echo "🧹 Fermando container nginx-mcp-chatbot-proxy..."
docker stop nginx-mcp-chatbot-proxy 2>/dev/null || echo "⚠️  Container non in esecuzione"
docker rm nginx-mcp-chatbot-proxy 2>/dev/null || echo "⚠️  Container non esistente"

echo "✅ NGINX Proxy fermato"

# Mostra i container attivi per conferma
echo "📋 Container nginx attivi:"
docker ps | grep nginx || echo "Nessun container nginx attivo"
