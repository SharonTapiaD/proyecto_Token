#!/usr/bin/env python3
"""
Script para diagnosticar problemas de transferencia y replicación
"""

import pymongo
from datetime import datetime
from config import MONGO_HOST, MONGO_PORT, get_servers

def check_all_servers_sync():
    """Verificar sincronización entre todos los servidores"""
    print("\n" + "="*80)
    print("🔍 DIAGNÓSTICO DE SINCRONIZACIÓN ENTRE SERVIDORES")
    print("="*80)
    
    client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
    
    # Obtener todas las cuentas únicas del sistema
    all_accounts = {}
    
    for server_config in get_servers():
        db_name = server_config['db_name']
        server_name = server_config['name']
        
        print(f"\n📊 {server_name} ({db_name}):")
        print("-"*60)
        
        db = client[db_name]
        accounts = list(db.accounts.find({}, {"_id": 0, "password": 0}))
        
        for acc in accounts:
            account_id = acc['account_id']
            
            if account_id not in all_accounts:
                all_accounts[account_id] = {}
            
            all_accounts[account_id][server_name] = {
                'balance': acc['balance'],
                'version': acc.get('version', 0),
                'last_modified': acc.get('last_modified', 'N/A')
            }
            
            print(f"  • {account_id}: ${acc['balance']:,.2f} (v{acc.get('version', 0)})")
    
    # Verificar inconsistencias
    print("\n" + "="*80)
    print("⚖️ VERIFICANDO CONSISTENCIA")
    print("="*80)
    
    inconsistencies = 0
    for account_id, servers_data in all_accounts.items():
        balances = [data['balance'] for data in servers_data.values()]
        versions = [data['version'] for data in servers_data.values()]
        
        if len(set(balances)) > 1:
            inconsistencies += 1
            print(f"\n❌ INCONSISTENCIA EN CUENTA: {account_id}")
            
            for server_name, data in servers_data.items():
                print(f"   📍 {server_name}: ${data['balance']:,.2f} (v{data['version']})")
        
        elif len(set(versions)) > 1:
            print(f"\n⚠️  VERSIONES DIFERENTES EN CUENTA: {account_id}")
            
            for server_name, data in servers_data.items():
                print(f"   📍 {server_name}: v{data['version']} (${data['balance']:,.2f})")
    
    print(f"\n📈 RESUMEN: {len(all_accounts)} cuentas, {inconsistencies} inconsistentes")
    
    if inconsistencies == 0:
        print("✅ ¡TODOS LOS SERVIDORES ESTÁN SINCRONIZADOS!")
    else:
        print(f"❌ Hay {inconsistencies} cuentas con datos inconsistentes")
    
    client.close()
    return inconsistencies

def force_sync_all_accounts():
    """Forzar sincronización de todas las cuentas"""
    print("\n" + "="*80)
    print("🔄 FORZANDO SINCRONIZACIÓN COMPLETA")
    print("="*80)
    
    client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
    
    # Encontrar la fuente de verdad (servidor con versión más alta)
    source_server = None
    max_accounts = 0
    
    for server_config in get_servers():
        db = client[server_config['db_name']]
        accounts_count = db.accounts.count_documents({})
        
        if accounts_count > max_accounts:
            max_accounts = accounts_count
            source_server = server_config
    
    if not source_server:
        print("❌ No se encontró servidor fuente")
        return
    
    print(f"📡 Usando {source_server['name']} como fuente de verdad")
    
    # Obtener todas las cuentas del servidor fuente
    source_db = client[source_server['db_name']]
    source_accounts = list(source_db.accounts.find({}, {"_id": 0}))
    
    # Sincronizar con todos los servidores
    synced_total = 0
    
    for server_config in get_servers():
        if server_config['name'] == source_server['name']:
            continue
        
        print(f"\n🔧 Sincronizando {server_config['name']}...")
        db = client[server_config['db_name']]
        
        synced_count = 0
        for account in source_accounts:
            try:
                # Buscar cuenta existente
                existing = db.accounts.find_one({"account_id": account['account_id']})
                
                if existing:
                    # Actualizar si es necesario
                    existing_version = existing.get('version', 0)
                    new_version = account.get('version', 0)
                    existing_balance = existing.get('balance', 0)
                    new_balance = account.get('balance', 0)
                    
                    if new_version > existing_version or abs(new_balance - existing_balance) > 0.01:
                        result = db.accounts.replace_one(
                            {"account_id": account['account_id']},
                            account
                        )
                        if result.modified_count > 0:
                            synced_count += 1
                            print(f"   ✅ {account['account_id']}: Actualizado v{existing_version}→v{new_version}")
                else:
                    # Insertar nueva cuenta
                    db.accounts.insert_one(account)
                    synced_count += 1
                    print(f"   🆕 {account['account_id']}: Creada")
                    
            except Exception as e:
                print(f"   ❌ Error con {account['account_id']}: {e}")
        
        synced_total += synced_count
        print(f"   📊 {synced_count} cuentas sincronizadas")
    
    client.close()
    
    print(f"\n✅ Sincronización completada: {synced_total} actualizaciones")
    return synced_total

def test_transfer_manually():
    """Probar transferencia manualmente"""
    print("\n" + "="*80)
    print("🧪 PRUEBA DE TRANSFERENCIA MANUAL")
    print("="*80)
    
    # Verificar cuentas DEMO
    client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
    
    print("\n📋 CUENTAS DEMO ACTUALES:")
    print("-"*60)
    
    for server_config in get_servers():
        db = client[server_config['db_name']]
        
        demo001 = db.accounts.find_one({"account_id": "DEMO001"})
        demo002 = db.accounts.find_one({"account_id": "DEMO002"})
        
        if demo001 and demo002:
            print(f"\n📍 {server_config['name']}:")
            print(f"   DEMO001 (Diego): ${demo001.get('balance', 0):,.2f}")
            print(f"   DEMO002 (Jorge): ${demo002.get('balance', 0):,.2f}")
    
    client.close()
    
    print("\n💡 Recomendaciones:")
    print("   1. Si los saldos son inconsistentes, ejecuta la sincronización")
    print("   2. Asegúrate de que MongoDB esté ejecutándose")
    print("   3. Inicia los servidores en orden: 1, 2, 3, luego middleware")

if __name__ == "__main__":
    from utils import print_banner
    print_banner()
    
    print("\n🔧 HERRAMIENTA DE DIAGNÓSTICO Y REPARACIÓN")
    print("="*80)
    
    while True:
        print("\n📋 OPCIONES:")
        print("   1. Verificar sincronización entre servidores")
        print("   2. Forzar sincronización completa")
        print("   3. Probar transferencia manualmente")
        print("   4. Salir")
        
        choice = input("\nSelecciona una opción (1-4): ").strip()
        
        if choice == "1":
            check_all_servers_sync()
        elif choice == "2":
            force_sync_all_accounts()
            print("\n⚠️  IMPORTANTE: Debes reiniciar todos los servidores después de sincronizar")
            print("   Ejecuta en orden: python server.py 1, 2, 3, luego python middleware.py")
        elif choice == "3":
            test_transfer_manually()
        elif choice == "4":
            print("👋 Saliendo...")
            break
        else:
            print("❌ Opción no válida")
        
        input("\nPresiona Enter para continuar...")