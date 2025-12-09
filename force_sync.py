#!/usr/bin/env python3
"""
Script para forzar sincronización entre MongoDB y el sistema
"""

import pymongo
from config import MONGO_HOST, MONGO_PORT, get_servers
from utils import log

def force_sync_all_servers():
    """Forzar sincronización de todas las cuentas entre servidores"""
    print("\n" + "="*60)
    print("🔄 FORZANDO SINCRONIZACIÓN ENTRE SERVIDORES")
    print("="*60)
    
    try:
        # Conectar a MongoDB
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
        
        print("\n📊 DATOS ACTUALES EN CADA SERVIDOR:")
        
        # Primero, obtener todos los datos de cada servidor
        all_accounts = {}
        server_data = {}
        
        for server_config in get_servers():
            db_name = server_config['db_name']
            server_name = server_config['name']
            
            try:
                db = client[db_name]
                accounts = list(db.accounts.find({}, {"_id": 0, "password": 0}))
                
                server_data[server_name] = {
                    "db": db,
                    "accounts": accounts,
                    "count": len(accounts)
                }
                
                print(f"\n📋 {server_name} ({db_name}): {len(accounts)} cuentas")
                
                for acc in accounts:
                    account_id = acc.get('account_id')
                    if account_id not in all_accounts:
                        all_accounts[account_id] = acc
                    else:
                        # Mantener la versión más reciente
                        existing_version = all_accounts[account_id].get('version', 0)
                        new_version = acc.get('version', 0)
                        
                        if new_version > existing_version:
                            all_accounts[account_id] = acc
                
            except Exception as e:
                print(f"❌ Error accediendo a {server_name}: {e}")
        
        print(f"\n📈 Total de cuentas únicas encontradas: {len(all_accounts)}")
        
        # Mostrar resumen de cuentas
        print("\n📋 CUENTAS ENCONTRADAS:")
        for account_id, account in all_accounts.items():
            print(f"   • {account_id}: {account.get('owner')} - ${account.get('balance', 0):,.2f} (v{account.get('version', 0)})")
        
        # Sincronizar todos los servidores con los datos más recientes
        print("\n🔄 SINCRONIZANDO SERVIDORES...")
        
        synced_total = 0
        for server_name, data in server_data.items():
            db = data["db"]
            synced_count = 0
            
            print(f"\n🔧 Procesando {server_name}...")
            
            for account_id, account_data in all_accounts.items():
                try:
                    # Buscar cuenta existente
                    existing = db.accounts.find_one({"account_id": account_id})
                    
                    if existing:
                        # Actualizar si la versión es más nueva
                        existing_version = existing.get('version', 0)
                        new_version = account_data.get('version', 0)
                        
                        if new_version > existing_version:
                            result = db.accounts.replace_one(
                                {"account_id": account_id},
                                account_data
                            )
                            if result.modified_count > 0:
                                synced_count += 1
                                print(f"   ✅ {account_id}: Actualizado v{existing_version}→v{new_version}")
                    else:
                        # Insertar nueva cuenta
                        db.accounts.insert_one(account_data)
                        synced_count += 1
                        print(f"   🆕 {account_id}: Creada")
                        
                except Exception as e:
                    print(f"   ❌ Error sincronizando {account_id}: {e}")
            
            print(f"   📊 {synced_count} cuentas sincronizadas")
            synced_total += synced_count
        
        client.close()
        
        print("\n" + "="*60)
        print(f"✅ SINCRONIZACIÓN COMPLETADA")
        print(f"   📈 Total de actualizaciones: {synced_total}")
        print("="*60)
        
        # Verificar resultado final
        print("\n🔍 VERIFICANDO RESULTADO FINAL...")
        verify_sync_result()
        
    except Exception as e:
        print(f"❌ Error en sincronización: {e}")
        import traceback
        traceback.print_exc()

def verify_sync_result():
    """Verificar que todos los servidores tengan los mismos datos"""
    try:
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
        
        print("\n📊 COMPARANDO SALDOS ENTRE SERVIDORES:")
        print("-"*60)
        
        # Obtener todas las cuentas únicas
        all_account_ids = set()
        for server_config in get_servers():
            db = client[server_config['db_name']]
            accounts = db.accounts.find({}, {"account_id": 1})
            for acc in accounts:
                all_account_ids.add(acc['account_id'])
        
        # Comparar cada cuenta en todos los servidores
        inconsistencies = 0
        
        for account_id in sorted(all_account_ids):
            balances = {}
            versions = {}
            
            for server_config in get_servers():
                db_name = server_config['db_name']
                server_name = server_config['name']
                
                db = client[db_name]
                account = db.accounts.find_one({"account_id": account_id}, {"balance": 1, "version": 1, "owner": 1})
                
                if account:
                    balances[server_name] = account.get('balance', 0)
                    versions[server_name] = account.get('version', 0)
                else:
                    balances[server_name] = "NO EXISTE"
                    versions[server_name] = "N/A"
            
            # Verificar consistencia
            if len(set(balances.values())) > 1:
                inconsistencies += 1
                print(f"❌ {account_id}: INCONSISTENTE")
                for server_name, balance in balances.items():
                    print(f"   {server_name}: ${balance if isinstance(balance, (int, float)) else balance} (v{versions[server_name]})")
            else:
                print(f"✅ {account_id}: ${list(balances.values())[0]:,.2f}")
        
        client.close()
        
        print(f"\n📈 RESUMEN: {len(all_account_ids)} cuentas, {inconsistencies} inconsistentes")
        
        if inconsistencies == 0:
            print("🎉 ¡TODOS LOS SERVIDORES ESTÁN SINCRONIZADOS!")
        else:
            print("⚠️  Hay inconsistencias entre servidores")
        
    except Exception as e:
        print(f"❌ Error verificando sincronización: {e}")

if __name__ == "__main__":
    from utils import print_banner
    print_banner()
    
    force_sync_all_servers()
    
    print("\n💡 Pasos siguientes:")
    print("   1. Reinicia todos los servidores: python server.py 1, 2, 3")
    print("   2. Reinicia el middleware: python middleware.py")
    print("   3. Prueba las transferencias nuevamente")
    print("   4. Verifica los logs para ver que todo funciona")