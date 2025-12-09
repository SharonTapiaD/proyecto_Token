#!/usr/bin/env python3
"""
Script de emergencia para crear cuentas directamente en MongoDB
"""

import pymongo
from datetime import datetime
from config import MONGO_HOST, MONGO_PORT, get_servers
import sys

def create_emergency_accounts():
    """Crear cuentas de emergencia en TODAS las bases de datos"""
    print("🆘 CREANDO CUENTAS DE EMERGENCIA")
    print("="*60)
    
    try:
        # Conectar a MongoDB
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
        
        print("📡 Conectando a MongoDB...")
        client.admin.command('ping')
        print("✅ MongoDB conectado")
        
        # Cuentas de emergencia
        emergency_accounts = [
            {
                "account_id": "DEMO001",
                "owner": "Diego",
                "user_id": "user_diego",
                "password": "1234",
                "balance": 5000.0,
                "version": 1,
                "created_at": datetime.now(),
                "last_modified": datetime.now(),
                "status": "active",
                "email": "diego@example.com",
                "phone": "+52 55 1111 1111",
                "address": "Ciudad de México"
            },
            {
                "account_id": "DEMO002",
                "owner": "Jorge",
                "user_id": "user_jorge",
                "password": "1234",
                "balance": 3000.0,
                "version": 1,
                "created_at": datetime.now(),
                "last_modified": datetime.now(),
                "status": "active",
                "email": "jorge@example.com",
                "phone": "+52 55 2222 2222",
                "address": "Guadalajara"
            },
            {
                "account_id": "DEMO003",
                "owner": "Nestor",
                "user_id": "user_nestor",
                "password": "1234",
                "balance": 7000.0,
                "version": 1,
                "created_at": datetime.now(),
                "last_modified": datetime.now(),
                "status": "active",
                "email": "nestor@example.com",
                "phone": "+52 55 3333 3333",
                "address": "Monterrey"
            },
            {
                "account_id": "ADMIN",
                "owner": "Administrador",
                "user_id": "user_admin",
                "password": "admin123",
                "balance": 10000.0,
                "version": 1,
                "created_at": datetime.now(),
                "last_modified": datetime.now(),
                "status": "active",
                "email": "admin@banco.com",
                "phone": "+52 55 0000 0000",
                "address": "Oficinas Centrales"
            }
        ]
        
        total_created = 0
        
        # Crear en TODAS las bases de datos
        for server_config in get_servers():
            db_name = server_config['db_name']
            server_name = server_config['name']
            
            print(f"\n🔧 Procesando: {server_name} → {db_name}")
            
            db = client[db_name]
            
            # Asegurar que existe la colección
            if 'accounts' not in db.list_collection_names():
                db.create_collection('accounts')
                print(f"   📁 Colección 'accounts' creada")
            
            accounts_collection = db.accounts
            
            # Crear índice único
            accounts_collection.create_index("account_id", unique=True)
            
            # Insertar cada cuenta
            created_in_server = 0
            for account in emergency_accounts:
                try:
                    # Verificar si ya existe
                    existing = accounts_collection.find_one({"account_id": account["account_id"]})
                    
                    if not existing:
                        accounts_collection.insert_one(account)
                        created_in_server += 1
                        print(f"   ✅ {account['account_id']}: {account['owner']} - ${account['balance']:.2f}")
                    else:
                        print(f"   ⚠️ {account['account_id']}: Ya existe")
                        
                except pymongo.errors.DuplicateKeyError:
                    print(f"   ⚠️ {account['account_id']}: Ya existe (duplicado)")
                except Exception as e:
                    print(f"   ❌ Error con {account['account_id']}: {e}")
            
            total_created += created_in_server
            print(f"   📊 Creadas en {server_name}: {created_in_server}")
        
        client.close()
        
        print("\n" + "="*60)
        print(f"🎉 ¡CUENTAS CREADAS EXITOSAMENTE!")
        print(f"   📈 Total de inserciones: {total_created}")
        print(f"   👥 Cuentas disponibles: DEMO001, DEMO002, DEMO003, ADMIN")
        print(f"   🔑 Contraseña: 1234 (admin123 para ADMIN)")
        print("\n💡 Ahora puedes iniciar el sistema completo:")
        print("   1. python server.py 1")
        print("   2. python server.py 2")
        print("   3. python server.py 3")
        print("   4. python middleware.py")
        print("   5. python web_server.py")
        print("   6. Ir a http://localhost:8000")
        print("="*60)
        
    except Exception as e:
        print(f"❌ ERROR CRÍTICO: {e}")
        print("\n💡 Soluciones posibles:")
        print("   1. Asegúrate que MongoDB esté ejecutándose:")
        print("      Windows: net start MongoDB")
        print("      Linux/Mac: mongod --port 27017")
        print("   2. Verifica que el puerto 27017 esté libre")
        sys.exit(1)

def verify_accounts():
    """Verificar que las cuentas se crearon correctamente"""
    print("\n🔍 VERIFICANDO CUENTAS CREADAS...")
    print("-"*40)
    
    try:
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
        
        for server_config in get_servers():
            db_name = server_config['db_name']
            server_name = server_config['name']
            
            db = client[db_name]
            accounts = list(db.accounts.find({}, {"_id": 0, "account_id": 1, "owner": 1, "balance": 1}))
            
            print(f"\n📋 {server_name} ({db_name}): {len(accounts)} cuentas")
            
            for acc in accounts:
                print(f"   • {acc['account_id']}: {acc['owner']} - ${acc['balance']:.2f}")
        
        client.close()
        
    except Exception as e:
        print(f"❌ Error verificando: {e}")

if __name__ == "__main__":
    from utils import print_banner
    print_banner()
    
    create_emergency_accounts()
    verify_accounts()