#!/bin/bash

# Script di backup per rest-chatbot-mcp
# Crea un tar.gz con timestamp nella directory parent

set -e  # Exit on any error

# Colori per output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🗄️  BACKUP SCRIPT - rest-chatbot-mcp${NC}"
echo "=================================================="

# Directory corrente (dovrebbe essere rest-chatbot-mcp)
SOURCE_DIR="/workspace/db-ready/rest-chatbot-mcp"
BACKUP_DIR="/workspace/db-ready"

# Verifica che siamo nella directory corretta
if [ ! -d "$SOURCE_DIR" ]; then
    echo -e "${RED}❌ Errore: Directory sorgente non trovata: $SOURCE_DIR${NC}"
    exit 1
fi

# Verifica che la directory di backup esista
if [ ! -d "$BACKUP_DIR" ]; then
    echo -e "${RED}❌ Errore: Directory di backup non trovata: $BACKUP_DIR${NC}"
    exit 1
fi

# Genera timestamp (formato: YYYY-MM-DD_HH-MM)
TIMESTAMP=$(date "+%Y-%m-%d_%H-%M")

# Nome del file di backup
BACKUP_FILENAME="rest-chatbot-mcp_backup_${TIMESTAMP}.tar.gz"
BACKUP_PATH="${BACKUP_DIR}/${BACKUP_FILENAME}"

echo -e "${YELLOW}📅 Timestamp: ${TIMESTAMP}${NC}"
echo -e "${YELLOW}📁 Directory sorgente: ${SOURCE_DIR}${NC}"
echo -e "${YELLOW}💾 File di backup: ${BACKUP_PATH}${NC}"
echo

# Lista delle esclusioni
EXCLUDE_PATTERNS=(
    "--exclude=chatbot-ui/node_modules"
    "--exclude=__pycache__"
    "--exclude=*.pyc"
    "--exclude=*.pyo"
    "--exclude=.git"
    "--exclude=.env"
    "--exclude=logs"
    "--exclude=*.tmp"
    "--exclude=*.temp"
    "--exclude=.DS_Store"
    "--exclude=Thumbs.db"
)

echo -e "${BLUE}🚫 Esclusioni applicate:${NC}"
for pattern in "${EXCLUDE_PATTERNS[@]}"; do
    echo "   ${pattern#--exclude=}"
done
echo

# Esegui il backup
echo -e "${BLUE}🔄 Creazione backup in corso...${NC}"

# Cambia nella directory parent per creare l'archivio con path relativi
cd "$BACKUP_DIR"

# Crea il tar.gz con le esclusioni
if tar -czf "$BACKUP_FILENAME" "${EXCLUDE_PATTERNS[@]}" -C . "rest-chatbot-mcp"; then
    
    # Calcola la dimensione del file
    BACKUP_SIZE=$(du -h "$BACKUP_PATH" | cut -f1)
    
    echo -e "${GREEN}✅ Backup completato con successo!${NC}"
    echo
    echo -e "${GREEN}📦 File creato: ${BACKUP_FILENAME}${NC}"
    echo -e "${GREEN}📏 Dimensione: ${BACKUP_SIZE}${NC}"
    echo -e "${GREEN}📍 Percorso completo: ${BACKUP_PATH}${NC}"
    
    # Mostra il contenuto dell'archivio (primi 20 file)
    echo
    echo -e "${BLUE}📋 Contenuto dell'archivio (primi 20 file):${NC}"
    tar -tzf "$BACKUP_FILENAME" | head -20
    
    TOTAL_FILES=$(tar -tzf "$BACKUP_FILENAME" | wc -l)
    echo "   ... e altri $((TOTAL_FILES - 20)) file (totale: $TOTAL_FILES)"
    
    echo
    echo -e "${YELLOW}💡 Per estrarre il backup:${NC}"
    echo "   cd $BACKUP_DIR"
    echo "   tar -xzf $BACKUP_FILENAME"
    
    echo
    echo -e "${YELLOW}💡 Per verificare il contenuto:${NC}"
    echo "   tar -tzf $BACKUP_PATH"
    
else
    echo -e "${RED}❌ Errore durante la creazione del backup${NC}"
    exit 1
fi

echo
echo -e "${GREEN}🎉 Backup completato!${NC}"
