#!/bin/bash

# Script per eseguire un test di esempio delle funzionalità

echo "🧪 TEST DI ESEMPIO - Sistema REST Chatbot MCP"
echo "============================================="

# Colori
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PROJECT_DIR="/workspace/db-ready/rest-chatbot-mcp"
cd "$PROJECT_DIR"

echo "📁 Directory: $PROJECT_DIR"

# Verifica server
echo "🔍 Verifica server..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Server raggiungibile${NC}"
else
    echo -e "${RED}❌ Server non raggiungibile${NC}"
    echo -e "${YELLOW}Avvia il server con: ./start.sh${NC}"
    exit 1
fi

echo ""
echo "🚀 Esecuzione test di esempio..."
echo ""

# Test 1: Health check
echo "1️⃣  Test health check:"
curl -s http://localhost:8000/health | jq '.status' || echo "❌ Errore health check"

echo ""

# Test 2: Lista provider
echo "2️⃣  Test lista provider:"
curl -s http://localhost:8000/api/v1/providers | jq '.[].name' || echo "❌ Errore lista provider"

echo ""

# Test 3: Statistiche memoria
echo "3️⃣  Test statistiche memoria:"
curl -s http://localhost:8000/api/v1/memory/stats | jq '.active_users' || echo "❌ Errore statistiche"

echo ""

# Test 4: Query semplice con OpenRouter (più stabile)
echo "4️⃣  Test query semplice:"
RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Ciao, dimmi lo stato del sistema",
    "provider": "openrouter",
    "max_steps": 2
  }')

if echo "$RESPONSE" | jq -e '.response' > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Query riuscita${NC}"
    echo "📝 Risposta:" 
    echo "$RESPONSE" | jq -r '.response' | head -3
    echo "⏱️  Tempo: $(echo "$RESPONSE" | jq -r '.execution_time')s"
else
    echo -e "${RED}❌ Query fallita${NC}"
    echo "$RESPONSE"
fi

echo ""

# Test 5: Test rapido se disponibile
if [ -f "quick_test.py" ]; then
    echo "5️⃣  Esecuzione quick test (primi 2 test):"
    echo ""
    
    # Esegui solo i primi test del quick_test
    timeout 60 python3 -c "
import asyncio
import sys
import os
sys.path.insert(0, '.')
from quick_test import QuickTester

async def limited_test():
    async with QuickTester() as tester:
        print('🔍 Test Gemini con FRAUD_CONTROL...')
        result = await tester.execute_query(
            'mostra informazioni sulla tabella FRAUD_CONTROL', 
            'gemini', 
            'gemini-1.5-flash'
        )
        if result['success']:
            print(f'✅ Successo! Tempo: {result[\"execution_time\"]:.2f}s')
            print(f'📝 Preview: {result[\"response\"][:100]}...')
        else:
            print(f'❌ Errore: {result[\"error\"]}')
        
        print('\n📊 Test statistiche memoria...')
        stats = await tester.test_memory_stats()
        if 'error' not in stats:
            print(f'✅ Successo! Utenti attivi: {stats.get(\"active_users\", 0)}')
        else:
            print(f'❌ Errore: {stats[\"error\"]}')

try:
    asyncio.run(limited_test())
except Exception as e:
    print(f'❌ Errore durante test: {e}')
" 2>/dev/null

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Quick test completato${NC}"
    else
        echo -e "${YELLOW}⚠️  Quick test parziale o timeout${NC}"
    fi
else
    echo "5️⃣  Quick test non disponibile"
fi

echo ""
echo "=" * 45
echo -e "${BLUE}📊 ESEMPIO TEST COMPLETATO${NC}"
echo ""
echo "Per test completi esegui:"
echo "  • ./run_complete_test.sh    # Test completo"
echo "  • python3 quick_test.py     # Test rapido"
echo "  • python3 test_complete_system.py  # Test dettagliato"
echo ""
echo "📋 API disponibili:"
echo "  • GET  /health               # Stato server"
echo "  • GET  /api/v1/providers     # Lista provider"
echo "  • POST /api/v1/query         # Esecuzione query"
echo "  • GET  /api/v1/memory/stats  # Statistiche memoria"
echo "  • DEL  /api/v1/memory/clear  # Reset memoria"
echo ""
echo "📖 Documentazione completa: TEST_DOCUMENTATION.md"
