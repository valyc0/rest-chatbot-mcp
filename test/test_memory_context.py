#!/usr/bin/env python3
"""
Test specifico per la memoria delle conversazioni
Testa se il sistema ricorda il contesto delle conversazioni per utente
"""

import asyncio
import aiohttp
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

class Colors:
    HEADER = '\033[95m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    OKCYAN = '\033[96m'

async def execute_query(session, prompt, user_id, provider="openrouter", model=None):
    """Esegue una query e restituisce la risposta"""
    query_data = {
        "prompt": prompt,
        "provider": provider,
        "user_id": user_id,
        "max_steps": 5,
        "temperature": 0.1
    }
    
    if model:
        query_data["model"] = model
    
    print(f"{Colors.OKCYAN}🔄 Invio query per utente {user_id}...{Colors.ENDC}")
    print(f"   📝 Query: {prompt}")
    
    start_time = time.time()
    
    async with session.post(f"{BASE_URL}/api/v1/query", json=query_data) as response:
        execution_time = time.time() - start_time
        
        if response.status == 200:
            data = await response.json()
            
            print(f"   ⏱️  Tempo: {execution_time:.2f}s")
            print(f"   🧠 Contesto usato: {'✅' if data.get('context_used', False) else '❌'}")
            if data.get('context_used', False):
                print(f"   📊 Messaggi precedenti: {data.get('context_messages_count', 0)}")
            
            print(f"   📝 RISPOSTA:")
            print("   " + "="*70)
            response_text = data.get('response', '')
            # Stampa la risposta con indentazione
            for line in response_text.split('\n'):
                print(f"   {line}")
            print("   " + "="*70)
            
            return data
        else:
            error_text = await response.text()
            print(f"   ❌ Errore {response.status}: {error_text}")
            return None

async def check_memory_stats(session, expected_users=None):
    """Controlla le statistiche della memoria"""
    print(f"{Colors.HEADER}📊 Controllo statistiche memoria...{Colors.ENDC}")
    
    async with session.get(f"{BASE_URL}/api/v1/memory/stats") as response:
        if response.status == 200:
            stats = await response.json()
            print(f"   👥 Utenti attivi: {stats.get('active_users', 0)}")
            
            users_data = stats.get('users', {})
            for user_id, user_stats in users_data.items():
                msg_count = user_stats.get('message_count', 0)
                print(f"   📊 {user_id}: {msg_count} messaggi")
            
            if expected_users:
                for user in expected_users:
                    if user in users_data:
                        print(f"   ✅ Utente {user} trovato in memoria")
                    else:
                        print(f"   ❌ Utente {user} NON trovato in memoria")
            
            return stats
        else:
            print(f"   ❌ Errore nel recupero stats: {response.status}")
            return None

async def clear_memory(session):
    """Pulisce completamente la memoria"""
    print(f"{Colors.WARNING}🗑️  Pulisco la memoria...{Colors.ENDC}")
    
    clear_data = {}
    async with session.delete(f"{BASE_URL}/api/v1/memory/clear", json=clear_data) as response:
        if response.status == 200:
            data = await response.json()
            print(f"   ✅ {data.get('message', 'Memoria pulita')}")
            print(f"   🗑️  Utenti rimossi: {data.get('users_cleared', 0)}")
        else:
            error_text = await response.text()
            print(f"   ❌ Errore pulizia: {error_text}")

async def test_memory_context():
    """Test principale della memoria delle conversazioni"""
    print(f"{Colors.BOLD}{Colors.HEADER}")
    print("🧠 TEST MEMORIA DELLE CONVERSAZIONI")
    print("="*80)
    print(f"🕐 Inizio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    print(f"{Colors.ENDC}")
    
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
        
        # Step 0: Pulisci memoria iniziale
        await clear_memory(session)
        print()
        
        # Step 1: UTENTE A - Query sulla tabella FRAUD_CONTROL (crea contesto)
        print(f"{Colors.BOLD}📋 STEP 1: Utente A - Query su FRAUD_CONTROL (creazione contesto){Colors.ENDC}")
        user_a = "utente_context_test"
        
        response_a1 = await execute_query(
            session,
            "Mostra i record della tabella FRAUD_CONTROL",
            user_a,
            "gemini",
            "gemini-2.5-flash"
        )
        
        print()
        await check_memory_stats(session, [user_a])
        print()
        
        # Step 2: UTENTE B - Query generica senza contesto (non dovrebbe capire)
        print(f"{Colors.BOLD}📋 STEP 2: Utente B - Query generica SENZA contesto{Colors.ENDC}")
        user_b = "utente_senza_contesto"
        
        response_b1 = await execute_query(
            session,
            "Mostra l'ultimo record",
            user_b,
            "gemini", 
            "gemini-2.5-flash"
        )
        
        print()
        await check_memory_stats(session, [user_a, user_b])
        print()
        
        # Step 3: UTENTE A - Stessa query generica CON contesto (dovrebbe capire)
        print(f"{Colors.BOLD}📋 STEP 3: Utente A - Query generica CON contesto{Colors.ENDC}")
        
        response_a2 = await execute_query(
            session,
            "Mostra l'ultimo record",
            user_a,
            "gemini",
            "gemini-2.5-flash"
        )
        
        print()
        await check_memory_stats(session, [user_a, user_b])
        print()
        
        # Step 4: Analisi risultati
        print(f"{Colors.BOLD}📊 ANALISI RISULTATI{Colors.ENDC}")
        print("="*80)
        
        # Analizza User A Step 1
        print(f"🔍 UTENTE A - Prima query (FRAUD_CONTROL):")
        if response_a1:
            context_used_a1 = response_a1.get('context_used', False)
            response_text_a1 = response_a1.get('response', '').lower()
            has_fraud_content = any(word in response_text_a1 for word in ['fraud_control', 'tabella', 'record', 'database'])
            
            print(f"   🧠 Contesto usato: {'✅' if context_used_a1 else '❌'} (normale per prima query)")
            print(f"   📊 Contenuto rilevante: {'✅' if has_fraud_content else '❌'}")
        
        # Analizza User B
        print(f"\n🔍 UTENTE B - Query generica (SENZA contesto):")
        if response_b1:
            context_used_b1 = response_b1.get('context_used', False)
            response_text_b1 = response_b1.get('response', '').lower()
            has_confusion = any(word in response_text_b1 for word in ['quale tabella', 'specifica', 'non so', 'chiarire', 'dettagli'])
            has_fraud_reference = 'fraud_control' in response_text_b1
            
            print(f"   🧠 Contesto usato: {'✅' if context_used_b1 else '❌'} (dovrebbe essere ❌)")
            print(f"   ❓ Mostra confusione: {'✅' if has_confusion else '❌'} (dovrebbe essere ✅)")
            print(f"   🚫 Riferimento FRAUD_CONTROL: {'❌' if not has_fraud_reference else '✅'} (dovrebbe essere ❌)")
        
        # Analizza User A Step 3
        print(f"\n🔍 UTENTE A - Query generica (CON contesto):")
        if response_a2:
            context_used_a2 = response_a2.get('context_used', False)
            context_count_a2 = response_a2.get('context_messages_count', 0)
            response_text_a2 = response_a2.get('response', '').lower()
            has_fraud_reference = 'fraud_control' in response_text_a2
            understands_context = any(word in response_text_a2 for word in ['fraud_control', 'precedente', 'tabella'])
            
            print(f"   🧠 Contesto usato: {'✅' if context_used_a2 else '❌'} (dovrebbe essere ✅)")
            print(f"   📊 Messaggi precedenti: {context_count_a2} (dovrebbe essere > 0)")
            print(f"   🎯 Capisce il contesto: {'✅' if understands_context else '❌'} (dovrebbe essere ✅)")
            print(f"   📋 Riferimento FRAUD_CONTROL: {'✅' if has_fraud_reference else '❌'} (dovrebbe essere ✅)")
        
        # Verdetto finale
        print(f"\n{Colors.BOLD}🎯 VERDETTO FINALE:{Colors.ENDC}")
        
        memory_working = False
        if response_b1 and response_a2:
            # User B non dovrebbe avere contesto e dovrebbe essere confuso
            b_no_context = not response_b1.get('context_used', False)
            b_confused = any(word in response_b1.get('response', '').lower() 
                           for word in ['quale tabella', 'specifica', 'non so', 'chiarire', 'dettagli'])
            
            # User A dovrebbe avere contesto e capire
            a_has_context = response_a2.get('context_used', False)
            a_understands = any(word in response_a2.get('response', '').lower() 
                              for word in ['fraud_control', 'precedente', 'tabella'])
            
            memory_working = b_no_context and a_has_context and (b_confused or a_understands)
        
        if memory_working:
            print(f"{Colors.OKGREEN}✅ MEMORIA DELLE CONVERSAZIONI FUNZIONA CORRETTAMENTE!{Colors.ENDC}")
            print("   - Utente B senza contesto: non capisce la query generica")
            print("   - Utente A con contesto: capisce la query generica")
        else:
            print(f"{Colors.FAIL}❌ PROBLEMA CON LA MEMORIA DELLE CONVERSAZIONI{Colors.ENDC}")
            print("   - Il sistema non distingue correttamente tra utenti")
            print("   - O il contesto non viene utilizzato come dovrebbe")
        
        # Cleanup finale
        print(f"\n{Colors.WARNING}🧹 Cleanup finale...{Colors.ENDC}")
        await clear_memory(session)
        
        # Step 5: Verifica che dopo il cleanup l'utente A abbia perso la memoria
        print(f"\n{Colors.BOLD}📋 STEP 4: Verifica perdita memoria - Utente A dopo cleanup{Colors.ENDC}")
        
        response_a3 = await execute_query(
            session,
            "Mostra l'ultimo record",
            user_a,  # Stesso utente di prima
            "gemini",
            "gemini-2.5-flash"
        )
        
        print()
        await check_memory_stats(session, [user_a])
        
        # Analisi finale: l'utente A dovrebbe aver perso il contesto
        print(f"\n🔍 UTENTE A - Query dopo cleanup (dovrebbe aver PERSO il contesto):")
        if response_a3:
            context_used_a3 = response_a3.get('context_used', False)
            context_count_a3 = response_a3.get('context_messages_count', 0)
            response_text_a3 = response_a3.get('response', '').lower()
            has_confusion_after = any(word in response_text_a3 for word in ['quale tabella', 'specifica', 'non so', 'chiarire', 'dettagli'])
            has_fraud_reference_after = 'fraud_control' in response_text_a3
            
            print(f"   🧠 Contesto usato: {'❌' if not context_used_a3 else '✅'} (dovrebbe essere ❌)")
            print(f"   📊 Messaggi precedenti: {context_count_a3} (dovrebbe essere 0)")
            print(f"   ❓ Mostra confusione: {'✅' if has_confusion_after else '❌'} (dovrebbe essere ✅)")
            print(f"   🚫 Riferimento FRAUD_CONTROL: {'❌' if not has_fraud_reference_after else '✅'} (dovrebbe essere ❌)")
            
            # Verifica finale della perdita di memoria
            memory_lost = not context_used_a3 and context_count_a3 == 0
            
            print(f"\n{Colors.BOLD}🎯 VERIFICA FINALE - PERDITA MEMORIA:{Colors.ENDC}")
            if memory_lost:
                print(f"{Colors.OKGREEN}✅ MEMORIA CORRETTAMENTE PULITA!{Colors.ENDC}")
                print("   - L'utente A non ha più accesso al contesto precedente")
                print("   - La query generica ora lo confonde come l'utente B")
            else:
                print(f"{Colors.FAIL}❌ PROBLEMA: LA MEMORIA NON È STATA PULITA CORRETTAMENTE{Colors.ENDC}")
                print("   - L'utente A mantiene ancora il contesto precedente")
                print("   - Il sistema di cleanup potrebbe avere problemi")

if __name__ == "__main__":
    asyncio.run(test_memory_context())
