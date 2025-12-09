#!/usr/bin/env python3
"""
Script para limpiar completamente todos los datos del sistema bancario distribuido
Permite resetear el sistema a un estado inicial limpio
"""

import pymongo
import sys
import os
from datetime import datetime
from config import SERVERS, MONGO_HOST, MONGO_PORT, get_servers
from utils import log, print_banner, check_database_connection

def show_current_data():
    """Mostrar datos actuales antes de limpiar"""
    print("\n" + "="*60)
    print("📊 DATOS ACTUALES EN EL SISTEMA")
    print("="*60)
    
    try:
        # Conectar a MongoDB
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
        
        total_accounts = 0
        total_transactions = 0
        
        print("\n🔍 ESCANEANDO BASES DE DATOS...")
        
        for server_config in get_servers():
            db_name = server_config['db_name']
            server_name = server_config['name']
            
            try:
                db = client[db_name]
                
                # Contar cuentas
                accounts_count = db.accounts.count_documents({}) if 'accounts' in db.list_collection_names() else 0
                total_accounts += accounts_count
                
                # Contar transacciones
                transactions_count = db.transactions.count_documents({}) if 'transactions' in db.list_collection_names() else 0
                total_transactions += transactions_count
                
                print(f"\n🏦 {server_name} ({db_name}):")
                print(f"   👤 Cuentas: {accounts_count}")
                print(f"   💳 Transacciones: {transactions_count}")
                
                # Mostrar algunas cuentas si hay pocas
                if accounts_count > 0 and accounts_count <= 5:
                    accounts = list(db.accounts.find({}, {"_id": 0, "account_id": 1, "owner": 1, "balance": 1}).limit(5))
                    for acc in accounts:
                        owner = acc.get('owner', 'N/A')
                        balance = acc.get('balance', 0)
                        print(f"      • {acc.get('account_id', 'N/A')}: {owner} - ${balance:,.2f}")
                
            except Exception as e:
                print(f"   ❌ Error accediendo a {server_name}: {e}")
        
        client.close()
        
        print("\n" + "="*60)
        print(f"📈 RESUMEN TOTAL:")
        print(f"   👥 Total de cuentas: {total_accounts}")
        print(f"   📋 Total de transacciones: {total_transactions}")
        print(f"   🖥️  Servidores: {len(get_servers())}")
        print("="*60)
        
        return total_accounts > 0 or total_transactions > 0
        
    except Exception as e:
        print(f"❌ Error mostrando datos: {e}")
        return False

def clean_all_servers():
    """Limpiar todos los datos de todos los servidores"""
    print("\n" + "="*60)
    print("🧹 LIMPIEZA COMPLETA DEL SISTEMA BANCARIO")
    print("="*60)
    print("⚠️  ¡ADVERTENCIA! Esto eliminará TODOS los datos:")
    print("    • Todas las cuentas bancarias")
    print("    • Todas las transacciones")
    print("    • Todos los datos de usuarios")
    print("="*60)
    
    # Confirmar acción
    print("\n❓ ¿Estás completamente seguro?")
    print("   Escribe 'LIMPIAR' para proceder o 'CANCELAR' para salir")
    
    confirm = input("\nConfirmación: ").strip()
    
    if confirm != "LIMPIAR":
        print("\n❌ Operación cancelada")
        return False
    
    try:
        # Conectar a MongoDB
        print("\n📡 Conectando a MongoDB...")
        
        if not check_database_connection():
            print("❌ No se puede conectar a MongoDB")
            return False
        
        client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
        
        # Verificar conexión
        client.admin.command('ismaster')
        print("✅ MongoDB conectado exitosamente")
        
        # Limpiar cada base de datos
        total_accounts_deleted = 0
        total_transactions_deleted = 0
        
        print("\n🗑️ INICIANDO LIMPIEZA...")
        
        for server_config in get_servers():
            db_name = server_config['db_name']
            server_name = server_config['name']
            
            print(f"\n🔧 Procesando {server_name} ({db_name})...")
            
            try:
                db = client[db_name]
                
                # Limpiar colección de cuentas
                if 'accounts' in db.list_collection_names():
                    accounts_collection = db.accounts
                    accounts_before = accounts_collection.count_documents({})
                    
                    if accounts_before > 0:
                        delete_result = accounts_collection.delete_many({})
                        accounts_deleted = delete_result.deleted_count
                        total_accounts_deleted += accounts_deleted
                        print(f"   ✅ {accounts_deleted} cuentas eliminadas")
                    else:
                        print(f"   ℹ️ No hay cuentas para eliminar")
                
                # Limpiar colección de transacciones
                if 'transactions' in db.list_collection_names():
                    transactions_collection = db.transactions
                    transactions_before = transactions_collection.count_documents({})
                    
                    if transactions_before > 0:
                        delete_result = transactions_collection.delete_many({})
                        transactions_deleted = delete_result.deleted_count
                        total_transactions_deleted += transactions_deleted
                        print(f"   ✅ {transactions_deleted} transacciones eliminadas")
                
                # Opcional: Eliminar índices y recrearlos
                # (Esto ayuda si hay problemas con índices corruptos)
                recreate_indexes = input(f"\n   🔧 ¿Recrear índices en {server_name}? (s/n): ").lower() == 's'
                if recreate_indexes:
                    if 'accounts' in db.list_collection_names():
                        db.accounts.drop_indexes()
                        db.accounts.create_index("account_id", unique=True)
                        db.accounts.create_index("owner")
                        db.accounts.create_index("version")
                        print(f"   ✅ Índices recreados para 'accounts'")
                    
                    if 'transactions' in db.list_collection_names():
                        db.transactions.drop_indexes()
                        db.transactions.create_index("transaction_id", unique=True)
                        db.transactions.create_index("account_id")
                        print(f"   ✅ Índices recreados para 'transactions'")
                
                print(f"   🎯 {server_name} completamente limpio")
                
            except Exception as e:
                print(f"   ❌ Error limpiando {server_name}: {e}")
                # Continuar con el siguiente servidor
        
        client.close()
        
        # Crear archivo de log de limpieza
        cleanup_log = "./logs/cleanup.log"
        os.makedirs(os.path.dirname(cleanup_log), exist_ok=True)
        
        with open(cleanup_log, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ")
            f.write(f"Limpieza completa realizada: ")
            f.write(f"{total_accounts_deleted} cuentas, {total_transactions_deleted} transacciones eliminadas\n")
        
        print("\n" + "="*60)
        print("🎉 LIMPIEZA COMPLETADA EXITOSAMENTE")
        print("="*60)
        print(f"📊 RESULTADOS:")
        print(f"   👤 Cuentas eliminadas: {total_accounts_deleted}")
        print(f"   💳 Transacciones eliminadas: {total_transactions_deleted}")
        print(f"   🖥️  Servidores limpiados: {len(get_servers())}")
        print(f"   📝 Registro guardado en: {cleanup_log}")
        print("\n💡 El sistema está listo para nuevos datos")
        print("   Ejecuta 'python setup_simple.py' para crear datos de demostración")
        print("="*60)
        
        return True
        
    except pymongo.errors.ServerSelectionTimeoutError:
        print("❌ Error: No se puede conectar a MongoDB")
        print("   Asegúrate de que MongoDB esté ejecutándose en puerto 27017")
        return False
    except Exception as e:
        print(f"❌ Error durante la limpieza: {e}")
        import traceback
        traceback.print_exc()
        return False

def reset_to_demo_data():
    """Opción para restaurar datos de demostración después de limpiar"""
    print("\n" + "="*60)
    print("🔄 RESTAURAR DATOS DE DEMOSTRACIÓN")
    print("="*60)
    
    print("\n❓ ¿Quieres crear datos de demostración ahora?")
    print("   Esto creará cuentas con saldos iniciales")
    print("   Usuario: DEMO001, DEMO002, DEMO003, ADMIN")
    print("   Contraseña: 1234 (admin123 para ADMIN)")
    
    create_demo = input("\nEscribe 'SI' para crear datos de demostración: ").strip().upper()
    
    if create_demo == "SI":
        try:
            print("\n📝 Creando datos de demostración...")
            
            # Importar y ejecutar setup_simple
            import subprocess
            result = subprocess.run([sys.executable, "setup_simple.py"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Datos de demostración creados exitosamente")
                print("\n💻 CUENTAS CREADAS:")
                print("   • DEMO001 - Diego")
                print("   • DEMO002 - Jorge")  
                print("   • DEMO003 - Nestor")
                print("   • ADMIN - Administrador")
            else:
                print("❌ Error creando datos demo")
                print(f"Error: {result.stderr}")
                
        except Exception as e:
            print(f"❌ Error ejecutando setup: {e}")
    else:
        print("ℹ️ No se crearon datos de demostración")

def backup_before_clean():
    """Crear backup antes de limpiar"""
    print("\n" + "="*60)
    print("💾 BACKUP ANTES DE LIMPIAR")
    print("="*60)
    
    print("\n❓ ¿Quieres hacer un backup antes de limpiar?")
    print("   Esto guardará los datos actuales en ./backups/")
    
    do_backup = input("\nEscribe 'BACKUP' para hacer respaldo: ").strip().upper()
    
    if do_backup == "BACKUP":
        try:
            from datetime import datetime
            import shutil
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_dir = f"./backups/pre_cleanup_{timestamp}"
            
            os.makedirs(backup_dir, exist_ok=True)
            
            print(f"\n📦 Creando backup en: {backup_dir}")
            
            # Conectar a MongoDB
            client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
            
            for server_config in get_servers():
                db_name = server_config['db_name']
                server_name = server_config['name']
                
                print(f"   📊 Backup de {server_name}...")
                
                db = client[db_name]
                
                # Backup de cuentas
                if 'accounts' in db.list_collection_names():
                    accounts = list(db.accounts.find({}))
                    backup_file = f"{backup_dir}/{server_name}_accounts.json"
                    
                    import json
                    from bson import json_util
                    
                    with open(backup_file, 'w', encoding='utf-8') as f:
                        json.dump(accounts, f, default=json_util.default, indent=2)
                    
                    print(f"      ✅ {len(accounts)} cuentas guardadas")
            
            client.close()
            
            # Crear archivo info del backup
            info_file = f"{backup_dir}/backup_info.txt"
            with open(info_file, 'w', encoding='utf-8') as f:
                f.write(f"Backup creado: {datetime.now()}\n")
                f.write(f"Motivo: Limpieza del sistema\n")
                f.write(f"Servidores: {len(get_servers())}\n")
            
            print(f"\n✅ Backup completado en: {backup_dir}")
            
        except Exception as e:
            print(f"❌ Error haciendo backup: {e}")
    else:
        print("ℹ️ No se hizo backup")

def show_menu():
    """Mostrar menú de limpieza"""
    print_banner()
    print("\n" + "="*60)
    print("🧹 HERRAMIENTA DE LIMPIEZA DEL SISTEMA BANCARIO")
    print("="*60)
    print("\n🔧 OPCIONES DISPONIBLES:")
    print("   1. Ver datos actuales (solo lectura)")
    print("   2. Limpiar TODO (eliminar todos los datos)")
    print("   3. Backup + Limpiar (recomendado)")
    print("   4. Limpiar y restaurar datos demo")
    print("   5. Salir")
    print("="*60)
    
    try:
        choice = input("\nSelecciona una opción (1-5): ").strip()
        
        if choice == "1":
            show_current_data()
            input("\nPresiona Enter para continuar...")
            return True
            
        elif choice == "2":
            has_data = show_current_data()
            if has_data:
                if clean_all_servers():
                    reset_to_demo_data()
            else:
                print("\n💡 El sistema ya está limpio (no hay datos)")
            input("\nPresiona Enter para continuar...")
            return True
            
        elif choice == "3":
            has_data = show_current_data()
            if has_data:
                backup_before_clean()
                if clean_all_servers():
                    reset_to_demo_data()
            input("\nPresiona Enter para continuar...")
            return True
            
        elif choice == "4":
            has_data = show_current_data()
            if has_data:
                if clean_all_servers():
                    reset_to_demo_data()
            else:
                reset_to_demo_data()
            input("\nPresiona Enter para continuar...")
            return True
            
        elif choice == "5":
            print("\n👋 Saliendo...")
            return False
            
        else:
            print("\n❌ Opción no válida")
            input("Presiona Enter para continuar...")
            return True
            
    except KeyboardInterrupt:
        print("\n\n👋 Operación cancelada por el usuario")
        return False

if __name__ == "__main__":
    try:
        # Verificar dependencias
        try:
            import pymongo
        except ImportError:
            print("❌ pymongo no está instalado")
            print("   Instala con: pip install pymongo")
            sys.exit(1)
        
        # Menú interactivo
        while show_menu():
            pass
        
        print("\n✅ Proceso completado")
        
    except KeyboardInterrupt:
        print("\n\n👋 Programa terminado por el usuario")
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)