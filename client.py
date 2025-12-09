#!/usr/bin/env python3
"""
Cliente bancario con interfaz de usuario en consola
Permite interactuar con el sistema bancario distribuido
"""

import uuid
import time
import sys
import os
from datetime import datetime

# Importar middleware
try:
    from middleware import BankingMiddleware
    from utils import log, print_banner, format_currency
except ImportError as e:
    print(f"❌ Error importando módulos: {e}")
    print("💡 Asegúrate de que middleware.py y utils.py estén en el mismo directorio")
    sys.exit(1)

class BankingClient:
    def __init__(self, middleware):
        """Inicializar cliente bancario"""
        self.middleware = middleware
        self.client_id = str(uuid.uuid4())[:8]  # ID único del cliente
        self.current_account = None
        self.current_balance = 0
        self.account_owner = ""
        
        log(f"Cliente iniciado con ID: {self.client_id}", "INFO")
    
    def clear_screen(self):
        """Limpiar pantalla de consola"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def show_menu(self):
        """Mostrar menú principal con diseño mejorado"""
        self.clear_screen()
        
        print("\n" + "═" * 60)
        print("         🏦 SISTEMA BANCARIO DISTRIBUIDO 🏦")
        print("═" * 60)
        
        # Información de sesión
        if self.current_account:
            print(f"\n👤 SESIÓN ACTIVA:")
            print(f"   📋 Cuenta: {self.current_account}")
            print(f"   👤 Titular: {self.account_owner}")
            print(f"   💰 Saldo: {format_currency(self.current_balance)}")
            print(f"   🆔 Cliente: {self.client_id}")
        else:
            print(f"\n🔒 NO HAY SESIÓN ACTIVA")
            print(f"   🆔 Cliente: {self.client_id}")
        
        print("\n" + "─" * 60)
        print("📋 MENÚ PRINCIPAL:")
        print("─" * 60)
        
        # Opciones disponibles
        menu_options = [
            ("1", "🔑", "Iniciar sesión en cuenta"),
            ("2", "📝", "Crear nueva cuenta"),
            ("3", "💰", "Ver saldo"),
            ("4", "📥", "Realizar depósito"),
            ("5", "📤", "Realizar retiro"),
            ("6", "🔄", "Transferir dinero"),
            ("7", "🚪", "Cerrar sesión"),
            ("8", "📊", "Ver estado del sistema"),
            ("9", "💾", "Backup manual"),
            ("10", "📋", "Ver todas las cuentas"),
            ("11", "📄", "Lista de cuentas (Admin)"),
            ("0", "❌", "Salir")
        ]
        
        for num, icon, text in menu_options:
            print(f"   {icon} {num:>2}. {text}")
        
        print("═" * 60)
    
    def show_available_accounts(self):
        """Mostrar todas las cuentas disponibles"""
        print("\n" + "─" * 40)
        print("📋 CUENTAS DISPONIBLES")
        print("─" * 40)
        
        result = self.middleware.get_all_accounts_from_primary()
        
        if not result["success"]:
            print("❌ No se pudieron obtener las cuentas")
            print(f"   Error: {result.get('message', 'Desconocido')}")
            return
        
        accounts = result.get("accounts", [])
        if not accounts:
            print("📝 No hay cuentas registradas en el sistema")
            print("💡 Usa la opción 2 para crear una nueva cuenta")
            return
        
        print(f"Total de cuentas: {len(accounts)}")
        print()
        
        # Obtener sesiones activas
        active_sessions = self.middleware.get_active_sessions()
        
        for i, account in enumerate(accounts, 1):
            account_id = account.get('account_id', 'N/A')
            owner = account.get('owner', 'N/A')
            balance = account.get('balance', 0)
            status = account.get('status', 'active')
            
            # Verificar si está en uso
            in_use = account_id in active_sessions
            status_icon = "🔒" if in_use else "🟢"
            status_text = "EN USO" if in_use else "DISPONIBLE"
            
            # Mostrar información básica
            print(f"{i:2d}. {account_id:<12} | {owner:<20} | {format_currency(balance):>12} | {status_icon} {status_text}")
        
        print("─" * 40)
        print("💡 Cuentas de demostración: DEMO001, DEMO002, DEMO003, ADMIN")
        print("   Contraseña: 1234 (admin123 para ADMIN)")
    
    def login_to_account(self):
        """Iniciar sesión en una cuenta"""
        if self.current_account:
            print(f"\n⚠️ Ya tienes una sesión activa en la cuenta {self.current_account}")
            print("   Cierra la sesión actual primero (opción 7)")
            return
        
        print("\n" + "─" * 40)
        print("🔑 INICIAR SESIÓN")
        print("─" * 40)
        
        # Mostrar cuentas disponibles primero
        self.show_available_accounts()
        
        print("\n📝 Ingresa los datos de acceso:")
        
        account_id = input("\n   ID de la cuenta: ").strip().upper()
        
        if not account_id:
            print("❌ ID de cuenta no puede estar vacío")
            return
        
        # En un sistema real, pediríamos contraseña
        # Por ahora, usamos una contraseña simple
        password = input("   Contraseña: ").strip()
        
        if not password:
            print("⚠️ Usando contraseña por defecto (1234)")
            password = "1234"
        
        print(f"\n🔄 Conectando a cuenta {account_id}...")
        
        try:
            # Primero verificar si la cuenta existe consultando el saldo
            server_status = self.middleware.get_server_status()
            active_servers = [name for name, status in server_status.items() if status.get("active")]
            
            if not active_servers:
                print("❌ No hay servidores disponibles")
                return
            
            # Intentar login
            result = self.middleware.login(account_id, self.client_id, password)
            
            if result["success"]:
                self.current_account = account_id
                self.current_balance = result.get("balance", 0)
                self.account_owner = result.get("owner", "Desconocido")
                
                print(f"\n✅ {result['message']}")
                print(f"   👤 Bienvenido, {self.account_owner}!")
                print(f"   💰 Saldo actual: {format_currency(self.current_balance)}")
                print(f"   ⏰ Sesión válida por 30 minutos")
                
            else:
                print(f"\n❌ {result['message']}")
                
                if "no encontrada" in result.get("message", "").lower():
                    print("💡 ¿Quieres crear esta cuenta?")
                    create = input("   Escribe 'SI' para crear la cuenta: ").upper()
                    if create == "SI":
                        self.create_account_prefilled(account_id)
                
        except Exception as e:
            print(f"❌ Error conectando a la cuenta: {e}")
    
    def create_account_prefilled(self, account_id):
        """Crear cuenta con ID prefijado"""
        print(f"\n📝 Creando nueva cuenta: {account_id}")
        owner = input("   Nombre del propietario: ").strip()
        
        if not owner:
            print("❌ El nombre del propietario es obligatorio")
            return
        
        try:
            initial_balance = float(input("   Saldo inicial (0 si no especifica): ") or "0")
            if initial_balance < 0:
                print("❌ El saldo inicial no puede ser negativo")
                return
        except ValueError:
            print("❌ Saldo inicial debe ser un número válido")
            return
        
        result = self.middleware.create_account(account_id, owner, initial_balance, self.client_id)
        
        if result["success"]:
            print(f"\n✅ {result['message']}")
            print(f"   📋 Cuenta: {account_id}")
            print(f"   👤 Propietario: {owner}")
            print(f"   💰 Saldo inicial: {format_currency(initial_balance)}")
            
            # Preguntar si quiere iniciar sesión
            login_now = input("\n   ¿Iniciar sesión ahora? (s/n): ").lower()
            if login_now == 's':
                self.current_account = account_id
                self.current_balance = initial_balance
                self.account_owner = owner
                print(f"✅ Sesión iniciada en cuenta {account_id}")
        else:
            print(f"\n❌ {result['message']}")
    
    def logout_from_account(self):
        """Cerrar sesión actual"""
        if not self.current_account:
            print("\nℹ️ No hay sesión activa")
            return
        
        print(f"\n🚪 Cerrando sesión de cuenta {self.current_account}...")
        
        result = self.middleware.logout(self.current_account, self.client_id)
        
        if result["success"]:
            print(f"✅ {result['message']}")
            self.current_account = None
            self.current_balance = 0
            self.account_owner = ""
        else:
            print(f"❌ {result['message']}")
    
    def create_account(self):
        """Crear nueva cuenta bancaria"""
        print("\n" + "─" * 40)
        print("📝 CREAR NUEVA CUENTA")
        print("─" * 40)
        
        try:
            account_id = input("\n   ID para la nueva cuenta: ").strip().upper()
            if not account_id:
                print("❌ ID de cuenta es obligatorio")
                return
            
            owner = input("   Nombre del propietario: ").strip()
            if not owner:
                print("❌ Nombre del propietario es obligatorio")
                return
            
            initial_balance_str = input("   Saldo inicial (0 si no especifica): ").strip()
            initial_balance = float(initial_balance_str) if initial_balance_str else 0
            
            if initial_balance < 0:
                print("❌ El saldo inicial no puede ser negativo")
                return
            
            print(f"\n🔄 Creando cuenta {account_id} para {owner}...")
            
            result = self.middleware.create_account(account_id, owner, initial_balance, self.client_id)
            
            if result["success"]:
                print(f"\n✅ {result['message']}")
                print(f"   📋 Cuenta: {account_id}")
                print(f"   👤 Propietario: {owner}")
                print(f"   💰 Saldo inicial: {format_currency(initial_balance)}")
                
                if result.get("replicated_to", 0) > 0:
                    print(f"   🔄 Replicada a {result['replicated_to']} servidores")
                
                # Preguntar si quiere iniciar sesión
                login_now = input("\n   ¿Iniciar sesión en la nueva cuenta? (s/n): ").lower()
                if login_now == 's':
                    self.current_account = account_id
                    self.current_balance = initial_balance
                    self.account_owner = owner
                    print(f"✅ Sesión iniciada en cuenta {account_id}")
            else:
                print(f"\n❌ {result['message']}")
                
        except ValueError:
            print("❌ Saldo inicial debe ser un número válido")
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
    
    def check_balance(self):
        """Ver saldo de cuenta actual"""
        if not self.current_account:
            print("\n❌ Debes iniciar sesión en una cuenta primero")
            print("💡 Pasos:")
            print("   1. Crear cuenta (opción 2) o")
            print("   2. Iniciar sesión (opción 1) con una cuenta existente")
            print("   3. Entonces podrás ver el saldo")
            
            print("\n📋 Cuentas de demostración disponibles:")
            print("   • DEMO001 - Diego (Contraseña: 1234)")
            print("   • DEMO002 - Jorge (Contraseña: 1234)")
            print("   • DEMO003 - Nestor (Contraseña: 1234)")
            print("   • ADMIN - Administrador (Contraseña: admin123)")
            return
        
        print(f"\n🔄 Consultando saldo de cuenta {self.current_account}...")
        
        result = self.middleware.get_balance(self.current_account, self.client_id)
        
        if result["success"]:
            self.current_balance = result["balance"]
            print(f"\n💰 SALDO ACTUAL:")
            print(f"   📋 Cuenta: {self.current_account}")
            print(f"   👤 Titular: {self.account_owner}")
            print(f"   💰 Saldo: {format_currency(self.current_balance)}")
            print(f"   💵 Moneda: {result.get('currency', 'MXN')}")
            print(f"   🖥️  Servidor: {result.get('server', 'Desconocido')}")
        else:
            print(f"\n❌ {result['message']}")
            
            if result.get("locked", False):
                print("💡 La cuenta está siendo usada por otro cliente")
                print("   Intenta más tarde o contacta al administrador")
    
    def make_deposit(self):
        """Realizar depósito"""
        if not self.current_account:
            print("\n❌ Debes iniciar sesión en una cuenta primero")
            print("💡 Usa la opción 1 para iniciar sesión o la opción 2 para crear una cuenta")
            return
        
        print("\n" + "─" * 40)
        print("📥 REALIZAR DEPÓSITO")
        print("─" * 40)
        print(f"   Cuenta: {self.current_account}")
        print(f"   Titular: {self.account_owner}")
        print(f"   Saldo actual: {format_currency(self.current_balance)}")
        print("─" * 40)
        
        try:
            amount_str = input("\n   Monto a depositar: $").strip()
            amount = float(amount_str)
            
            if amount <= 0:
                print("❌ El monto debe ser positivo")
                return
            
            print(f"\n🔄 Depositando {format_currency(amount)} a cuenta {self.current_account}...")
            
            result = self.middleware.deposit(self.current_account, amount, self.client_id)
            
            if result["success"]:
                print(f"\n✅ {result['message']}")
                print(f"   💰 Nuevo saldo: {format_currency(result['account'].get('balance', 0))}")
                
                if result.get("transaction_id"):
                    print(f"   📄 ID de transacción: {result['transaction_id']}")
                
                if result.get("replicated_to", 0) > 0:
                    print(f"   🔄 Replicado a {result['replicated_to']} servidores")
                
                # Actualizar saldo local
                self.current_balance = result['account'].get('balance', self.current_balance + amount)
                
            else:
                print(f"\n❌ {result['message']}")
                
        except ValueError:
            print("❌ Monto debe ser un número válido")
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
    
    def make_withdrawal(self):
        """Realizar retiro"""
        if not self.current_account:
            print("\n❌ Debes iniciar sesión en una cuenta primero")
            print("💡 Usa la opción 1 para iniciar sesión o la opción 2 para crear una cuenta")
            return
        
        print("\n" + "─" * 40)
        print("📤 REALIZAR RETIRO")
        print("─" * 40)
        print(f"   Cuenta: {self.current_account}")
        print(f"   Titular: {self.account_owner}")
        print(f"   Saldo disponible: {format_currency(self.current_balance)}")
        print("─" * 40)
        
        try:
            amount_str = input("\n   Monto a retirar: $").strip()
            amount = float(amount_str)
            
            if amount <= 0:
                print("❌ El monto debe ser positivo")
                return
            
            if amount > self.current_balance:
                print(f"❌ Saldo insuficiente. Saldo actual: {format_currency(self.current_balance)}")
                return
            
            print(f"\n🔄 Retirando {format_currency(amount)} de cuenta {self.current_account}...")
            
            result = self.middleware.withdraw(self.current_account, amount, self.client_id)
            
            if result["success"]:
                print(f"\n✅ {result['message']}")
                print(f"   💰 Nuevo saldo: {format_currency(result['account'].get('balance', 0))}")
                
                if result.get("transaction_id"):
                    print(f"   📄 ID de transacción: {result['transaction_id']}")
                
                if result.get("replicated_to", 0) > 0:
                    print(f"   🔄 Replicado a {result['replicated_to']} servidores")
                
                # Actualizar saldo local
                self.current_balance = result['account'].get('balance', self.current_balance - amount)
                
            else:
                print(f"\n❌ {result['message']}")
                if "Saldo insuficiente" in result.get("message", ""):
                    print(f"   💰 Saldo actual: {format_currency(result.get('current_balance', self.current_balance))}")
                
        except ValueError:
            print("❌ Monto debe ser un número válido")
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
    
    def make_transfer(self):
        """Realizar transferencia"""
        if not self.current_account:
            print("\n❌ Debes iniciar sesión en una cuenta primero")
            print("💡 Usa la opción 1 para iniciar sesión o la opción 2 para crear una cuenta")
            return
        
        print("\n" + "─" * 40)
        print("🔄 TRANSFERIR DINERO")
        print("─" * 40)
        print(f"   Cuenta origen: {self.current_account}")
        print(f"   Titular: {self.account_owner}")
        print(f"   Saldo disponible: {format_currency(self.current_balance)}")
        print("─" * 40)
        
        try:
            to_account = input("\n   Cuenta destino: ").strip().upper()
            
            if not to_account:
                print("❌ Cuenta destino no puede estar vacía")
                return
            
            if to_account == self.current_account:
                print("❌ No puedes transferir a la misma cuenta")
                return
            
            amount_str = input("   Monto a transferir: $").strip()
            amount = float(amount_str)
            
            if amount <= 0:
                print("❌ El monto debe ser positivo")
                return
            
            if amount > self.current_balance:
                print(f"❌ Saldo insuficiente. Saldo actual: {format_currency(self.current_balance)}")
                return
            
            print(f"\n🔄 Transferiendo {format_currency(amount)} a cuenta {to_account}...")
            
            result = self.middleware.transfer(self.current_account, to_account, amount, self.client_id)
            
            if result["success"]:
                print(f"\n✅ {result['message']}")
                
                if result.get("from_account"):
                    print(f"   📤 Cuenta origen: {format_currency(result['from_account'].get('balance', 0))}")
                
                if result.get("to_account"):
                    print(f"   📥 Cuenta destino: {format_currency(result['to_account'].get('balance', 0))}")
                
                if result.get("transaction_ids"):
                    print(f"   📄 IDs de transacción: {result['transaction_ids']}")
                
                if result.get("replicated_to", 0) > 0:
                    print(f"   🔄 Replicado a {result['replicated_to']} servidores")
                
                # Actualizar saldo local
                if result.get("from_account"):
                    self.current_balance = result['from_account'].get('balance', self.current_balance - amount)
                
            else:
                print(f"\n❌ {result['message']}")
                
        except ValueError:
            print("❌ Monto debe ser un número válido")
        except Exception as e:
            print(f"❌ Error inesperado: {e}")
    
    def show_system_status(self):
        """Mostrar estado del sistema"""
        print("\n" + "═" * 60)
        print("📊 ESTADO DEL SISTEMA")
        print("═" * 60)
        
        try:
            # Estado de servidores
            server_status = self.middleware.get_server_status()
            print("\n🖥️  SERVIDORES:")
            
            active_count = 0
            for server_name, status in server_status.items():
                status_icon = "🟢" if status["active"] else "🔴"
                primary_text = " (PRIMARIO)" if status["is_primary"] else ""
                print(f"   {status_icon} {server_name}{primary_text}")
                
                if status["active"]:
                    active_count += 1
            
            print(f"\n   📈 {active_count}/{len(server_status)} servidores activos")
            
            # Sesiones activas
            active_sessions = self.middleware.get_active_sessions()
            print(f"\n🔒 SESIONES ACTIVAS: {len(active_sessions)}")
            
            for account, session_info in active_sessions.items():
                client_id = session_info.get("client_id", "Desconocido")
                time_remaining = int(session_info.get("time_remaining", 0) / 60)
                
                current_indicator = " (TÚ)" if client_id == self.client_id else ""
                print(f"   • Cuenta {account} → Cliente {client_id}{current_indicator}")
                
                if time_remaining > 0:
                    print(f"     ⏰ Expira en: {time_remaining} minutos")
            
            # Información del sistema
            print("\n📋 INFORMACIÓN DEL SISTEMA:")
            print(f"   🆔 Tu ID de cliente: {self.client_id}")
            
            if self.current_account:
                print(f"   👤 Tu cuenta activa: {self.current_account}")
                print(f"   💰 Tu saldo actual: {format_currency(self.current_balance)}")
            
            print(f"   🕒 Hora del sistema: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
        except Exception as e:
            print(f"❌ Error obteniendo estado del sistema: {e}")
        
        print("═" * 60)
    
    def manual_backup(self):
        """Realizar backup manual"""
        print("\n" + "─" * 40)
        print("💾 BACKUP MANUAL")
        print("─" * 40)
        
        print("\n🔄 Iniciando backup manual en todos los servidores...")
        
        results = self.middleware.manual_backup_all()
        
        print("\n📦 RESULTADOS DEL BACKUP:")
        
        success_count = 0
        for server_name, result in results.items():
            if result["success"]:
                print(f"   ✅ {server_name}: {result.get('message', 'Completado')}")
                success_count += 1
            else:
                print(f"   ❌ {server_name}: {result.get('message', 'Error')}")
        
        print(f"\n📊 Resumen: {success_count}/{len(results)} servidores respaldados exitosamente")
        
        if success_count == len(results):
            print("🎉 ¡Todos los servidores respaldados exitosamente!")
        elif success_count > 0:
            print("⚠️ Algunos servidores no pudieron ser respaldados")
        else:
            print("❌ No se pudo realizar backup en ningún servidor")
        
        print("─" * 40)
    
    def show_all_accounts(self):
        """Mostrar todas las cuentas (función administrativa)"""
        print("\n" + "═" * 60)
        print("📋 TODAS LAS CUENTAS DEL SISTEMA")
        print("═" * 60)
        
        result = self.middleware.get_all_accounts_from_primary()
        
        if not result["success"]:
            print(f"❌ {result.get('message', 'Error desconocido')}")
            return
        
        accounts = result.get("accounts", [])
        if not accounts:
            print("📝 No hay cuentas registradas en el sistema")
            return
        
        print(f"📊 Total de cuentas: {len(accounts)}")
        print(f"🖥️  Servidor fuente: {result.get('server', 'Desconocido')}")
        print(f"🕒 Consultado: {result.get('timestamp', datetime.now().isoformat())}")
        print("─" * 60)
        
        for i, account in enumerate(accounts, 1):
            account_id = account.get('account_id', 'N/A')
            owner = account.get('owner', 'N/A')
            balance = account.get('balance', 0)
            status = account.get('status', 'active')
            created = account.get('created_at', 'N/A')
            
            if isinstance(created, datetime):
                created = created.strftime("%Y-%m-%d %H:%M")
            
            print(f"\n📋 CUENTA #{i}:")
            print(f"   📌 ID: {account_id}")
            print(f"   👤 Propietario: {owner}")
            print(f"   💰 Saldo: {format_currency(balance)}")
            print(f"   📅 Creada: {created}")
            print(f"   🟢 Estado: {status}")
            print("   ─" * 20)
        
        print("\n═" * 60)
    
    def run(self):
        """Ejecutar cliente interactivo"""
        print_banner()
        print("\n🏦 Bienvenido al Sistema Bancario Distribuido")
        print("🔄 Conectándose al middleware...")
        
        # Pequeña pausa para mostrar mensaje
        time.sleep(1)
        
        print("✅ Conectado al middleware")
        print(f"🆔 Tu ID de cliente: {self.client_id}")
        print("\n💡 Presiona Enter después de cada operación para continuar")
        input("\nPresiona Enter para comenzar...")
        
        while True:
            try:
                self.show_menu()
                
                choice = input("\n   Selecciona una opción (0-11): ").strip()
                
                if choice == "1":
                    self.login_to_account()
                elif choice == "2":
                    self.create_account()
                elif choice == "3":
                    self.check_balance()
                elif choice == "4":
                    self.make_deposit()
                elif choice == "5":
                    self.make_withdrawal()
                elif choice == "6":
                    self.make_transfer()
                elif choice == "7":
                    self.logout_from_account()
                elif choice == "8":
                    self.show_system_status()
                elif choice == "9":
                    self.manual_backup()
                elif choice == "10":
                    self.show_available_accounts()
                elif choice == "11":
                    self.show_all_accounts()
                elif choice == "0":
                    if self.current_account:
                        self.logout_from_account()
                    print("\n👋 ¡Gracias por usar el sistema bancario distribuido!")
                    print("   Hasta pronto! 🏦")
                    break
                else:
                    print("\n❌ Opción no válida")
                    print("💡 Selecciona un número del 0 al 11")
                
                # Pausa para leer resultado
                input("\n   Presiona Enter para continuar...")
                
            except KeyboardInterrupt:
                print("\n\n👋 Sistema cerrado por el usuario")
                if self.current_account:
                    self.logout_from_account()
                break
            except Exception as e:
                print(f"\n❌ Error inesperado: {e}")
                log(f"Error en cliente: {e}", "ERROR")
                input("\n   Presiona Enter para continuar...")

def main():
    """Función principal del cliente"""
    try:
        print_banner()
        print("\n🔧 Inicializando sistema bancario...")
        
        # Esperar un poco para que el middleware se estabilice
        time.sleep(2)
        
        # Crear e iniciar cliente
        middleware = BankingMiddleware()
        client = BankingClient(middleware)
        client.run()
        
    except KeyboardInterrupt:
        print("\n👋 Cliente terminado por el usuario")
    except Exception as e:
        print(f"\n❌ Error crítico: {e}")
        import traceback
        traceback.print_exc()
        print("\n💡 Posibles soluciones:")
        print("   1. Asegúrate de que MongoDB esté ejecutándose")
        print("   2. Ejecuta primero: python middleware.py")
        print("   3. Verifica que todos los archivos estén en el mismo directorio")

if __name__ == "__main__":
    main()