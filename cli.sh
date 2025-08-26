#!/bin/bash

# Script CLI per interagire con il MCP REST Chatbot
# Utilizza: ./cli.sh

echo "🤖 MCP REST Chatbot CLI"
echo "======================"
echo "Scrivi le tue domande e premi INVIO per ricevere una risposta."
echo "Scrivi 'quit' o 'exit' per uscire."
echo "Scrivi 'help' per vedere i comandi disponibili."
echo ""

# Configurazione default
SERVER_URL="http://localhost:8000"
API_ENDPOINT="/api/v1/query"
PROVIDER="gemini"
MODEL="gemini-2.5-flash"
MAX_STEPS=15
TEMPERATURE=0.1

# Funzione per mostrare l'help
show_help() {
    echo "Comandi disponibili:"
    echo "  help          - Mostra questo messaggio di aiuto"
    echo "  config        - Mostra la configurazione attuale"
    echo "  set provider <nome>  - Imposta il provider (gemini, openai, etc.)"
    echo "  set model <nome>     - Imposta il modello"
    echo "  set temp <valore>    - Imposta la temperatura (0.0-1.0)"
    echo "  set steps <numero>   - Imposta il numero massimo di step"
    echo "  quit/exit     - Esce dal programma"
    echo ""
}

# Funzione per mostrare la configurazione
show_config() {
    echo "Configurazione attuale:"
    echo "  Server URL: $SERVER_URL"
    echo "  Provider: $PROVIDER"
    echo "  Model: $MODEL"
    echo "  Temperature: $TEMPERATURE"
    echo "  Max Steps: $MAX_STEPS"
    echo ""
}

# Funzione per effettuare la chiamata curl
make_query() {
    local prompt="$1"
    
    echo "🔄 Elaborazione in corso..."
    echo ""
    
    # Prepara il JSON payload
    local json_payload=$(cat <<EOF
{
    "prompt": "$prompt",
    "provider": "$PROVIDER",
    "model": "$MODEL",
    "max_steps": $MAX_STEPS,
    "temperature": $TEMPERATURE
}
EOF
)
    
    # Effettua la chiamata curl
    local response=$(curl -s -X POST "${SERVER_URL}${API_ENDPOINT}" \
        -H "Content-Type: application/json" \
        -d "$json_payload" 2>/dev/null)
    
    # Controlla se la chiamata è andata a buon fine
    if [ $? -eq 0 ] && [ -n "$response" ]; then
        echo "🤖 Risposta:"
        echo "============"
        
        # Prova a formattare la risposta JSON se possibile
        if command -v jq &> /dev/null; then
            echo "$response" | jq -r '.response // .answer // .result // .' 2>/dev/null || echo "$response"
        else
            # Se jq non è disponibile, mostra la risposta raw ma prova a renderla più leggibile
            echo "$response" | sed 's/{"response":/\n/' | sed 's/,"timestamp":/\n\nTimestamp:/' | sed 's/}$//' | sed 's/^"//;s/"$//'
        fi
    else
        echo "❌ Errore nella chiamata al server. Verifica che il server sia in esecuzione su $SERVER_URL"
        echo "   Puoi avviare il server con: ./start.sh"
    fi
    
    echo ""
}

# Funzione per gestire i comandi di configurazione
handle_config_command() {
    case "$1" in
        "provider")
            if [ -n "$2" ]; then
                PROVIDER="$2"
                echo "✅ Provider impostato a: $PROVIDER"
            else
                echo "❌ Specificare un provider. Esempio: set provider gemini"
            fi
            ;;
        "model")
            if [ -n "$2" ]; then
                MODEL="$2"
                echo "✅ Model impostato a: $MODEL"
            else
                echo "❌ Specificare un modello. Esempio: set model gemini-2.5-flash"
            fi
            ;;
        "temp"|"temperature")
            if [ -n "$2" ]; then
                TEMPERATURE="$2"
                echo "✅ Temperature impostata a: $TEMPERATURE"
            else
                echo "❌ Specificare una temperatura. Esempio: set temp 0.1"
            fi
            ;;
        "steps")
            if [ -n "$2" ]; then
                MAX_STEPS="$2"
                echo "✅ Max steps impostati a: $MAX_STEPS"
            else
                echo "❌ Specificare il numero di step. Esempio: set steps 15"
            fi
            ;;
        *)
            echo "❌ Parametro sconosciuto: $1"
            echo "   Parametri disponibili: provider, model, temp, steps"
            ;;
    esac
    echo ""
}

# Controlla se il server è raggiungibile
echo "🔍 Verifica connessione al server..."
if curl -s --connect-timeout 5 "$SERVER_URL/docs" > /dev/null 2>&1; then
    echo "✅ Server raggiungibile su $SERVER_URL"
else
    echo "⚠️  Server non raggiungibile su $SERVER_URL"
    echo "   Assicurati che il server sia in esecuzione con: ./start.sh"
fi

echo ""
show_config

# Loop principale per l'interazione
while true; do
    echo -n "💬 Tu: "
    read -r user_input
    
    # Controlla se l'input è vuoto
    if [ -z "$user_input" ]; then
        continue
    fi
    
    # Gestisce i comandi speciali
    case "$user_input" in
        "quit"|"exit")
            echo "👋 Arrivederci!"
            break
            ;;
        "help")
            show_help
            continue
            ;;
        "config")
            show_config
            continue
            ;;
        "set "*)
            # Parsing del comando set
            set_command=$(echo "$user_input" | cut -d' ' -f2)
            set_value=$(echo "$user_input" | cut -d' ' -f3-)
            handle_config_command "$set_command" "$set_value"
            continue
            ;;
        *)
            # Effettua la query al server
            make_query "$user_input"
            ;;
    esac
done
