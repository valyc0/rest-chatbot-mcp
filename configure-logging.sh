#!/bin/bash

# Script per configurare il logging del MCP Server
# Modifica direttamente il file .env esistente

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env"

show_help() {
    echo "📊 Configurazione Logging MCP Server"
    echo ""
    echo "Uso: $0 [OPZIONE]"
    echo ""
    echo "Opzioni:"
    echo "  standard      Configurazione standard (troncamento a 200 caratteri)"
    echo "  long          Messaggi lunghi (troncamento a 5000 caratteri)"
    echo "  no-truncate   Disabilita troncamento (ATTENZIONE: file grandi!)"
    echo "  show          Mostra configurazione corrente"
    echo "  defaults      Mostra tutti i valori di default del sistema"
    echo "  help          Mostra questo aiuto"
    echo ""
    echo "Esempi:"
    echo "  $0 standard     # Configurazione standard"
    echo "  $0 long         # Per vedere messaggi più lunghi"
    echo "  $0 no-truncate  # Per debugging approfondito"
    echo "  $0 show         # Visualizza configurazione attuale"
    echo "  $0 defaults     # Mostra tutti i default hardcoded"
    echo ""
}

update_env_setting() {
    local key="$1"
    local value="$2"
    
    if [ ! -f "$ENV_FILE" ]; then
        echo "❌ File .env non trovato in $ENV_FILE"
        echo "💡 Copia .env.example in .env e riprova"
        exit 1
    fi
    
    if grep -q "^${key}=" "$ENV_FILE"; then
        # Aggiorna valore esistente
        sed -i "s/^${key}=.*/${key}=${value}/" "$ENV_FILE"
    else
        # Aggiungi nuovo valore
        echo "${key}=${value}" >> "$ENV_FILE"
    fi
}

show_current_config() {
    echo "📋 Configurazione attuale nel file .env:"
    echo ""
    if [ -f "$ENV_FILE" ]; then
        local truncate_length=$(grep '^LOG_TRUNCATE_LENGTH=' "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "200")
        local disable_truncation=$(grep '^LOG_DISABLE_TRUNCATION=' "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "false")
        local log_level=$(grep '^LOG_LEVEL=' "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "INFO")
        local log_dir=$(grep '^LOG_DIR=' "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "logs")
        local backup_days=$(grep '^LOG_MAX_BACKUP_DAYS=' "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "30")
        local console_output=$(grep '^LOG_CONSOLE_OUTPUT=' "$ENV_FILE" 2>/dev/null | cut -d'=' -f2 || echo "true")
        
        echo "   🔢 LOG_TRUNCATE_LENGTH=$truncate_length"
        echo "   ✂️  LOG_DISABLE_TRUNCATION=$disable_truncation"
        echo "   📊 LOG_LEVEL=$log_level"
        echo "   📁 LOG_DIR=$log_dir"
        echo "   🗓️  LOG_MAX_BACKUP_DAYS=$backup_days"
        echo "   🖥️  LOG_CONSOLE_OUTPUT=$console_output"
        echo ""
        
        if [ "$disable_truncation" = "true" ]; then
            echo "   Status: ✅ Troncamento DISABILITATO (messaggi completi)"
        else
            echo "   Status: ✂️  Troncamento ATTIVO ($truncate_length caratteri)"
        fi
    else
        echo "   ❌ File .env non trovato"
    fi
}

show_defaults() {
    echo "🏭 Valori di Default Hardcoded nel Sistema:"
    echo ""
    echo "   📊 LOG_LEVEL=INFO"
    echo "   📁 LOG_DIR=logs"
    echo "   🗓️  LOG_MAX_BACKUP_DAYS=30"
    echo "   🖥️  LOG_CONSOLE_OUTPUT=true"
    echo "   🔢 LOG_TRUNCATE_LENGTH=200"
    echo "   ✂️  LOG_DISABLE_TRUNCATION=false"
    echo ""
    echo "📋 Ordine di Priorità (dal più alto al più basso):"
    echo "   1. Variabili d'ambiente del sistema"
    echo "   2. File .env del progetto"  
    echo "   3. Default hardcoded nel codice"
    echo ""
    echo "💡 Se una variabile non è definita nel .env, viene usato il default."
}

configure_logging() {
    local config_type="$1"
    
    echo "🔧 Configurazione logging: $config_type"
    
    case "$config_type" in
        "standard")
            update_env_setting "LOG_TRUNCATE_LENGTH" "200"
            update_env_setting "LOG_DISABLE_TRUNCATION" "false"
            echo "✅ Configurazione standard applicata"
            echo "   - Troncamento: 200 caratteri"
            echo "   - Troncamento attivo: Sì"
            ;;
        "long")
            update_env_setting "LOG_TRUNCATE_LENGTH" "5000"
            update_env_setting "LOG_DISABLE_TRUNCATION" "false"
            echo "✅ Configurazione messaggi lunghi applicata"
            echo "   - Troncamento: 5000 caratteri"
            echo "   - Troncamento attivo: Sì"
            ;;
        "no-truncate")
            update_env_setting "LOG_DISABLE_TRUNCATION" "true"
            update_env_setting "LOG_TRUNCATE_LENGTH" "200"
            echo "✅ Configurazione senza troncamento applicata"
            echo "   - Troncamento: DISABILITATO"
            echo "   ⚠️  ATTENZIONE: I file di log possono diventare molto grandi!"
            ;;
        "show")
            show_current_config
            return 0
            ;;
        "defaults")
            show_defaults
            return 0
            ;;
        *)
            echo "❌ Opzione non riconosciuta: $config_type"
            show_help
            exit 1
            ;;
    esac
    
    echo ""
    show_current_config
    echo ""
    echo "📋 Per applicare le modifiche, riavvia il server:"
    echo "   ./start.sh"
    echo ""
    echo "📖 Per monitorare i log:"
    echo "   tail -f logs/mcp_unified.log"
}

main() {
    if [ $# -eq 0 ] || [ "$1" = "help" ] || [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
        show_help
        exit 0
    fi
    
    configure_logging "$1"
}

main "$@"
