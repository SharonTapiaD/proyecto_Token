#!/usr/bin/env python3
"""
Middleware SIMPLIFICADO y CORREGIDO
"""

import Pyro5.api
import threading
import time
import sys
import os
from datetime import datetime
from utils import log, print_banner, format_currency
from config import SERVERS, HEARTBEAT_INTERVAL, get_servers

class BankingMiddleware:
    def __init__(self):
        """Inicializar middleware SIMPLIFICADO"""
        print_banner()
        log("🚀 Iniciando Middleware Bancario SIMPLIFICADO...", "INFO")
        
        self.primary_server_index = 0
        self.active_sessions = {}  # Control de concurrencia
        self.server_status = {}    # Estado de servidores
        self.server_proxies = {}   # Proxies para comunicación
        
        # Configuración inicial
        self.check_initial_connectivity()
        self.select_primary_server()
        
        log("✅ Middleware iniciado exitosamente", "SUCCESS")
        self.print_system_status()
    
    def check_initial_connectivity(self):
        """Verificar conectividad inicial de servidores"""
        log("🔍 Verificando conectividad de servidores...", "INFO")
        
        for i, server_config in enumerate(get_servers()):
            server_name = server_config['name']
            try:
                # Crear proxy temporal
                object_id = f"bankserver_{server_name.lower()}"
                uri = f"PYRO:{object_id}@{server_config['host']}:{server_config['port']}"
                temp_proxy = Pyro5.api.Proxy(uri)
                temp_proxy._pyroTimeout = 3
                
                # Intentar ping
                response = temp_proxy.ping()
                
                if response.get("success", False):
                    self.server_status[i] = True
                    self.server_proxies[i] = temp_proxy
                    log(f"  ✅ {server_name} disponible", "SUCCESS")
                else:
                    self.server_status[i] = False
                    log(f"  ❌ {server_name} error", "WARNING")
                    
            except Exception as e:
                self.server_status[i] = False
                log(f"  ❌ {server_name} no disponible: {e}", "ERROR")
    
    def select_primary_server(self):
        """Seleccionar servidor primario"""
        for i, server_config in enumerate(get_servers()):
            if self.server_status.get(i, False):
                self.primary_server_index = i
                log(f"🎯 Servidor primario: {server_config['name']}", "SUCCESS")
                return
        
        log("⚠️ No hay servidores disponibles", "ERROR")
        self.primary_server_index = -1
    
    def get_available_server(self):
        """Obtener servidor disponible"""
        # Primero intentar primario
        if self.primary_server_index >= 0 and self.server_status.get(self.primary_server_index, False):
            try:
                proxy = self.server_proxies.get(self.primary_server_index)
                if proxy:
                    return proxy, self.primary_server_index
            except:
                self.server_status[self.primary_server_index] = False
        
        # Buscar alternativo
        for i, server_config in enumerate(get_servers()):
            if i != self.primary_server_index and self.server_status.get(i, False):
                try:
                    if i not in self.server_proxies:
                        object_id = f"bankserver_{server_config['name'].lower()}"
                        uri = f"PYRO:{object_id}@{server_config['host']}:{server_config['port']}"
                        proxy = Pyro5.api.Proxy(uri)
                        proxy._pyroTimeout = 5
                        self.server_proxies[i] = proxy
                    
                    return self.server_proxies[i], i
                except:
                    self.server_status[i] = False
        
        return None, -1
    
    def login(self, account_id, client_id, password=None):
        """Iniciar sesión CON VALIDACIÓN DE CONTRASEÑA CORREGIDA"""
        log(f"🔑 Login: {client_id} → {account_id}", "INFO")
        
        # Verificar si cuenta está en uso
        if account_id in self.active_sessions:
            current_client = self.active_sessions[account_id]
            return {
                "success": False, 
                "message": f"Cuenta en uso por {current_client}"
            }
        
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            # Si no se proporcionó contraseña, usar predeterminada
            if password is None or password == "":
                password = "1234"
            
            log(f"🔐 Validando contraseña para {account_id}...", "INFO")
            
            # Usar el método get_account_info para obtener información completa de la cuenta
            account_info = server.get_account_info(account_id)
            
            if not account_info["success"]:
                # Si el método get_account_info no existe, usar el método alternativo
                log(f"⚠️ Método get_account_info no disponible, usando método alternativo", "WARNING")
                return self.login_fallback(server, account_id, client_id, password)
            
            # Verificar contraseña
            stored_password = account_info.get("password", "")
            
            if stored_password != password:
                log(f"❌ Contraseña incorrecta para {account_id}", "WARNING")
                return {"success": False, "message": "Contraseña incorrecta"}
            
            # Registrar sesión
            self.active_sessions[account_id] = client_id
            
            log(f"✅ Login exitoso: {account_id}", "SUCCESS")
            
            return {
                "success": True, 
                "message": f"Conectado a {account_id}",
                "account_id": account_id,
                "client_id": client_id,
                "balance": account_info.get("balance", 0),
                "owner": account_info.get("owner", "N/A"),
                "server": account_info.get("server", "N/A")
            }
            
        except Exception as e:
            log(f"❌ Error en login: {e}", "ERROR")
            return {"success": False, "message": f"Error: {e}"}
    
    def login_fallback(self, server, account_id, client_id, password):
        """Método alternativo para login si get_account_info no está disponible"""
        try:
            # Obtener todas las cuentas y buscar la específica
            all_accounts_result = server.get_all_accounts()
            
            if not all_accounts_result["success"]:
                return {"success": False, "message": "Error accediendo al servidor"}
            
            # Buscar la cuenta específica
            account_found = None
            for account in all_accounts_result.get("accounts", []):
                if account.get("account_id") == account_id:
                    account_found = account
                    break
            
            if not account_found:
                return {"success": False, "message": "Cuenta no encontrada"}
            
            # Verificar contraseña
            stored_password = account_found.get("password", "")
            
            if stored_password != password:
                log(f"❌ Contraseña incorrecta para {account_id}", "WARNING")
                return {"success": False, "message": "Contraseña incorrecta"}
            
            # Registrar sesión
            self.active_sessions[account_id] = client_id
            
            log(f"✅ Login exitoso (fallback): {account_id}", "SUCCESS")
            
            return {
                "success": True, 
                "message": f"Conectado a {account_id}",
                "account_id": account_id,
                "client_id": client_id,
                "balance": account_found.get("balance", 0),
                "owner": account_found.get("owner", "N/A"),
                "server": all_accounts_result.get("server", "N/A")
            }
            
        except Exception as e:
            log(f"❌ Error en login fallback: {e}", "ERROR")
            return {"success": False, "message": f"Error: {e}"}
    
    def logout(self, account_id, client_id):
        """Cerrar sesión"""
        if account_id in self.active_sessions:
            if self.active_sessions[account_id] == client_id:
                del self.active_sessions[account_id]
                log(f"✅ Logout: {account_id}", "SUCCESS")
                return {"success": True, "message": "Sesión cerrada"}
            else:
                return {"success": False, "message": "No tienes permisos"}
        else:
            return {"success": True, "message": "No había sesión"}
    
    def get_balance(self, account_id, client_id):
        """Obtener saldo"""
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            return server.get_balance(account_id)
        except Exception as e:
            return {"success": False, "message": f"Error: {e}"}
    
    def deposit(self, account_id, amount, client_id):
        """Realizar depósito SIMPLIFICADO"""
        log(f"💰 Depósito: ${amount} a {account_id}", "INFO")
        
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            result = server.deposit(account_id, amount)
            
            if result["success"]:
                log(f"✅ Depósito exitoso: ${amount} a {account_id}", "SUCCESS")
                # REPLICAR a otros servidores para PERSISTENCIA
                if "account" in result:
                    self.replicate_to_all_servers(result["account"], exclude_server=server_idx)
            
            return result
            
        except Exception as e:
            log(f"❌ Error en depósito: {e}", "ERROR")
            return {"success": False, "message": f"Error: {e}"}
    
    def withdraw(self, account_id, amount, client_id):
        """Realizar retiro SIMPLIFICADO"""
        log(f"💸 Retiro: ${amount} de {account_id}", "INFO")
        
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            result = server.withdraw(account_id, amount)
            
            if result["success"]:
                log(f"✅ Retiro exitoso: ${amount} de {account_id}", "SUCCESS")
                # REPLICAR para PERSISTENCIA
                if "account" in result:
                    self.replicate_to_all_servers(result["account"], exclude_server=server_idx)
            
            return result
            
        except Exception as e:
            log(f"❌ Error en retiro: {e}", "ERROR")
            return {"success": False, "message": f"Error: {e}"}
    
    def transfer(self, from_account, to_account, amount, client_id):
        """TRANSFERENCIA SIMPLIFICADA pero FUNCIONAL"""
        log(f"🔄 Transferencia: ${amount} de {from_account} a {to_account}", "INFO")
        
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            # 1. Verificar saldo en cuenta origen
            balance_check = server.get_balance(from_account)
            if not balance_check["success"]:
                return {"success": False, "message": "Cuenta origen no encontrada"}
            
            if balance_check["balance"] < amount:
                return {
                    "success": False, 
                    "message": f"Saldo insuficiente: ${balance_check['balance']}"
                }
            
            # 2. Verificar cuenta destino existe
            to_balance_check = server.get_balance(to_account)
            if not to_balance_check["success"]:
                return {"success": False, "message": "Cuenta destino no encontrada"}
            
            # 3. Realizar transferencia
            result = server.transfer(from_account, to_account, amount)
            
            if result["success"]:
                log(f"✅ Transferencia exitosa!", "SUCCESS")
                log(f"   De {from_account}: ${result.get('from_account', {}).get('balance', 0)}", "INFO")
                log(f"   Para {to_account}: ${result.get('to_account', {}).get('balance', 0)}", "INFO")
                
                # 4. REPLICAR AMBAS CUENTAS para PERSISTENCIA
                if "from_account" in result:
                    self.replicate_to_all_servers(result["from_account"], exclude_server=server_idx)
                if "to_account" in result:
                    self.replicate_to_all_servers(result["to_account"], exclude_server=server_idx)
                
                # 5. VERIFICAR EN MONGODB DIRECTAMENTE
                self.verify_in_mongodb(from_account, to_account, amount)
            
            return result
            
        except Exception as e:
            log(f"❌ Error en transferencia: {e}", "ERROR")
            import traceback
            traceback.print_exc()
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def replicate_to_all_servers(self, account_data, exclude_server=None):
        """Replicación SIMPLIFICADA pero EFECTIVA"""
        replicated = 0
        account_id = account_data.get('account_id', '')
        
        for i, server_config in enumerate(get_servers()):
            if i == exclude_server or not self.server_status.get(i, False):
                continue
                
            try:
                if i not in self.server_proxies:
                    object_id = f"bankserver_{server_config['name'].lower()}"
                    uri = f"PYRO:{object_id}@{server_config['host']}:{server_config['port']}"
                    proxy = Pyro5.api.Proxy(uri)
                    proxy._pyroTimeout = 3
                    self.server_proxies[i] = proxy
                
                proxy = self.server_proxies[i]
                result = proxy.force_replicate_account(account_data)
                
                if result.get("success", False):
                    replicated += 1
                    
            except Exception as e:
                log(f"⚠️ Error replicando a {server_config['name']}: {e}", "WARNING")
        
        log(f"🔄 Replicado a {replicated} servidores", "INFO")
        return replicated
    
    def verify_in_mongodb(self, from_account, to_account, amount):
        """Verificar directamente en MongoDB"""
        try:
            import pymongo
            from config import MONGO_HOST, MONGO_PORT
            
            client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
            
            print("\n" + "="*60)
            print("🔍 VERIFICANDO EN MONGODB DIRECTAMENTE")
            print("="*60)
            
            for server_config in get_servers():
                db = client[server_config['db_name']]
                
                acc1 = db.accounts.find_one({"account_id": from_account})
                acc2 = db.accounts.find_one({"account_id": to_account})
                
                if acc1 and acc2:
                    print(f"📊 {server_config['name']}:")
                    print(f"   {from_account}: ${acc1.get('balance', 0)}")
                    print(f"   {to_account}: ${acc2.get('balance', 0)}")
                else:
                    print(f"⚠️ {server_config['name']}: No se encontraron ambas cuentas")
            
            client.close()
            print("="*60)
            
        except Exception as e:
            print(f"❌ Error verificando MongoDB: {e}")
    
    def create_account(self, account_id, owner, initial_balance=0, client_id="system"):
        """Crear cuenta SIMPLIFICADO"""
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            result = server.create_account(account_id, owner, initial_balance)
            
            if result["success"] and "account" in result:
                # Replicar a todos
                self.replicate_to_all_servers(result["account"], exclude_server=server_idx)
            
            return result
            
        except Exception as e:
            return {"success": False, "message": f"Error: {e}"}
    
    def get_all_accounts_from_primary(self):
        """Obtener todas las cuentas"""
        server, server_idx = self.get_available_server()
        if server is None:
            return {"success": False, "message": "No hay servidores"}
        
        try:
            return server.get_all_accounts()
        except Exception as e:
            return {"success": False, "message": f"Error: {e}"}
    
    def get_server_status(self):
        """Estado de servidores"""
        status = {}
        for i, server_config in enumerate(get_servers()):
            status[server_config['name']] = {
                "active": self.server_status.get(i, False),
                "is_primary": i == self.primary_server_index
            }
        return status
    
    def get_active_sessions(self):
        """Sesiones activas"""
        return self.active_sessions.copy()
    
    def print_system_status(self):
        """Mostrar estado"""
        print("\n" + "="*60)
        print("📊 ESTADO DEL SISTEMA")
        print("="*60)
        
        status = self.get_server_status()
        for name, info in status.items():
            icon = "🟢" if info["active"] else "🔴"
            primary = " (PRIMARIO)" if info["is_primary"] else ""
            print(f"{icon} {name}{primary}")
        
        print(f"\n🔒 Sesiones activas: {len(self.active_sessions)}")
        for account, client in self.active_sessions.items():
            print(f"   • {account} → {client}")
        
        print("="*60)

def main():
    """Función principal"""
    try:
        middleware = BankingMiddleware()
        
        # Mantener ejecución
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            log("Middleware detenido", "INFO")
            
    except Exception as e:
        log(f"❌ Error crítico: {e}", "ERROR")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()