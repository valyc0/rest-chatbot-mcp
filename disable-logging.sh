#!/bin/bash

# Script per disabilitare/abilitare completamente il logging del MCP Server

set -e

ENV_FILE=".env"

show_help() {
    echo "🚫 Script per Disabilitare/Abilitare Logging MCP Server"
    echo ""
    echo "Uso: $0 [comando]"
    echo ""
    echo "Comandi disponibili:"
    echo "  disable     - Disabilita completamente tutti i log"
    echo "  enable      - Riabilita il logging normale"
    echo "  status      - Mostra lo stato corrente del logging"
    echo "  help        - Mostra questo aiuto"
    echo ""
    echo "Esempi:"
    echo "  $0 disable    # Disabilita tutti i log"
    echo "  $0 enable     # Riabilita il logging"
    echo "  $0 status     # Verifica stato attuale"
}

check_env_file() {
    if [ ! -f "$ENV_FILE" ]; then
        echo "❌ File $ENV_FILE non trovato!"
        echo "   Assicurati di essere nella directory del progetto MCP."
        exit 1
    fi
}

disable_logging() {
    echo "🚫 Disabilitazione completa del logging..."
    
    # Backup del file .env
    cp "$ENV_FILE" "${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
    echo "📁 Backup creato: ${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
    
    # Imposta LOG_DISABLED=true
    if grep -q "^LOG_DISABLED=" "$ENV_FILE"; then
        sed -i 's/^LOG_DISABLED=.*/LOG_DISABLED=true/' "$ENV_FILE"
    else
        echo "" >> "$ENV_FILE"
        echo "# Logging completamente disabilitato" >> "$ENV_FILE"
        echo "LOG_DISABLED=true" >> "$ENV_FILE"
    fi
    
    # Disabilita anche console output per sicurezza
    if grep -q "^LOG_CONSOLE_OUTPUT=" "$ENV_FILE"; then
        sed -i 's/^LOG_CONSOLE_OUTPUT=.*/LOG_CONSOLE_OUTPUT=false/' "$ENV_FILE"
    fi
    
    echo "✅ Logging completamente disabilitato!"
    echo "   - Nessun file di log verrà creato"
    echo "   - Nessun output su console"
    echo "   - Prestazioni ottimizzate"
    echo ""
    echo "💡 Per riabilitare: $0 enable"
}

enable_logging() {
    echo "🔄 Riabilitazione del logging..."
    
    # Backup del file .env
    cp "$ENV_FILE" "${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
    echo "📁 Backup creato: ${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
    
    # Imposta LOG_DISABLED=false
    if grep -q "^LOG_DISABLED=" "$ENV_FILE"; then
        sed -i 's/^LOG_DISABLED=.*/LOG_DISABLED=false/' "$ENV_FILE"
    else
        echo "" >> "$ENV_FILE"
        echo "# Logging abilitato" >> "$ENV_FILE"
        echo "LOG_DISABLED=false" >> "$ENV_FILE"
    fi
    
    # Riabilita console output
    if grep -q "^LOG_CONSOLE_OUTPUT=" "$ENV_FILE"; then
        sed -i 's/^LOG_CONSOLE_OUTPUT=.*/LOG_CONSOLE_OUTPUT=true/' "$ENV_FILE"
    fi
    
    echo "✅ Logging riabilitato!"
    echo "   - File di log: logs/mcp_unified.log"
    echo "   - Output su console attivo"
    echo "   - Configurazione standard ripristinata"
    echo ""
    echo "💡 Per disabilitare: $0 disable"
}

show_status() {
    echo "📊 Stato Corrente del Logging:"
    echo "================================"
    
    if grep -q "^LOG_DISABLED=true" "$ENV_FILE" 2>/dev/null; then
        echo "🚫 LOGGING: DISABILITATO"
        echo "   ❌ Nessun file di log viene creato"
        echo "   ❌ Nessun output su console"
    elif grep -q "^LOG_DISABLED=false" "$ENV_FILE" 2>/dev/null; then
        echo "✅ LOGGING: ABILITATO"
        
        # Verifica altre configurazioni
        LOG_LEVEL=$(grep "^LOG_LEVEL=" "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "INFO")
        LOG_CONSOLE=$(grep "^LOG_CONSOLE_OUTPUT=" "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "true")
        LOG_DIR=$(grep "^LOG_DIR=" "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "logs")
        
        echo "   📊 Livello: $LOG_LEVEL"
        echo "   🖥️  Console: $LOG_CONSOLE"
        echo "   📁 Directory: $LOG_DIR"
        
        if [ -f "logs/mcp_unified.log" ]; then
            LOG_SIZE=$(du -h logs/mcp_unified.log 2>/dev/null | cut -f1 || echo "0B")
            echo "   📝 File log: logs/mcp_unified.log ($LOG_SIZE)"
        else
            echo "   📝 File log: non ancora creato"
        fi
    else
        echo "⚠️  LOGGING: CONFIGURAZIONE MANCANTE"
        echo "   🔧 Variabile LOG_DISABLED non definita"
        echo "   💡 Esegui: $0 enable per configurare"
    fi
    
    echo ""
    echo "🛠️  Comandi disponibili:"
    echo "   $0 disable  - Disabilita tutto"
    echo "   $0 enable   - Abilita logging"
}

# Main
case "${1:-help}" in
    "disable")
        check_env_file
        disable_logging
        ;;
    "enable")
        check_env_file
        enable_logging
        ;;
    "status")
        check_env_file
        show_status
        ;;
    "help"|"--help"|"-h")
        show_help
        ;;
    *)
        echo "❌ Comando non riconosciuto: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
