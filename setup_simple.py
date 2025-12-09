#!/usr/bin/env python3
"""
Setup simplificado para MongoDB standalone (sin replica set)
Configura las bases de datos iniciales para el sistema bancario
"""

import subprocess
import sys
import time
import pymongo
from datetime import datetime
from config import SERVERS, MONGO_HOST, MONGO_PORT
from utils import log, print_banner, check_database_connection

def setup_mongodb():
    """Configurar MongoDB para modo standalone"""
    print_banner()
    print("\n" + "="*60)
    print("🏦 CONFIGURANDO SISTEMA BANCARIO DISTRIBUIDO")
    print("="*60)
    
    try:
        # Verificar conexión a MongoDB
        log("📡 Conectando a MongoDB...", "INFO")
        
        if not check_database_connection():
            log("❌ No se puede conectar a MongoDB", "ERROR")
            print("\n💡 SOLUCIÓN:")
            print("   1. Asegúrate de que MongoDB esté ejecutándose")
            print("   2. En Windows: net start MongoDB")
            print("   3. En Linux: sudo systemctl start mongod")
            print("   4. En macOS: brew services start mongodb-community")
            return False
        
        # Conectar a MongoDB
        client = pymongo.MongoClient(
            MONGO_HOST, 
            MONGO_PORT,
            serverSelectionTimeoutMS=10000
        )
        
        # Verificar conexión
        client.admin.command('ismaster')
        log("✅ MongoDB conectado exitosamente", "SUCCESS")
        
        print("\n🗄️ CREANDO BASES DE DATOS Y COLECCIONES")
        print("-"*50)
        
        # Crear bases de datos para cada servidor
        total_accounts_created = 0
        
        for server in SERVERS:
            db_name = server['db_name']
            server_name = server['name']
            
            print(f"\n🔧 Configurando: {server_name} → {db_name}")
            
            # Seleccionar/crear base de datos
            db = client[db_name]
            
            # Crear colección de cuentas si no existe
            if 'accounts' not in db.list_collection_names():
                accounts_collection = db.create_collection('accounts')
                
                # Crear índices para rendimiento
                accounts_collection.create_index("account_id", unique=True)
                accounts_collection.create_index("user_id")
                accounts_collection.create_index("version")
                accounts_collection.create_index("owner")
                accounts_collection.create_index("created_at")
                accounts_collection.create_index("last_modified")
                
                log(f"  ✅ Colección 'accounts' creada con índices", "SUCCESS")
            else:
                log(f"  ℹ️ Colección 'accounts' ya existe", "INFO")
            
            # Crear colección de transacciones si no existe
            if 'transactions' not in db.list_collection_names():
                transactions_collection = db.create_collection('transactions')
                
                # Crear índices para transacciones
                transactions_collection.create_index("transaction_id", unique=True)
                transactions_collection.create_index("account_id")
                transactions_collection.create_index("timestamp")
                transactions_collection.create_index("type")
                
                log(f"  ✅ Colección 'transactions' creada", "SUCCESS")
            
            # Verificar si ya hay datos
            accounts_collection = db.accounts
            existing_accounts = accounts_collection.count_documents({})
            
            if existing_accounts > 0:
                log(f"  📊 Ya existen {existing_accounts} cuentas", "INFO")
                
                # Mostrar algunas cuentas existentes
                sample_accounts = list(accounts_collection.find().limit(3))
                for acc in sample_accounts:
                    print(f"     • {acc.get('account_id', 'N/A')}: {acc.get('owner', 'N/A')} - ${acc.get('balance', 0):,.2f}")
            else:
                # Insertar cuentas de demostración
                demo_accounts = create_demo_accounts()
                inserted_count = 0
                
                for account in demo_accounts:
                    try:
                        # Verificar si ya existe
                        existing = accounts_collection.find_one({"account_id": account["account_id"]})
                        if not existing:
                            accounts_collection.insert_one(account.copy())
                            inserted_count += 1
                    except pymongo.errors.DuplicateKeyError:
                        pass  # Ya existe
                
                if inserted_count > 0:
                    log(f"  ✅ {inserted_count} cuentas demo creadas", "SUCCESS")
                    total_accounts_created += inserted_count
                    
                    # Mostrar cuentas creadas
                    for account in demo_accounts[:3]:  # Mostrar solo 3
                        print(f"     • {account['account_id']}: {account['owner']} - ${account['balance']:,.2f}")
                    
                    if len(demo_accounts) > 3:
                        print(f"     • ... y {len(demo_accounts) - 3} más")
                else:
                    log(f"  ℹ️ Las cuentas demo ya existían", "INFO")
        
        client.close()
        
        print("\n" + "="*60)
        
        if total_accounts_created > 0:
            log(f"🎉 ¡Configuración completada! Se crearon {total_accounts_created} cuentas", "SUCCESS")
        else:
            log("🎉 ¡Configuración completada! Las bases de datos ya estaban listas", "SUCCESS")
        
        print("\n💻 CUENTAS DE DEMOSTRACIÓN DISPONIBLES:")
        print("   Usuario      Propietario   Contraseña   Saldo Inicial")
        print("   -----------  ------------  -----------  -------------")
        print("   • DEMO001     Diego         1234         $5,000.00")
        print("   • DEMO002     Jorge         1234         $3,000.00")
        print("   • DEMO003     Nestor        1234         $7,000.00")
        print("   • ADMIN       Administrador  admin123     $10,000.00")
        
        print("\n🚀 SISTEMA LISTO PARA USAR:")
        print("   1. Ejecuta middleware.py")
        print("   2. Ejecuta server.py 1, server.py 2, server.py 3")
        print("   3. Ejecuta web_server.py")
        print("   4. Abre http://localhost:8000 en tu navegador")
        print("\n💡 O usa EJECUTAR_WEB.bat para hacer todo automáticamente")
        
        return True
        
    except pymongo.errors.ServerSelectionTimeoutError:
        log("❌ Error: No se puede conectar a MongoDB", "ERROR")
        print("   Asegúrate de que MongoDB esté ejecutándose en puerto 27017")
        print("   Comando: mongod --port 27017")
        return False
    except pymongo.errors.ConnectionFailure as e:
        log(f"❌ Error de conexión a MongoDB: {e}", "ERROR")
        return False
    except Exception as e:
        log(f"❌ Error configurando MongoDB: {e}", "ERROR")
        import traceback
        traceback.print_exc()
        return False

def create_demo_accounts():
    """Crear cuentas de demostración"""
    demo_accounts = [
    {
        "account_id": "DEMO001",
        "owner": "Diego",  # ✅ TU NOMBRE
        "user_id": "user_diego",
        "password": "1234",
        "balance": 5000.0,
        "version": 1,
        "created_at": datetime.now(),
        "last_modified": datetime.now(),
        "status": "active",
        "email": "diego@example.com",  # Opcional: cambia el email
        "phone": "+52 55 1111 1111",   # Opcional: cambia teléfono
        "address": "Dirección de Diego"  # Opcional
    },
    {
        "account_id": "DEMO002",
        "owner": "Jorge",  # ✅ NOMBRE DE COMPAÑERO
        "user_id": "user_jorge", 
        "password": "1234",
        "balance": 3000.0,
        "version": 1,
        "created_at": datetime.now(),
        "last_modified": datetime.now(),
        "status": "active",
        "email": "jorge@example.com",
        "phone": "+52 55 2222 2222",
        "address": "Dirección de Jorge"
    },
    {
        "account_id": "DEMO003",
        "owner": "Nestor",  # ✅ NOMBRE DE COMPAÑERO
        "user_id": "user_nestor",
        "password": "1234",
        "balance": 7000.0,
        "version": 1,
        "created_at": datetime.now(),
        "last_modified": datetime.now(),
        "status": "active",
        "email": "nestor@example.com",
        "phone": "+52 55 3333 3333",
        "address": "Dirección de Nestor"
    },
    # ADMIN puede quedarse igual
    {
        "account_id": "ADMIN",
        "owner": "Administrador",
        # ... todo lo demás igual
    }
]
    
    return demo_accounts

def check_dependencies():
    """Verificar dependencias necesarias"""
    log("🔍 Verificando dependencias...", "INFO")
    
    dependencies = [
        ("Pyro5", "Pyro5.api"),
        ("pymongo", "pymongo"),
        ("schedule", "schedule")
    ]
    
    all_installed = True
    
    for package_name, import_name in dependencies:
        try:
            __import__(import_name.split('.')[0])
            log(f"  ✅ {package_name} disponible", "SUCCESS")
        except ImportError:
            log(f"  ❌ {package_name} no encontrado", "ERROR")
            print(f"      Instalar con: pip install {package_name.lower()}")
            all_installed = False
    
    return all_installed

def clean_old_setup():
    """Limpiar configuración anterior si existe"""
    import os
    backup_dir = "./backups"
    
    if os.path.exists(backup_dir):
        import shutil
        import time
        
        # Crear backup de la configuración anterior
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        old_backup = f"{backup_dir}/old_config_{timestamp}"
        
        print(f"\n📦 Haciendo backup de configuración anterior en: {old_backup}")
        
        # Aquí podrías agregar lógica para backup de bases de datos
        # Por ahora solo creamos un marcador
        os.makedirs(old_backup, exist_ok=True)
        with open(f"{old_backup}/backup_info.txt", "w") as f:
            f.write(f"Backup creado el: {datetime.now()}\n")
            f.write("Configuración anterior del sistema bancario\n")
        
        log(f"Backup de configuración anterior creado", "INFO")

if __name__ == "__main__":
    try:
        # Verificar dependencias
        if not check_dependencies():
            print("\n❌ Faltan dependencias. Por favor instálalas primero.")
            sys.exit(1)
        
        # Limpiar configuración anterior si se solicita
        if len(sys.argv) > 1 and sys.argv[1] == "--clean":
            clean_old_setup()
        
        # Ejecutar configuración
        if setup_mongodb():
            print("\n✅ Setup completado exitosamente")
            sys.exit(0)
        else:
            print("\n❌ Error en la configuración")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n❌ Setup cancelado por el usuario")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)