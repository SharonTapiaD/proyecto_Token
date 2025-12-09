#!/usr/bin/env python3
"""
Diagnóstico completo de MongoDB para el sistema bancario
"""

import pymongo
import sys
from datetime import datetime
from config import MONGO_HOST, MONGO_PORT, get_servers

def verificar_conexion_mongodb():
    """Verificar conexión a MongoDB"""
    print("\n" + "="*60)
    print("🔍 DIAGNÓSTICO DE MONGODB")
    print("="*60)
    
    try:
        client = pymongo.MongoClient(
            MONGO_HOST, 
            MONGO_PORT,
            serverSelectionTimeoutMS=5000
        )
        
        # Verificar conexión
        client.admin.command('ping')
        print("✅ MongoDB conectado exitosamente")
        
        return client
        
    except Exception as e:
        print(f"❌ ERROR conectando a MongoDB: {e}")
        print("\n💡 SOLUCIONES:")
        print("   1. Asegúrate que MongoDB esté ejecutándose")
        print("   2. Windows: net start MongoDB")
        print("   3. Linux: sudo systemctl start mongod")
        print("   4. Mac: brew services start mongodb-community")
        return None

def verificar_estructura_bases_datos(client):
    """Verificar estructura de bases de datos"""
    print("\n📊 VERIFICANDO ESTRUCTURA DE BASES DE DATOS:")
    print("-"*50)
    
    databases = client.list_database_names()
    print(f"Bases de datos encontradas: {databases}")
    
    for server_config in get_servers():
        db_name = server_config['db_name']
        server_name = server_config['name']
        
        print(f"\n🔧 {server_name} → {db_name}:")
        
        if db_name in databases:
            db = client[db_name]
            collections = db.list_collection_names()
            print(f"   ✅ Base de datos existe")
            print(f"   📁 Colecciones: {collections}")
            
            if 'accounts' in collections:
                accounts_count = db.accounts.count_documents({})
                print(f"   👤 Cuentas: {accounts_count}")
                
                # Mostrar algunas cuentas
                if accounts_count > 0:
                    accounts = list(db.accounts.find().limit(3))
                    for acc in accounts:
                        print(f"      • {acc.get('account_id')}: {acc.get('owner')} - ${acc.get('balance', 0):,.2f}")
            else:
                print(f"   ❌ NO existe colección 'accounts'")
        else:
            print(f"   ❌ Base de datos NO existe")

def verificar_cuentas_demo(client):
    """Verificar que existan las cuentas DEMO en todas las bases"""
    print("\n👥 VERIFICANDO CUENTAS DEMO EN TODAS LAS BASES:")
    print("-"*50)
    
    demo_accounts = ['DEMO001', 'DEMO002', 'DEMO003', 'ADMIN']
    
    for account_id in demo_accounts:
        print(f"\n📋 Cuenta: {account_id}")
        
        for server_config in get_servers():
            db_name = server_config['db_name']
            server_name = server_config['name']
            
            if db_name in client.list_database_names():
                db = client[db_name]
                account = db.accounts.find_one({"account_id": account_id})
                
                if account:
                    balance = account.get('balance', 0)
                    version = account.get('version', 0)
                    print(f"   ✅ {server_name}: ${balance:,.2f} (v{version})")
                else:
                    print(f"   ❌ {server_name}: NO EXISTE")

def test_transferencia_directa_mongodb(client):
    """Probar transferencia directamente en MongoDB"""
    print("\n🧪 PROBANDO TRANSFERENCIA DIRECTA EN MONGODB:")
    print("-"*50)
    
    # Usar la primera base de datos
    db_name = get_servers()[0]['db_name']
    db = client[db_name]
    
    print(f"📊 Usando base de datos: {db_name}")
    
    # Verificar saldos iniciales
    demo001 = db.accounts.find_one({"account_id": "DEMO001"})
    demo002 = db.accounts.find_one({"account_id": "DEMO002"})
    
    if not demo001 or not demo002:
        print("❌ Una o ambas cuentas DEMO no existen")
        return
    
    print(f"💰 Saldos INICIALES:")
    print(f"   DEMO001: ${demo001.get('balance', 0):,.2f} (v{demo001.get('version', 0)})")
    print(f"   DEMO002: ${demo002.get('balance', 0):,.2f} (v{demo002.get('version', 0)})")
    
    # Intentar transferencia manual
    monto = 100
    print(f"\n🔄 Intentando transferencia de ${monto:,.2f}...")
    
    try:
        # 1. Debitar DEMO001
        result1 = db.accounts.update_one(
            {"account_id": "DEMO001", "balance": {"$gte": monto}},
            {
                "$inc": {"balance": -monto, "version": 1},
                "$set": {"last_modified": datetime.now()}
            }
        )
        
        if result1.modified_count == 0:
            print("❌ No se pudo debitar DEMO001 (saldo insuficiente o no encontrado)")
            return
        
        # 2. Acreditar DEMO002
        result2 = db.accounts.update_one(
            {"account_id": "DEMO002"},
            {
                "$inc": {"balance": monto, "version": 1},
                "$set": {"last_modified": datetime.now()}
            }
        )
        
        if result2.modified_count == 0:
            print("❌ No se pudo acreditar DEMO002")
            # Revertir débito
            db.accounts.update_one(
                {"account_id": "DEMO001"},
                {"$inc": {"balance": monto, "version": 1}}
            )
            return
        
        # Verificar saldos finales
        demo001_final = db.accounts.find_one({"account_id": "DEMO001"})
        demo002_final = db.accounts.find_one({"account_id": "DEMO002"})
        
        print(f"\n✅ TRANSFERENCIA DIRECTA EXITOSA")
        print(f"💰 Saldos FINALES:")
        print(f"   DEMO001: ${demo001_final.get('balance', 0):,.2f} (v{demo001_final.get('version', 0)})")
        print(f"   DEMO002: ${demo002_final.get('balance', 0):,.2f} (v{demo002_final.get('version', 0)})")
        
    except Exception as e:
        print(f"❌ Error en transferencia directa: {e}")
        import traceback
        traceback.print_exc()

def crear_cuentas_si_no_existen(client):
    """Crear cuentas DEMO si no existen"""
    print("\n🛠️ CREANDO/VERIFICANDO CUENTAS DEMO:")
    print("-"*50)
    
    cuentas_demo = [
        {
            "account_id": "DEMO001",
            "owner": "Diego",
            "balance": 5000.0,
            "version": 1,
            "created_at": datetime.now(),
            "last_modified": datetime.now(),
            "status": "active",
            "password": "1234"
        },
        {
            "account_id": "DEMO002", 
            "owner": "Jorge",
            "balance": 3000.0,
            "version": 1,
            "created_at": datetime.now(),
            "last_modified": datetime.now(),
            "status": "active",
            "password": "1234"
        },
        {
            "account_id": "DEMO003",
            "owner": "Nestor",
            "balance": 7000.0,
            "version": 1,
            "created_at": datetime.now(),
            "last_modified": datetime.now(),
            "status": "active",
            "password": "1234"
        },
        {
            "account_id": "ADMIN",
            "owner": "Administrador",
            "balance": 10000.0,
            "version": 1,
            "created_at": datetime.now(),
            "last_modified": datetime.now(),
            "status": "active",
            "password": "admin123"
        }
    ]
    
    for server_config in get_servers():
        db_name = server_config['db_name']
        server_name = server_config['name']
        
        print(f"\n🔧 {server_name} ({db_name}):")
        
        # Asegurar que existe la base de datos
        if db_name not in client.list_database_names():
            print(f"   ⚠️ Creando base de datos...")
        
        db = client[db_name]
        
        # Asegurar colección accounts
        if 'accounts' not in db.list_collection_names():
            db.create_collection('accounts')
            print(f"   📁 Colección 'accounts' creada")
        
        # Crear índice único
        db.accounts.create_index("account_id", unique=True)
        
        # Insertar/actualizar cuentas
        creadas = 0
        actualizadas = 0
        
        for cuenta in cuentas_demo:
            try:
                # Intentar insertar
                db.accounts.insert_one(cuenta.copy())
                creadas += 1
                print(f"   ✅ {cuenta['account_id']}: Creada (${cuenta['balance']:,.2f})")
            except pymongo.errors.DuplicateKeyError:
                # Ya existe, actualizar si es necesario
                actualizadas += 1
                print(f"   ℹ️ {cuenta['account_id']}: Ya existe")
        
        print(f"   📊 Resumen: {creadas} creadas, {actualizadas} ya existían")

def main():
    """Función principal de diagnóstico"""
    from utils import print_banner
    print_banner()
    
    print("\n" + "="*60)
    print("🔧 DIAGNÓSTICO COMPLETO DEL SISTEMA BANCARIO")
    print("="*60)
    
    # 1. Verificar conexión MongoDB
    client = verificar_conexion_mongodb()
    if not client:
        sys.exit(1)
    
    # 2. Verificar estructura
    verificar_estructura_bases_datos(client)
    
    # 3. Verificar cuentas DEMO
    verificar_cuentas_demo(client)
    
    # 4. Probar transferencia directa
    test_transferencia_directa_mongodb(client)
    
    # 5. Preguntar si crear cuentas si no existen
    print("\n" + "="*60)
    respuesta = input("\n¿Crear/restaurar cuentas DEMO? (s/n): ").lower()
    
    if respuesta == 's':
        crear_cuentas_si_no_existen(client)
    
    client.close()
    
    print("\n" + "="*60)
    print("✅ DIAGNÓSTICO COMPLETADO")
    print("="*60)
    
    print("\n📋 PASOS SIGUIENTES:")
    print("   1. Ejecuta este diagnóstico para ver el estado actual")
    print("   2. Si faltan cuentas, créalas con la opción 's'")
    print("   3. Si la transferencia directa funciona, el problema está en el código")
    print("   4. Si no funciona, el problema está en MongoDB")
    
    print("\n💡 Si el diagnóstico muestra problemas:")
    print("   • Ejecuta: python clean_all_data.py")
    print("   • Luego: python setup_simple.py")
    print("   • Finalmente: python emergency_setup.py")

if __name__ == "__main__":
    main()