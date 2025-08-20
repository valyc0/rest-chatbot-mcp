#!/usr/bin/env python3
"""
Script di test per verificare il sistema di logging dettagliato
"""

import requests
import json
import time
from datetime import datetime

# Configurazione del server di test
SERVER_URL = "http://localhost:8000"

def test_logging_system():
    """Testa il sistema di logging con diverse richieste"""
    
    print("🧪 Inizio test del sistema di logging dettagliato")
    print("=" * 60)
    
    # Test 1: Richiesta di salute
    print("📊 Test 1: Health Check")
    try:
        response = requests.get(f"{SERVER_URL}/health")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Status Server: {data.get('status', 'unknown')}")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 2: Query semplice
    print("📊 Test 2: Query semplice")
    try:
        query_data = {
            "prompt": "Ciao, come stai?",
            "user_id": "test_user_123",
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "max_steps": 2,
            "temperature": 0.7
        }
        
        print(f"   Invio query: {query_data['prompt']}")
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
            print(f"   Provider usato: {data.get('provider', 'unknown')}")
            print(f"   Tempo server: {data.get('execution_time', 0):.3f}s")
            response_text = data.get('response', '')
            print(f"   Risposta ({len(response_text)} chars): {response_text[:100]}...")
        else:
            print(f"   Errore: {response.text}")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 3: Query con contesto
    print("📊 Test 3: Query con contesto")
    try:
        query_data = {
            "prompt": "Ricordi cosa ti ho chiesto prima?",
            "user_id": "test_user_123",
            "provider": "gemini",
            "use_context": True,
            "max_steps": 1
        }
        
        print(f"   Invio query con contesto: {query_data['prompt']}")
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
            print(f"   Contesto usato: {data.get('context_used', False)}")
            print(f"   Messaggi contesto: {data.get('context_messages_count', 0)}")
            response_text = data.get('response', '')
            print(f"   Risposta ({len(response_text)} chars): {response_text[:100]}...")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 4: Query con errore (provider non esistente)
    print("📊 Test 4: Query con errore")
    try:
        query_data = {
            "prompt": "Test errore",
            "user_id": "test_error",
            "provider": "provider_inesistente",
            "model": "model_inesistente"
        }
        
        print(f"   Invio query con provider inesistente")
        start_time = time.time()
        
        response = requests.post(
            f"{SERVER_URL}/api/v1/query",
            json=query_data,
            headers={"Content-Type": "application/json"}
        )
        
        exec_time = time.time() - start_time
        print(f"   Status: {response.status_code}")
        print(f"   Tempo: {exec_time:.3f}s")
        print(f"   Risposta errore: {response.text[:200]}...")
        print()
    except Exception as e:
        print(f"   Errore: {e}")
        print()
    
    # Test 5: Statistiche memoria
    print("📊 Test 5: Statistiche memoria")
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
    print("📁 Controlla il file di log unificato per tutti i dettagli:")
    print("   - logs/mcp_unified.log (Tutti i log con ID richiesta univoco)")
    print("🔍 Comandi utili per analizzare i log:")
    print("   - tail -f logs/mcp_unified.log (Monitor in tempo reale)")
    print("   - grep 'ERROR' logs/mcp_unified.log (Solo errori)")
    print("   - grep 'MCP_QUERY' logs/mcp_unified.log (Solo query MCP)")


if __name__ == "__main__":
    test_logging_system()
