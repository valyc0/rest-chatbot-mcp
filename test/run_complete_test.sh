#!/bin/bash

# Script di avvio per il test completo del sistema REST Chatbot MCP

echo "🧪 TEST COMPLETO SISTEMA REST CHATBOT MCP"
echo "=========================================="

# Colori per output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Directory del progetto
PROJECT_DIR="/workspace/db-ready/rest-chatbot-mcp"
cd "$PROJECT_DIR"

echo "📁 Directory di lavoro: $PROJECT_DIR"

# Verifica che il server sia in esecuzione
echo "🔍 Verifica stato server..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Server MCP raggiungibile su http://localhost:8000${NC}"
else
    echo -e "${RED}❌ Server MCP non raggiungibile!${NC}"
    echo -e "${YELLOW}⚠️  Avvia il server con: ./start.sh${NC}"
    echo ""
    read -p "Continuare comunque? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Test interrotti."
        exit 1
    fi
fi

# Verifica dipendenze Python
echo "🐍 Verifica dipendenze Python..."
if python3 -c "import aiohttp, asyncio" 2>/dev/null; then
    echo -e "${GREEN}✅ Dipendenze Python disponibili${NC}"
else
    echo -e "${YELLOW}⚠️  Installazione dipendenze mancanti...${NC}"
    pip install aiohttp asyncio
fi

echo ""
echo "🚀 Avvio test completo del sistema..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Esegui il test
python3 test_complete_system.py

# Salva il codice di uscita
exit_code=$?

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Mostra risultato finale
if [ $exit_code -eq 0 ]; then
    echo -e "${GREEN}🎉 TUTTI I TEST COMPLETATI CON SUCCESSO!${NC}"
    echo ""
    echo "📊 Il sistema REST Chatbot MCP funziona correttamente:"
    echo "  ✅ Server disponibile e responsivo"
    echo "  ✅ Provider AI configurati correttamente" 
    echo "  ✅ Database Oracle accessibile"
    echo "  ✅ Query Gemini e Gemini-2.5-flash funzionanti"
    echo "  ✅ Sistema memoria conversazioni operativo"
    echo "  ✅ Reset memoria funzionante"
    echo "  ✅ Statistiche sistema disponibili"
    echo ""
    echo "🔗 Puoi ora utilizzare il sistema tramite:"
    echo "  • API REST: http://localhost:8000/docs"
    echo "  • UI Web: http://localhost:3000 (se avviata)"
    echo "  • cURL: vedi esempi nel README.md"
    
elif [ $exit_code -eq 130 ]; then
    echo -e "${YELLOW}🛑 Test interrotti dall'utente${NC}"
    
else
    echo -e "${RED}❌ ALCUNI TEST SONO FALLITI${NC}"
    echo ""
    echo "🔧 Verifica:"
    echo "  • Server MCP in esecuzione: ./start.sh"
    echo "  • Database Oracle configurato"
    echo "  • Chiavi API Gemini e OpenRouter nel file .env"
    echo "  • Log del server per errori dettagliati"
    echo ""
    echo "📋 Per debug dettagliato:"
    echo "  • Controlla logs/mcp_unified.log"
    echo "  • Esegui: curl http://localhost:8000/health"
    echo "  • Verifica configurazione in mcp_config.json"
fi

echo ""
echo "⏰ Test completati: $(date)"
exit $exit_code
