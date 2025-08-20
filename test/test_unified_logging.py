#!/usr/bin/env python3
"""
Script di test per il sistema di logging unificato
"""

import requests
import json
import time
from datetime import datetime

# Configurazione del server di test
SERVER_URL = "http://localhost:8000"

def test_unified_logging():
    """Testa il sistema di logging unificato"""
    
    print("🧪 Test del Sistema di Logging Unificato")
    print("=" * 60)
    print("📝 Ogni richiesta avrà un ID univoco che traccia tutti i log")
    print("📁 Tutti i log vanno in: logs/mcp_unified.log")
    print("🔍 Usa 'tail -f logs/mcp_unified.log' per monitorare in tempo reale")
    print()
    
    # Test 1: Health Check
    print("📊 Test 1: Health Check")
    try:
        response = requests.get(f"{SERVER_URL}/health")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Server Status: {data.get('status', 'unknown')}")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 2: Query Semplice
    print("📊 Test 2: Query Semplice (traccia completa)")
    try:
        query_data = {
            "prompt": "Ciao! Puoi spiegarmi come funziona il logging?",
            "user_id": "test_user_unified",
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "max_steps": 2,
            "temperature": 0.7
        }
        
        print(f"   Invio query: {query_data['prompt']}")
        print("   🔍 Controlla logs/mcp_unified.log per vedere tutti i dettagli con lo stesso ID!")
        
        start_time = time.time()
        response = requests.post(
            f"{SERVER_URL}/api/v1/query",
            json=query_data,
            headers={"Content-Type": "application/json"}
        )
        
        exec_time = time.time() - start_time
        print(f"   Status: {response.status_code}")
        print(f"   Tempo totale: {exec_time:.3f}s")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Provider: {data.get('provider', 'unknown')}")
            print(f"   Tempo server: {data.get('execution_time', 0):.3f}s")
            response_text = data.get('response', '')
            print(f"   Risposta ({len(response_text)} chars): {response_text[:100]}...")
        else:
            print(f"   Errore: {response.text}")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 3: Query con Context
    print("📊 Test 3: Query con Context (stesso utente)")
    try:
        query_data = {
            "prompt": "Ricordi cosa ti ho chiesto prima?",
            "user_id": "test_user_unified",
            "provider": "gemini",
            "use_context": True,
            "max_steps": 1
        }
        
        print(f"   Query con context: {query_data['prompt']}")
        print("   🔍 Questa query dovrebbe usare il contesto della precedente!")
        
        start_time = time.time()
        response = requests.post(
            f"{SERVER_URL}/api/v1/query",
            json=query_data,
            headers={"Content-Type": "application/json"}
        )
        
        exec_time = time.time() - start_time
        print(f"   Status: {response.status_code}")
        print(f"   Tempo: {exec_time:.3f}s")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Context usato: {data.get('context_used', False)}")
            print(f"   Messaggi context: {data.get('context_messages_count', 0)}")
            response_text = data.get('response', '')
            print(f"   Risposta ({len(response_text)} chars): {response_text[:100]}...")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 4: Errore per testare logging degli errori
    print("📊 Test 4: Test Errore (provider inesistente)")
    try:
        query_data = {
            "prompt": "Test errore",
            "user_id": "test_error_unified",
            "provider": "provider_che_non_esiste",
            "model": "model_inesistente"
        }
        
        print(f"   Invio query con provider inesistente")
        print("   🔍 L'errore dovrebbe essere tracciato con ID univoco!")
        
        response = requests.post(
            f"{SERVER_URL}/api/v1/query",
            json=query_data,
            headers={"Content-Type": "application/json"}
        )
        
        print(f"   Status: {response.status_code}")
        print(f"   Risposta: {response.text[:200]}...")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 5: Memory Stats
    print("📊 Test 5: Memory Stats")
    try:
        response = requests.get(f"{SERVER_URL}/api/v1/memory/stats")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Utenti attivi: {data.get('active_users', 0)}")
            print(f"   Limite memoria: {data.get('memory_limit', 0)}")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    print("✅ Test completati!")
    print()
    print("🔍 COME ANALIZZARE I LOG:")
    print("=" * 60)
    print("1. Apri il file di log unificato:")
    print("   tail -f logs/mcp_unified.log")
    print()
    print("2. Cerca per ID specifico (es. A1B2C3D4):")
    print("   grep 'A1B2C3D4' logs/mcp_unified.log")
    print()
    print("3. Vedi solo gli errori:")
    print("   grep 'ERROR' logs/mcp_unified.log")
    print()
    print("4. Vedi tutte le query MCP:")
    print("   grep 'MCP_QUERY' logs/mcp_unified.log")
    print()
    print("5. Filtra per utente specifico:")
    print("   grep 'test_user_unified' logs/mcp_unified.log")
    print()
    print("📊 FORMATO DEL LOG:")
    print("TIMESTAMP | REQUEST_ID | LEVEL | LOGGER | FUNZIONE:LINEA | MESSAGGIO")


if __name__ == "__main__":
    test_unified_logging()
