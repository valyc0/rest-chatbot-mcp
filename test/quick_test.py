#!/usr/bin/env python3
"""
Test rapido per le funzionalità specifiche richieste:
- Query FRAUD_CONTROL con Gemini e Gemini-2.5-flash
- Query blocco chiamate con Gemini e Gemini-2.5-flash
- Test memoria, reset e statistiche
"""

import asyncio
import aiohttp
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

class QuickTester:
    def __init__(self):
        self.session = None
        # Crea file per salvare le risposte
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.responses_file = f"quick_test_responses_{timestamp}.txt"
        
    def save_response(self, test_name: str, query: str, response_data: dict):
        """Salva una risposta nel file"""
        if response_data.get("success"):
            with open(self.responses_file, "a", encoding="utf-8") as f:
                f.write(f"\n{'='*100}\n")
                f.write(f"TEST: {test_name}\n")
                f.write(f"TIME: {datetime.now().isoformat()}\n")
                f.write(f"QUERY: {query}\n")
                f.write(f"EXECUTION_TIME: {response_data.get('execution_time', 0):.2f}s\n")
                f.write(f"STEPS: {response_data.get('steps', 0)}\n")
                f.write(f"MODEL: {response_data.get('model_used', 'unknown')}\n")
                f.write(f"{'='*100}\n")
                f.write(f"RESPONSE:\n{response_data.get('response', '')}\n")
                f.write(f"{'='*100}\n\n")
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60))
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def execute_query(self, prompt, provider, model=None):
        """Esegue una query e restituisce la risposta"""
        query_data = {
            "prompt": prompt,
            "provider": provider,
            "user_id": "quick_test_user",
            "max_steps": 5,
            "temperature": 0.1
        }
        
        if model:
            query_data["model"] = model
        
        start_time = time.time()
        
        async with self.session.post(f"{BASE_URL}/api/v1/query", json=query_data) as response:
            execution_time = time.time() - start_time
            
            if response.status == 200:
                data = await response.json()
                return {
                    "success": True,
                    "response": data.get("response", ""),
                    "execution_time": execution_time,
                    "steps": data.get("steps", 0),
                    "model_used": data.get("model", "unknown")
                }
            else:
                error_text = await response.text()
                return {
                    "success": False,
                    "error": f"Status {response.status}: {error_text}",
                    "execution_time": execution_time
                }
    
    async def test_memory_stats(self):
        """Testa le statistiche della memoria"""
        async with self.session.get(f"{BASE_URL}/api/v1/memory/stats") as response:
            if response.status == 200:
                return await response.json()
            else:
                return {"error": f"Status {response.status}"}
    
    async def clear_memory(self, user_id=None):
        """Pulisce la memoria"""
        clear_data = {"user_id": user_id} if user_id else {}
        async with self.session.delete(f"{BASE_URL}/api/v1/memory/clear", json=clear_data) as response:
            if response.status == 200:
                return await response.json()
            else:
                return {"error": f"Status {response.status}"}

async def main():
    print("🧪 QUICK TEST - Funzionalità Specifiche")
    print("=" * 50)
    
    async with QuickTester() as tester:
        
        # 1. Test query FRAUD_CONTROL con Gemini
        print("\n🔍 1. Test query FRAUD_CONTROL con Gemini")
        result = await tester.execute_query(
            "elenca i record nella tabella FRAUD_CONTROL",
            "gemini",
            "gemini-1.5-flash"
        )
        
        if result["success"]:
            print(f"✅ Successo! Tempo: {result['execution_time']:.2f}s, Steps: {result['steps']}")
            print(f"📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(result['response'])
            print("=" * 80)
            
            # Salva nel file
            tester.save_response(
                "Query FRAUD_CONTROL con Gemini", 
                "elenca i record nella tabella FRAUD_CONTROL",
                result
            )
        else:
            print(f"❌ Errore: {result['error']}")
        
        # 2. Test query FRAUD_CONTROL con Gemini-2.5-flash
        print("\n🔍 2. Test query FRAUD_CONTROL con Gemini-2.5-flash")
        result = await tester.execute_query(
            "elenca i record nella tabella FRAUD_CONTROL",
            "gemini",
            "gemini-2.5-flash"
        )
        
        if result["success"]:
            print(f"✅ Successo! Tempo: {result['execution_time']:.2f}s, Steps: {result['steps']}")
            print(f"📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(result['response'])
            print("=" * 80)
            
            # Salva nel file
            tester.save_response(
                "Query FRAUD_CONTROL con Gemini-2.5-flash", 
                "elenca i record nella tabella FRAUD_CONTROL",
                result
            )
        else:
            print(f"❌ Errore: {result['error']}")
        
        # 3. Test blocco chiamate con Gemini
        print("\n📞 3. Test blocco chiamate con Gemini")
        result = await tester.execute_query(
            "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
            "gemini",
            "gemini-1.5-flash"
        )
        
        if result["success"]:
            print(f"✅ Successo! Tempo: {result['execution_time']:.2f}s, Steps: {result['steps']}")
            print(f"📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(result['response'])
            print("=" * 80)
            
            # Salva nel file
            tester.save_response(
                "Query blocco chiamate con Gemini", 
                "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
                result
            )
        else:
            print(f"❌ Errore: {result['error']}")
        
        # 4. Test blocco chiamate con Gemini-2.5-flash
        print("\n📞 4. Test blocco chiamate con Gemini-2.5-flash")
        result = await tester.execute_query(
            "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
            "gemini",
            "gemini-2.5-flash"
        )
        
        if result["success"]:
            print(f"✅ Successo! Tempo: {result['execution_time']:.2f}s, Steps: {result['steps']}")
            print(f"📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(result['response'])
            print("=" * 80)
            
            # Salva nel file
            tester.save_response(
                "Query blocco chiamate con Gemini-2.5-flash", 
                "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
                result
            )
        else:
            print(f"❌ Errore: {result['error']}")
        
        # 5. Test statistiche memoria
        print("\n🧠 5. Test statistiche memoria")
        stats = await tester.test_memory_stats()
        
        if "error" not in stats:
            print(f"✅ Successo!")
            print(f"📊 Utenti attivi: {stats.get('active_users', 0)}")
            print(f"📊 Limite memoria: {stats.get('memory_limit', 'unknown')}")
            if stats.get('users'):
                for user_id, user_stats in stats['users'].items():
                    print(f"   - {user_id}: {user_stats.get('message_count', 0)} messaggi")
        else:
            print(f"❌ Errore: {stats['error']}")
        
        # 6. Test reset memoria utente specifico
        print("\n🗑️  6. Test reset memoria utente specifico")
        result = await tester.clear_memory("quick_test_user")
        
        if "error" not in result:
            print(f"✅ Successo!")
            print(f"📝 {result.get('message', '')}")
            print(f"🗑️  Utenti puliti: {result.get('users_cleared', 0)}")
        else:
            print(f"❌ Errore: {result['error']}")
        
        # 7. Test reset memoria completo
        print("\n🗑️  7. Test reset memoria completo")
        result = await tester.clear_memory()
        
        if "error" not in result:
            print(f"✅ Successo!")
            print(f"📝 {result.get('message', '')}")
            print(f"🗑️  Utenti puliti: {result.get('users_cleared', 0)}")
        else:
            print(f"❌ Errore: {result['error']}")
        
        # 8. Verifica statistiche finali
        print("\n📊 8. Verifica statistiche finali")
        stats = await tester.test_memory_stats()
        
        if "error" not in stats:
            print(f"✅ Successo!")
            print(f"📊 Utenti attivi: {stats.get('active_users', 0)}")
            if stats.get('active_users', 0) == 0:
                print("✅ Memoria completamente pulita!")
        else:
            print(f"❌ Errore: {stats['error']}")
    
    print("\n" + "=" * 50)
    print("🎉 Quick test completato!")
    print(f"⏰ Completato: {datetime.now().strftime('%H:%M:%S')}")
    print(f"📄 Risposte complete salvate in: {tester.responses_file}")
    print("📋 Controlla il file per vedere tutte le risposte dettagliate!")

if __name__ == "__main__":
    print("🚀 Avvio quick test funzionalità specifiche...")
    print("⚠️  Server deve essere in esecuzione su http://localhost:8000")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Test interrotto dall'utente")
    except Exception as e:
        print(f"\n❌ Errore: {e}")
