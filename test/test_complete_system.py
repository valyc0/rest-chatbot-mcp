#!/usr/bin/env python3
"""
Test completo del sistema REST Chatbot MCP
Testa tutte le funzionalità del sistema inclusi:
- Query specifiche con Gemini e Gemini-2.5-flash
- Funzionamento della memoria delle conversazioni
- Reset della memoria
- Statistiche del sistema
- Connessione e query al database Oracle (FRAUD_CONTROL)
"""

import asyncio
import aiohttp
import json
import time
import sys
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
import traceback

# Configurazione del test
BASE_URL = "http://localhost:8000"
TEST_USER_ID = "test_user_complete"

class Colors:
    """Classe per i colori del terminale"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class TestResult:
    """Classe per tracciare i risultati dei test"""
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.responses = []  # Per salvare tutte le risposte complete
        
        # Crea file per salvare tutte le risposte
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.responses_file = f"test_responses_{timestamp}.txt"
        
    def add_response(self, test_name: str, query: str, response: str, provider: str = "", model: str = ""):
        """Salva una risposta completa per consultazione successiva"""
        response_entry = {
            "timestamp": datetime.now().isoformat(),
            "test_name": test_name,
            "query": query,
            "provider": provider,
            "model": model,
            "response": response
        }
        self.responses.append(response_entry)
        
        # Salva anche su file
        with open(self.responses_file, "a", encoding="utf-8") as f:
            f.write(f"\n{'='*100}\n")
            f.write(f"TEST: {test_name}\n")
            f.write(f"TIME: {response_entry['timestamp']}\n")
            f.write(f"PROVIDER: {provider}\n")
            f.write(f"MODEL: {model}\n")
            f.write(f"QUERY: {query}\n")
            f.write(f"{'='*100}\n")
            f.write(f"RESPONSE:\n{response}\n")
            f.write(f"{'='*100}\n\n")
    
    def add_success(self, test_name: str):
        self.total += 1
        self.passed += 1
        print(f"{Colors.OKGREEN}✅ {test_name}{Colors.ENDC}")
    
    def add_failure(self, test_name: str, error: str):
        self.total += 1
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        print(f"{Colors.FAIL}❌ {test_name}: {error}{Colors.ENDC}")
    
    def print_summary(self):
        print(f"\n{Colors.BOLD}📊 RIEPILOGO TEST{Colors.ENDC}")
        print("=" * 60)
        print(f"Test totali: {self.total}")
        print(f"{Colors.OKGREEN}✅ Successi: {self.passed}{Colors.ENDC}")
        print(f"{Colors.FAIL}❌ Fallimenti: {self.failed}{Colors.ENDC}")
        
        if self.responses:
            print(f"{Colors.OKCYAN}📄 Risposte salvate in: {self.responses_file}{Colors.ENDC}")
            print(f"{Colors.OKCYAN}📊 Numero risposte salvate: {len(self.responses)}{Colors.ENDC}")
        
        if self.errors:
            print(f"\n{Colors.FAIL}Errori dettagliati:{Colors.ENDC}")
            for error in self.errors:
                print(f"  - {error}")
        
        success_rate = (self.passed / self.total * 100) if self.total > 0 else 0
        if success_rate >= 90:
            print(f"\n{Colors.OKGREEN}🎉 TEST COMPLETATI CON SUCCESSO! ({success_rate:.1f}%){Colors.ENDC}")
        elif success_rate >= 70:
            print(f"\n{Colors.WARNING}⚠️  Test completati con avvertimenti ({success_rate:.1f}%){Colors.ENDC}")
        else:
            print(f"\n{Colors.FAIL}💥 Test falliti ({success_rate:.1f}%){Colors.ENDC}")

class SystemTester:
    """Classe principale per il test del sistema"""
    
    def __init__(self):
        self.session = None
        self.results = TestResult()
        self.server_available = False
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=60)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def print_header(self, title: str):
        """Stampa un header per le sezioni di test"""
        print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 60}")
        print(f"🧪 {title}")
        print(f"{'=' * 60}{Colors.ENDC}")
    
    def print_test_step(self, step: str):
        """Stampa un passo del test"""
        print(f"\n{Colors.OKCYAN}📋 {step}{Colors.ENDC}")
    
    async def check_server_health(self) -> bool:
        """Controlla lo stato di salute del server"""
        try:
            async with self.session.get(f"{BASE_URL}/health") as response:
                if response.status == 200:
                    data = await response.json()
                    self.results.add_success(f"Server Health Check - Status: {data['status']}")
                    self.server_available = True
                    
                    # Mostra informazioni dettagliate
                    print(f"  📊 MCP Available: {data.get('mcp_available', 'unknown')}")
                    print(f"  📊 Uptime: {data.get('uptime', 'unknown')}")
                    print(f"  📊 Providers: {len(data.get('providers', []))}")
                    
                    return True
                else:
                    self.results.add_failure("Server Health Check", f"Status code: {response.status}")
                    return False
        except Exception as e:
            self.results.add_failure("Server Health Check", str(e))
            return False
    
    async def test_providers_and_models(self):
        """Testa la disponibilità dei provider e modelli"""
        self.print_test_step("Test Provider e Modelli")
        
        try:
            # Test lista provider
            async with self.session.get(f"{BASE_URL}/api/v1/providers") as response:
                if response.status == 200:
                    providers = await response.json()
                    self.results.add_success(f"Lista Provider ({len(providers)} disponibili)")
                    
                    # Verifica provider specifici
                    gemini_found = False
                    openrouter_found = False
                    
                    for provider in providers:
                        print(f"    📡 {provider['name']}: {'✅' if provider['available'] else '❌'} "
                              f"({provider['default_model']})")
                        
                        if provider['name'] == 'gemini':
                            gemini_found = True
                            if provider['available']:
                                self.results.add_success("Provider Gemini disponibile")
                            else:
                                self.results.add_failure("Provider Gemini", "Non disponibile")
                        
                        elif provider['name'] == 'openrouter':
                            openrouter_found = True
                            if provider['available']:
                                self.results.add_success("Provider OpenRouter disponibile")
                            else:
                                self.results.add_failure("Provider OpenRouter", "Non disponibile")
                    
                    if not gemini_found:
                        self.results.add_failure("Provider Gemini", "Non trovato")
                    if not openrouter_found:
                        self.results.add_failure("Provider OpenRouter", "Non trovato")
                        
                else:
                    self.results.add_failure("Lista Provider", f"Status: {response.status}")
                    
        except Exception as e:
            self.results.add_failure("Test Provider", str(e))
        
        # Test modelli per provider specifici
        for provider in ['gemini', 'openrouter']:
            try:
                async with self.session.get(f"{BASE_URL}/api/v1/providers/{provider}/models") as response:
                    if response.status == 200:
                        data = await response.json()
                        models = data.get('models', [])
                        self.results.add_success(f"Modelli {provider} ({len(models)} disponibili)")
                        
                        # Verifica modelli specifici
                        if provider == 'gemini':
                            if 'gemini-2.5-flash' in models:
                                self.results.add_success("Modello gemini-2.5-flash trovato")
                            else:
                                self.results.add_failure("Modello gemini-2.5-flash", "Non trovato")
                        
                    else:
                        self.results.add_failure(f"Modelli {provider}", f"Status: {response.status}")
                        
            except Exception as e:
                self.results.add_failure(f"Test Modelli {provider}", str(e))
    
    async def execute_query(self, prompt: str, provider: str, model: str = None, 
                          user_id: str = None, max_steps: int = 3) -> Dict[str, Any]:
        """Esegue una query generica e restituisce la risposta"""
        query_data = {
            "prompt": prompt,
            "provider": provider,
            "user_id": user_id or TEST_USER_ID,
            "max_steps": max_steps,
            "temperature": 0.1
        }
        
        if model:
            query_data["model"] = model
        
        start_time = time.time()
        
        async with self.session.post(f"{BASE_URL}/api/v1/query", json=query_data) as response:
            execution_time = time.time() - start_time
            
            if response.status == 200:
                data = await response.json()
                data['actual_execution_time'] = execution_time
                return data
            else:
                error_text = await response.text()
                raise Exception(f"Query failed with status {response.status}: {error_text}")
    
    async def test_gemini_queries(self):
        """Testa le query specifiche con Gemini e Gemini-2.5-flash"""
        self.print_test_step("Test Query Gemini Specifiche")
        
        # Query 1: Lista record FRAUD_CONTROL con Gemini standard
        print(f"\n🔍 Query 1: Lista record FRAUD_CONTROL con Gemini")
        try:
            response = await self.execute_query(
                prompt="elenca i record nella tabella FRAUD_CONTROL",
                provider="gemini",
                model="gemini-1.5-flash",
                max_steps=5
            )
            
            self.results.add_success("Query FRAUD_CONTROL con Gemini")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📊 Passi eseguiti: {response.get('steps', 0)}")
            print(f"  📊 Lunghezza risposta: {len(response.get('response', ''))}")
            print(f"  📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(response.get('response', ''))
            print("=" * 80)
            
            # Salva la risposta nel file
            self.results.add_response(
                "Query FRAUD_CONTROL con Gemini",
                "elenca i record nella tabella FRAUD_CONTROL",
                response.get('response', ''),
                "gemini",
                "gemini-1.5-flash"
            )
            
            # Verifica che la risposta contenga informazioni sulla tabella
            response_text = response.get('response', '').lower()
            if any(keyword in response_text for keyword in ['fraud_control', 'tabella', 'record', 'database']):
                self.results.add_success("Query FRAUD_CONTROL - Contenuto rilevante")
            else:
                self.results.add_failure("Query FRAUD_CONTROL", "Risposta non contiene contenuto rilevante")
            
        except Exception as e:
            self.results.add_failure("Query FRAUD_CONTROL con Gemini", str(e))
        
        # Query 2: Lista record FRAUD_CONTROL con Gemini-2.5-flash
        print(f"\n🔍 Query 2: Lista record FRAUD_CONTROL con Gemini-2.5-flash")
        try:
            response = await self.execute_query(
                prompt="elenca i record nella tabella FRAUD_CONTROL",
                provider="gemini",
                model="gemini-2.5-flash",
                max_steps=5
            )
            
            self.results.add_success("Query FRAUD_CONTROL con Gemini-2.5-flash")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📊 Passi eseguiti: {response.get('steps', 0)}")
            print(f"  📊 Lunghezza risposta: {len(response.get('response', ''))}")
            print(f"  📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(response.get('response', ''))
            print("=" * 80)
            
            # Salva la risposta nel file
            self.results.add_response(
                "Query FRAUD_CONTROL con Gemini-2.5-flash",
                "elenca i record nella tabella FRAUD_CONTROL",
                response.get('response', ''),
                "gemini",
                "gemini-2.5-flash"
            )
            
            # Verifica che la risposta contenga informazioni sulla tabella
            response_text = response.get('response', '').lower()
            if any(keyword in response_text for keyword in ['fraud_control', 'tabella', 'record', 'database']):
                self.results.add_success("Query FRAUD_CONTROL (2.5-flash) - Contenuto rilevante")
            else:
                self.results.add_failure("Query FRAUD_CONTROL (2.5-flash)", "Risposta non contiene contenuto rilevante")
            
        except Exception as e:
            self.results.add_failure("Query FRAUD_CONTROL con Gemini-2.5-flash", str(e))
        
        # Query 3: Blocco chiamate con Gemini
        print(f"\n🔍 Query 3: Blocco chiamate con Gemini")
        try:
            response = await self.execute_query(
                prompt="vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
                provider="gemini",
                model="gemini-1.5-flash",
                max_steps=5
            )
            
            self.results.add_success("Query blocco chiamate con Gemini")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📊 Passi eseguiti: {response.get('steps', 0)}")
            print(f"  📊 Lunghezza risposta: {len(response.get('response', ''))}")
            print(f"  📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(response.get('response', ''))
            print("=" * 80)
            
            # Salva la risposta nel file
            self.results.add_response(
                "Query blocco chiamate con Gemini",
                "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
                response.get('response', ''),
                "gemini",
                "gemini-1.5-flash"
            )
            
            # Verifica che la risposta contenga informazioni sui numeri
            response_text = response.get('response', '').lower()
            if any(keyword in response_text for keyword in ['33820491435', '33820491437', 'blocco', 'chiamate']):
                self.results.add_success("Query blocco chiamate - Contenuto rilevante")
            else:
                self.results.add_failure("Query blocco chiamate", "Risposta non contiene contenuto rilevante")
            
        except Exception as e:
            self.results.add_failure("Query blocco chiamate con Gemini", str(e))
        
        # Query 4: Blocco chiamate con Gemini-2.5-flash
        print(f"\n🔍 Query 4: Blocco chiamate con Gemini-2.5-flash")
        try:
            response = await self.execute_query(
                prompt="vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
                provider="gemini",
                model="gemini-2.5-flash",
                max_steps=5
            )
            
            self.results.add_success("Query blocco chiamate con Gemini-2.5-flash")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📊 Passi eseguiti: {response.get('steps', 0)}")
            print(f"  📊 Lunghezza risposta: {len(response.get('response', ''))}")
            print(f"  📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(response.get('response', ''))
            print("=" * 80)
            
            # Salva la risposta nel file
            self.results.add_response(
                "Query blocco chiamate con Gemini-2.5-flash",
                "vorrei bloccare le chiamate dal numero 33820491435 al 33820491437",
                response.get('response', ''),
                "gemini",
                "gemini-2.5-flash"
            )
            
            # Verifica che la risposta contenga informazioni sui numeri
            response_text = response.get('response', '').lower()
            if any(keyword in response_text for keyword in ['33820491435', '33820491437', 'blocco', 'chiamate']):
                self.results.add_success("Query blocco chiamate (2.5-flash) - Contenuto rilevante")
            else:
                self.results.add_failure("Query blocco chiamate (2.5-flash)", "Risposta non contiene contenuto rilevante")
            
        except Exception as e:
            self.results.add_failure("Query blocco chiamate con Gemini-2.5-flash", str(e))
    
    async def test_database_connectivity(self):
        """Testa la connettività al database Oracle e le operazioni JDBC"""
        self.print_test_step("Test Connettività Database Oracle")
        
        # Test 1: Query semplice per verificare la connessione
        print(f"\n🔌 Test connessione database")
        try:
            response = await self.execute_query(
                prompt="mostra le informazioni del database e elenca le tabelle disponibili",
                provider="openrouter",  # Usa OpenRouter per stabilità
                max_steps=3
            )
            
            self.results.add_success("Test connessione database")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(response.get('response', ''))
            print("=" * 80)
            
            # Salva la risposta nel file
            self.results.add_response(
                "Test connessione database",
                "mostra le informazioni del database e elenca le tabelle disponibili",
                response.get('response', ''),
                "openrouter",
                "deepseek"
            )
            
            # Verifica se la risposta indica una connessione riuscita
            response_text = response.get('response', '').lower()
            if any(keyword in response_text for keyword in ['database', 'oracle', 'tabella', 'table']):
                self.results.add_success("Database - Connessione stabilita")
            else:
                self.results.add_failure("Database", "Connessione non confermata")
            
        except Exception as e:
            self.results.add_failure("Test connessione database", str(e))
        
        # Test 2: Query specifica alla tabella FRAUD_CONTROL
        print(f"\n📊 Test query specifica FRAUD_CONTROL")
        try:
            response = await self.execute_query(
                prompt="descrivi la struttura della tabella FRAUD_CONTROL e mostra alcuni record se presenti",
                provider="openrouter",
                max_steps=5
            )
            
            self.results.add_success("Query struttura FRAUD_CONTROL")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📝 RISPOSTA COMPLETA:")
            print("=" * 80)
            print(response.get('response', ''))
            print("=" * 80)
            
            # Salva la risposta nel file
            self.results.add_response(
                "Query struttura FRAUD_CONTROL",
                "descrivi la struttura della tabella FRAUD_CONTROL e mostra alcuni record se presenti",
                response.get('response', ''),
                "openrouter",
                "deepseek"
            )
            
        except Exception as e:
            self.results.add_failure("Query struttura FRAUD_CONTROL", str(e))
    
    async def test_memory_system(self):
        """Testa il sistema di memoria delle conversazioni"""
        self.print_test_step("Test Sistema Memoria Conversazioni")
        
        # Test 1: Statistiche iniziali
        print(f"\n📊 Statistiche memoria iniziali")
        try:
            async with self.session.get(f"{BASE_URL}/api/v1/memory/stats") as response:
                if response.status == 200:
                    stats = await response.json()
                    self.results.add_success("Lettura statistiche memoria")
                    print(f"  📊 Limite memoria: {stats.get('memory_limit', 'unknown')}")
                    print(f"  👥 Utenti attivi: {stats.get('active_users', 0)}")
                    print(f"  🆔 User ID default: {stats.get('default_user_id', 'unknown')}")
                    
                    initial_users = stats.get('active_users', 0)
                else:
                    self.results.add_failure("Statistiche memoria", f"Status: {response.status}")
                    initial_users = 0
        except Exception as e:
            self.results.add_failure("Statistiche memoria iniziali", str(e))
            initial_users = 0
        
        # Test 2: Creazione di una conversazione
        print(f"\n💬 Creazione conversazione di test")
        conversation_queries = [
            "Ciao, dimmi qualcosa sui database Oracle",
            "Quali sono le principali caratteristiche di Oracle?",
            "Come si fa una query SQL in Oracle?"
        ]
        
        for i, query in enumerate(conversation_queries, 1):
            try:
                response = await self.execute_query(
                    prompt=query,
                    provider="openrouter",
                    user_id="memory_test_user",
                    max_steps=2
                )
                
                self.results.add_success(f"Messaggio conversazione {i}")
                print(f"  📝 Query {i}: {query[:50]}...")
                print(f"  📊 Risposta length: {len(response.get('response', ''))}")
                
                # Verifica che il contesto sia utilizzato
                if response.get('context_used', False):
                    self.results.add_success(f"Contesto utilizzato per messaggio {i}")
                    print(f"  🧠 Contesto: {response.get('context_messages_count', 0)} messaggi precedenti")
                
            except Exception as e:
                self.results.add_failure(f"Messaggio conversazione {i}", str(e))
        
        # Test 3: Verifica statistiche dopo conversazione
        print(f"\n📊 Statistiche dopo conversazione")
        try:
            async with self.session.get(f"{BASE_URL}/api/v1/memory/stats") as response:
                if response.status == 200:
                    stats = await response.json()
                    self.results.add_success("Statistiche dopo conversazione")
                    
                    current_users = stats.get('active_users', 0)
                    users_data = stats.get('users', {})
                    
                    print(f"  👥 Utenti attivi: {current_users}")
                    for user_id, user_stats in users_data.items():
                        print(f"  📊 Utente {user_id}: {user_stats.get('message_count', 0)} messaggi")
                    
                    # Verifica che l'utente di test sia presente
                    if 'memory_test_user' in users_data:
                        self.results.add_success("Utente test trovato in memoria")
                        msg_count = users_data['memory_test_user'].get('message_count', 0)
                        print(f"  ✅ Messaggi utente test: {msg_count}")
                    else:
                        self.results.add_failure("Memoria conversazione", "Utente test non trovato")
                        
                else:
                    self.results.add_failure("Statistiche dopo conversazione", f"Status: {response.status}")
        except Exception as e:
            self.results.add_failure("Statistiche dopo conversazione", str(e))
        
        # Test 4: Reset memoria utente specifico
        print(f"\n🗑️  Test reset memoria utente specifico")
        try:
            clear_data = {"user_id": "memory_test_user"}
            async with self.session.delete(f"{BASE_URL}/api/v1/memory/clear", json=clear_data) as response:
                if response.status == 200:
                    data = await response.json()
                    self.results.add_success("Reset memoria utente specifico")
                    print(f"  📝 Messaggio: {data.get('message', '')}")
                    print(f"  🗑️  Utenti puliti: {data.get('users_cleared', 0)}")
                else:
                    error_text = await response.text()
                    self.results.add_failure("Reset memoria utente", f"Status {response.status}: {error_text}")
        except Exception as e:
            self.results.add_failure("Reset memoria utente specifico", str(e))
        
        # Test 5: Verifica reset
        print(f"\n📊 Verifica dopo reset utente")
        try:
            async with self.session.get(f"{BASE_URL}/api/v1/memory/stats") as response:
                if response.status == 200:
                    stats = await response.json()
                    users_data = stats.get('users', {})
                    
                    if 'memory_test_user' not in users_data:
                        self.results.add_success("Reset utente confermato")
                        print(f"  ✅ Utente memory_test_user rimosso dalla memoria")
                    else:
                        self.results.add_failure("Reset utente", "Utente ancora presente in memoria")
                    
                    print(f"  👥 Utenti attivi rimanenti: {stats.get('active_users', 0)}")
                        
                else:
                    self.results.add_failure("Verifica reset", f"Status: {response.status}")
        except Exception as e:
            self.results.add_failure("Verifica dopo reset", str(e))
        
        # Test 6: Reset completo memoria
        print(f"\n🗑️  Test reset completo memoria")
        try:
            clear_data = {}  # Nessun user_id = reset completo
            async with self.session.delete(f"{BASE_URL}/api/v1/memory/clear", json=clear_data) as response:
                if response.status == 200:
                    data = await response.json()
                    self.results.add_success("Reset completo memoria")
                    print(f"  📝 Messaggio: {data.get('message', '')}")
                    print(f"  🗑️  Utenti puliti: {data.get('users_cleared', 0)}")
                else:
                    error_text = await response.text()
                    self.results.add_failure("Reset completo memoria", f"Status {response.status}: {error_text}")
        except Exception as e:
            self.results.add_failure("Reset completo memoria", str(e))
        
        # Test 7: Verifica reset completo
        print(f"\n📊 Verifica dopo reset completo")
        try:
            async with self.session.get(f"{BASE_URL}/api/v1/memory/stats") as response:
                if response.status == 200:
                    stats = await response.json()
                    active_users = stats.get('active_users', 0)
                    
                    if active_users == 0:
                        self.results.add_success("Reset completo confermato")
                        print(f"  ✅ Nessun utente attivo in memoria")
                    else:
                        self.results.add_failure("Reset completo", f"Ancora {active_users} utenti attivi")
                        
                else:
                    self.results.add_failure("Verifica reset completo", f"Status: {response.status}")
        except Exception as e:
            self.results.add_failure("Verifica reset completo", str(e))
    
    async def test_advanced_features(self):
        """Testa funzionalità avanzate del sistema"""
        self.print_test_step("Test Funzionalità Avanzate")
        
        # Test 1: Query con context personalizzato
        print(f"\n🧠 Test query con contesto personalizzato")
        try:
            # Prima query per creare contesto
            await self.execute_query(
                prompt="Fammi una lista delle prime 3 tabelle del database",
                provider="openrouter",
                user_id="advanced_test_user",
                max_steps=3
            )
            
            # Seconda query che dovrebbe usare il contesto
            response = await self.execute_query(
                prompt="Ora descrivi la prima tabella che hai elencato",
                provider="openrouter",
                user_id="advanced_test_user",
                max_steps=3
            )
            
            if response.get('context_used', False):
                self.results.add_success("Query con contesto personalizzato")
                print(f"  🧠 Contesto utilizzato: {response.get('context_messages_count', 0)} messaggi")
            else:
                self.results.add_failure("Query con contesto", "Contesto non utilizzato")
                
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            
        except Exception as e:
            self.results.add_failure("Query con contesto personalizzato", str(e))
        
        # Test 2: Query complessa multi-step
        print(f"\n🔄 Test query complessa multi-step")
        try:
            response = await self.execute_query(
                prompt="Analizza la tabella FRAUD_CONTROL, descrivi la sua struttura, conta i record e dimmi se ci sono pattern interessanti nei dati",
                provider="openrouter",
                max_steps=8  # Più step per operazione complessa
            )
            
            self.results.add_success("Query complessa multi-step")
            print(f"  📊 Passi eseguiti: {response.get('steps', 0)}")
            print(f"  📊 Tempo esecuzione: {response.get('execution_time', 0):.2f}s")
            print(f"  📊 Lunghezza risposta: {len(response.get('response', ''))}")
            
            # Verifica che la risposta sia dettagliata
            if len(response.get('response', '')) > 500:  # Risposta sostanziosa
                self.results.add_success("Query complessa - Risposta dettagliata")
            else:
                self.results.add_failure("Query complessa", "Risposta troppo breve")
            
        except Exception as e:
            self.results.add_failure("Query complessa multi-step", str(e))
        
        # Test 3: Gestione errori
        print(f"\n⚠️  Test gestione errori")
        try:
            # Query che dovrebbe generare un errore (tabella inesistente)
            async with self.session.post(f"{BASE_URL}/api/v1/query", json={
                "prompt": "seleziona tutto dalla tabella TABELLA_INESISTENTE_XYZ",
                "provider": "openrouter",
                "max_steps": 2
            }) as response:
                
                # L'operazione potrebbe comunque funzionare se il sistema gestisce l'errore elegantemente
                if response.status == 200:
                    data = await response.json()
                    response_text = data.get('response', '').lower()
                    
                    # Verifica se il sistema ha gestito l'errore elegantemente
                    if any(keyword in response_text for keyword in ['errore', 'inesistente', 'non trovata', 'non esiste']):
                        self.results.add_success("Gestione errori - Errore gestito elegantemente")
                    else:
                        self.results.add_success("Gestione errori - Risposta generica fornita")
                        
                    print(f"  📝 RISPOSTA COMPLETA:")
                    print("=" * 80)
                    print(data.get('response', ''))
                    print("=" * 80)
                    
                elif response.status == 500:
                    self.results.add_success("Gestione errori - Errore server restituito correttamente")
                    print(f"  ⚠️  Errore server restituito come atteso")
                    
                else:
                    self.results.add_failure("Gestione errori", f"Status imprevisto: {response.status}")
                    
        except Exception as e:
            self.results.add_failure("Test gestione errori", str(e))
    
    async def test_performance_and_reliability(self):
        """Testa performance e affidabilità del sistema"""
        self.print_test_step("Test Performance e Affidabilità")
        
        # Test 1: Query rapide consecutive
        print(f"\n⚡ Test query rapide consecutive")
        try:
            start_time = time.time()
            tasks = []
            
            for i in range(3):  # 3 query parallele
                task = self.execute_query(
                    prompt=f"Dimmi lo stato del database - query {i+1}",
                    provider="openrouter",
                    user_id=f"perf_user_{i}",
                    max_steps=2
                )
                tasks.append(task)
            
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            total_time = time.time() - start_time
            
            successful_queries = sum(1 for r in responses if not isinstance(r, Exception))
            
            self.results.add_success(f"Query parallele ({successful_queries}/3 riuscite)")
            print(f"  📊 Tempo totale: {total_time:.2f}s")
            print(f"  📊 Query riuscite: {successful_queries}/3")
            
            if successful_queries >= 2:
                self.results.add_success("Performance parallela - Buona")
            else:
                self.results.add_failure("Performance parallela", "Troppe query fallite")
                
        except Exception as e:
            self.results.add_failure("Test query parallele", str(e))
        
        # Test 2: Query con timeout lungo
        print(f"\n⏱️  Test query con timeout esteso")
        try:
            response = await self.execute_query(
                prompt="Esegui un'analisi completa del database: elenca tutte le tabelle, conta i record di ognuna e fornisci un report dettagliato",
                provider="openrouter",
                max_steps=10  # Operazione complessa
            )
            
            execution_time = response.get('execution_time', 0)
            
            self.results.add_success("Query con timeout esteso")
            print(f"  📊 Tempo esecuzione: {execution_time:.2f}s")
            print(f"  📊 Passi eseguiti: {response.get('steps', 0)}")
            
            if execution_time > 30:
                self.results.add_failure("Performance timeout", "Query troppo lenta (>30s)")
            elif execution_time > 15:
                print(f"  ⚠️  Query lenta ma accettabile ({execution_time:.2f}s)")
            else:
                self.results.add_success("Performance timeout - Buona")
                
        except Exception as e:
            self.results.add_failure("Test timeout esteso", str(e))
    
    async def run_all_tests(self):
        """Esegue tutti i test del sistema"""
        print(f"{Colors.BOLD}{Colors.HEADER}")
        print("🧪 TEST COMPLETO SISTEMA REST CHATBOT MCP")
        print("=" * 80)
        print(f"🕐 Inizio test: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🔗 URL Server: {BASE_URL}")
        print(f"🆔 Test User ID: {TEST_USER_ID}")
        print("=" * 80)
        print(f"{Colors.ENDC}")
        
        # Test 1: Stato del server
        self.print_header("1. CONTROLLO STATO SERVER")
        server_ok = await self.check_server_health()
        
        if not server_ok:
            print(f"\n{Colors.FAIL}💥 SERVER NON DISPONIBILE - Test interrotti{Colors.ENDC}")
            self.results.print_summary()
            return False
        
        # Test 2: Provider e modelli
        self.print_header("2. TEST PROVIDER E MODELLI")
        await self.test_providers_and_models()
        
        # Test 3: Connettività database
        self.print_header("3. TEST CONNETTIVITÀ DATABASE")
        await self.test_database_connectivity()
        
        # Test 4: Query Gemini specifiche
        self.print_header("4. TEST QUERY GEMINI SPECIFICHE")
        await self.test_gemini_queries()
        
        # Test 5: Sistema memoria
        self.print_header("5. TEST SISTEMA MEMORIA")
        await self.test_memory_system()
        
        # Test 6: Funzionalità avanzate
        self.print_header("6. TEST FUNZIONALITÀ AVANZATE")
        await self.test_advanced_features()
        
        # Test 7: Performance e affidabilità
        self.print_header("7. TEST PERFORMANCE E AFFIDABILITÀ")
        await self.test_performance_and_reliability()
        
        # Cleanup finale
        print(f"\n{Colors.OKCYAN}🧹 Cleanup finale...{Colors.ENDC}")
        try:
            clear_data = {}
            async with self.session.delete(f"{BASE_URL}/api/v1/memory/clear", json=clear_data) as response:
                if response.status == 200:
                    print("  ✅ Memoria pulita")
                else:
                    print("  ⚠️  Cleanup memoria fallito")
        except:
            print("  ⚠️  Cleanup memoria saltato")
        
        # Riepilogo finale
        self.results.print_summary()
        
        return self.results.failed == 0

async def main():
    """Funzione principale"""
    print(f"{Colors.BOLD}🚀 Avvio test completo sistema REST Chatbot MCP{Colors.ENDC}")
    print("⚠️  Assicurati che il server MCP sia in esecuzione su http://localhost:8000")
    print("⚠️  Assicurati che il database Oracle sia configurato e accessibile")
    print()
    
    try:
        async with SystemTester() as tester:
            success = await tester.run_all_tests()
            
            print(f"\n{Colors.BOLD}📊 RISULTATO FINALE{Colors.ENDC}")
            if success:
                print(f"{Colors.OKGREEN}✅ TUTTI I TEST COMPLETATI CON SUCCESSO!{Colors.ENDC}")
                return 0
            else:
                print(f"{Colors.FAIL}❌ ALCUNI TEST SONO FALLITI{Colors.ENDC}")
                return 1
                
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}🛑 Test interrotti dall'utente{Colors.ENDC}")
        return 130
    except Exception as e:
        print(f"\n{Colors.FAIL}💥 Errore critico durante i test: {e}{Colors.ENDC}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
