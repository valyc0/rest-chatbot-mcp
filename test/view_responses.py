#!/usr/bin/env python3
"""
Script per visualizzare le risposte salvate dai test
"""

import os
import glob
from datetime import datetime
import argparse

def list_response_files():
    """Lista tutti i file di risposte disponibili"""
    pattern = "*_responses_*.txt"
    files = glob.glob(pattern)
    
    if not files:
        print("❌ Nessun file di risposte trovato")
        return []
    
    print("📄 File di risposte disponibili:")
    files.sort(key=os.path.getmtime, reverse=True)  # Più recenti prima
    
    for i, file in enumerate(files, 1):
        stat = os.stat(file)
        size = stat.st_size
        mtime = datetime.fromtimestamp(stat.st_mtime)
        
        # Formato dimensioni
        if size < 1024:
            size_str = f"{size} B"
        elif size < 1024*1024:
            size_str = f"{size/1024:.1f} KB"
        else:
            size_str = f"{size/(1024*1024):.1f} MB"
        
        print(f"  {i}. {file}")
        print(f"     📊 Dimensione: {size_str}")
        print(f"     🕐 Creato: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
    
    return files

def view_response_file(filename, query_filter=None, limit=None):
    """Visualizza il contenuto di un file di risposte"""
    if not os.path.exists(filename):
        print(f"❌ File non trovato: {filename}")
        return
    
    print(f"📖 Visualizzazione file: {filename}")
    print("=" * 100)
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Dividi in sezioni
        sections = content.split('=' * 100)
        
        count = 0
        for section in sections:
            section = section.strip()
            if not section:
                continue
            
            # Filtro per query se specificato
            if query_filter and query_filter.lower() not in section.lower():
                continue
            
            print(section)
            print('=' * 100)
            
            count += 1
            if limit and count >= limit:
                print(f"\n... (limitato a {limit} risposte)")
                break
        
        if count == 0:
            print("❌ Nessuna risposta trovata con i filtri specificati")
        else:
            print(f"\n📊 Visualizzate {count} risposte")
            
    except Exception as e:
        print(f"❌ Errore nella lettura del file: {e}")

def search_in_responses(search_term, case_sensitive=False):
    """Cerca un termine in tutti i file di risposte"""
    pattern = "*_responses_*.txt"
    files = glob.glob(pattern)
    
    if not files:
        print("❌ Nessun file di risposte trovato")
        return
    
    print(f"🔍 Ricerca '{search_term}' nei file di risposte...")
    print("=" * 100)
    
    total_matches = 0
    
    for file in files:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Preparazione ricerca
            search_content = content if case_sensitive else content.lower()
            search_target = search_term if case_sensitive else search_term.lower()
            
            if search_target in search_content:
                # Conta le occorrenze
                matches = search_content.count(search_target)
                total_matches += matches
                
                print(f"📄 File: {file}")
                print(f"   🎯 Trovate {matches} occorrenze")
                
                # Mostra contesto delle prime 3 occorrenze
                lines = content.split('\n')
                shown = 0
                for i, line in enumerate(lines):
                    line_check = line if case_sensitive else line.lower()
                    if search_target in line_check and shown < 3:
                        start = max(0, i-1)
                        end = min(len(lines), i+2)
                        
                        print(f"   📝 Contesto (linea {i+1}):")
                        for j in range(start, end):
                            prefix = "   >>> " if j == i else "       "
                            print(f"{prefix}{lines[j]}")
                        print()
                        shown += 1
                
                print("-" * 50)
        
        except Exception as e:
            print(f"❌ Errore nella lettura di {file}: {e}")
    
    print(f"📊 Totale occorrenze trovate: {total_matches}")

def main():
    parser = argparse.ArgumentParser(description="Visualizza risposte salvate dai test")
    parser.add_argument('-l', '--list', action='store_true', help="Lista tutti i file di risposte")
    parser.add_argument('-f', '--file', help="File specifico da visualizzare")
    parser.add_argument('-q', '--query', help="Filtra per query contenente questo testo")
    parser.add_argument('-n', '--limit', type=int, help="Limita numero di risposte visualizzate")
    parser.add_argument('-s', '--search', help="Cerca termine in tutti i file")
    parser.add_argument('-c', '--case-sensitive', action='store_true', help="Ricerca case-sensitive")
    parser.add_argument('-r', '--recent', action='store_true', help="Mostra il file più recente")
    
    args = parser.parse_args()
    
    if args.list or (not args.file and not args.search and not args.recent):
        files = list_response_files()
        if not files:
            return
        
        if not args.list and files:
            print("\n💡 Usa:")
            print(f"  python3 {__file__} -f {files[0]} # Visualizza file più recente")
            print(f"  python3 {__file__} -r          # Visualizza file più recente")
            print(f"  python3 {__file__} -s TERMO    # Cerca termine")
    
    elif args.recent:
        files = list_response_files()
        if files:
            print(f"\n📖 Visualizzazione file più recente: {files[0]}")
            view_response_file(files[0], args.query, args.limit)
    
    elif args.file:
        view_response_file(args.file, args.query, args.limit)
    
    elif args.search:
        search_in_responses(args.search, args.case_sensitive)

if __name__ == "__main__":
    main()
