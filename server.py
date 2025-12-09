#!/usr/bin/env python3
"""
Servidor bancario individual - Parte del sistema distribuido
Cada servidor maneja una base de datos MongoDB independiente
VERSION CORREGIDA - TRANSFERENCIAS FUNCIONALES
"""

import Pyro5.api
import pymongo
import threading
import schedule
import time
import os
import sys
import shutil
import json
from datetime import datetime
from bson import json_util, ObjectId

# Importar utilidades y configuración
from utils import log, create_backup_dir
from config import MONGO_HOST, MONGO_PORT, get_servers

@Pyro5.api.expose
class BankServer:
    def __init__(self, server_config):
        """Inicializar servidor bancario"""
        self.name = server_config["name"]
        self.host = server_config["host"]
        self.port = server_config["port"]
        self.db_name = server_config["db_name"]
        
        log(f"🚀 Iniciando {self.name} en {self.host}:{self.port}", "INFO")
        
        # Conectar a MongoDB
        try:
            self.client = pymongo.MongoClient(
                MONGO_HOST, 
                MONGO_PORT,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=10000
            )
            
            # Verificar conexión
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            self.accounts = self.db.accounts
            self.transactions = self.db.transactions
            
            log(f"✅ {self.name} conectado a MongoDB - Base de datos: {self.db_name}", "SUCCESS")
            
            # Inicializar colecciones si no existen
            self.initialize_collections()
            
        except Exception as e:
            log(f"❌ Error conectando a MongoDB: {e}", "ERROR")
            sys.exit(1)
        
        # Inicializar backup automático
        self.setup_backup_scheduler()
        
        log(f"✅ {self.name} iniciado exitosamente en {self.host}:{self.port}", "SUCCESS")
    
    def initialize_collections(self):
        """Inicializar colecciones y crear índices si no existen"""
        try:
            # Crear colección de cuentas si no existe
            if 'accounts' not in self.db.list_collection_names():
                self.accounts = self.db.create_collection('accounts')
                log(f"📁 Colección 'accounts' creada en {self.name}", "INFO")
            
            # Crear índices para cuentas
            self.accounts.create_index("account_id", unique=True)
            self.accounts.create_index("user_id")
            self.accounts.create_index("version")
            self.accounts.create_index("owner")
            self.accounts.create_index("created_at")
            self.accounts.create_index("last_modified")
            self.accounts.create_index("status")
            
            # Crear colección de transacciones si no existe
            if 'transactions' not in self.db.list_collection_names():
                self.transactions = self.db.create_collection('transactions')
                log(f"📁 Colección 'transactions' creada en {self.name}", "INFO")
            
            # Crear índices para transacciones
            self.transactions.create_index("transaction_id", unique=True)
            self.transactions.create_index("account_id")
            self.transactions.create_index("timestamp")
            self.transactions.create_index("type")
            self.transactions.create_index([("account_id", pymongo.ASCENDING), ("timestamp", pymongo.DESCENDING)])
            
            log(f"✅ Índices creados en {self.name}", "SUCCESS")
            
        except Exception as e:
            log(f"⚠️ Error inicializando colecciones en {self.name}: {e}", "WARNING")
    
    def ping(self):
        """Método para heartbeat - verifica que el servidor esté activo"""
        try:
            # Verificar conexión a MongoDB
            self.client.admin.command('ping')
            accounts_count = self.accounts.count_documents({})
            
            # Información detallada de algunas cuentas para debugging
            sample_accounts = list(self.accounts.find({}, {"account_id": 1, "balance": 1}).limit(3))
            sample_info = ", ".join([f"{acc['account_id']}:${acc['balance']:.2f}" for acc in sample_accounts])
            
            return {
                "success": True,
                "message": f"{self.name} está activo",
                "timestamp": datetime.now().isoformat(),
                "database": self.db_name,
                "accounts_count": accounts_count,
                "sample_accounts": sample_info,
                "status": "online"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error en {self.name}: {str(e)}",
                "timestamp": datetime.now().isoformat(),
                "status": "offline"
            }
    
    def get_peer_servers(self):
        """Obtener lista de servidores pares para sincronización"""
        try:
            from config import get_servers
            servers_config = get_servers()
            peers = []
            
            for server_config in servers_config:
                if server_config['name'] != self.name:
                    try:
                        object_id = f"bankserver_{server_config['name'].lower()}"
                        uri = f"PYRO:{object_id}@{server_config['host']}:{server_config['port']}"
                        proxy = Pyro5.api.Proxy(uri)
                        proxy._pyroTimeout = 3
                        
                        # Verificar si el servidor responde
                        proxy.ping()
                        peers.append((proxy, server_config['name']))
                        
                    except Exception as e:
                        log(f"⚠️ No se pudo conectar a {server_config['name']}: {e}", "WARNING")
            
            return peers
            
        except Exception as e:
            log(f"❌ Error obteniendo servidores pares: {e}", "ERROR")
            return []
    
    # ==================== NUEVO MÉTODO PARA VALIDACIÓN DE LOGIN ====================
    
    def get_account_info(self, account_id):
        """Obtener información completa de cuenta (incluye contraseña) para validación de login"""
        try:
            account = self.accounts.find_one({"account_id": account_id})
            
            if not account:
                log(f"❌ {self.name}: Cuenta {account_id} no encontrada", "WARNING")
                return {"success": False, "message": "Cuenta no encontrada"}
            
            # Convertir a diccionario y limpiar _id
            account_data = dict(account)
            account_data.pop('_id', None)
            
            log(f"ℹ️ {self.name}: Información obtenida para cuenta {account_id}", "INFO")
            
            return {
                "success": True,
                "account_id": account_id,
                "owner": account_data.get("owner", ""),
                "balance": account_data.get("balance", 0),
                "password": account_data.get("password", ""),
                "version": account_data.get("version", 0),
                "status": account_data.get("status", "active"),
                "server": self.name,
                "created_at": account_data.get("created_at", ""),
                "last_modified": account_data.get("last_modified", "")
            }
            
        except Exception as e:
            log(f"❌ {self.name}: Error obteniendo info de {account_id}: {e}", "ERROR")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # ==================== OPERACIONES BANCARIAS ====================
    
    def create_account(self, account_id, owner, initial_balance=0, user_id=None, password=None):
        """Crear nueva cuenta bancaria con replicación"""
        try:
            log(f"📝 {self.name}: Intentando crear cuenta: {account_id} para {owner}", "INFO")
            
            # Verificar si la cuenta ya existe
            existing_account = self.accounts.find_one({"account_id": account_id})
            if existing_account:
                log(f"⚠️ {self.name}: La cuenta {account_id} ya existe", "WARNING")
                return {
                    "success": False, 
                    "message": f"La cuenta {account_id} ya existe",
                    "account": existing_account
                }
            
            # Crear nueva cuenta
            account_data = {
                "account_id": account_id,
                "owner": owner,
                "balance": float(initial_balance),
                "created_at": datetime.now(),
                "last_modified": datetime.now(),
                "version": 1,
                "status": "active",
                "user_id": user_id or f"user_{account_id.lower()}",
                "password": password or "1234"  # En producción esto debería estar hasheado
            }
            
            # Insertar en la base de datos
            result = self.accounts.insert_one(account_data)
            
            if result.inserted_id:
                log(f"✅ {self.name}: Cuenta creada: {account_id} para {owner} con saldo ${initial_balance:,.2f}", "SUCCESS")
                
                # Registrar transacción inicial
                self.record_transaction(
                    account_id=account_id,
                    transaction_type="ACCOUNT_CREATION",
                    amount=initial_balance,
                    description=f"Creación de cuenta para {owner}",
                    balance_after=initial_balance
                )
                
                # Intentar replicación a otros servidores
                replication_result = self.replicate_to_peers(account_data)
                
                return {
                    "success": True, 
                    "message": f"Cuenta {account_id} creada exitosamente",
                    "account": account_data,
                    "replicated_to": replication_result.get("success_count", 0),
                    "server": self.name
                }
            else:
                log(f"❌ {self.name}: Error insertando cuenta en la base de datos", "ERROR")
                return {"success": False, "message": "Error insertando cuenta en la base de datos"}
            
        except pymongo.errors.DuplicateKeyError:
            log(f"❌ {self.name}: La cuenta {account_id} ya existe (DuplicateKeyError)", "ERROR")
            return {"success": False, "message": f"La cuenta {account_id} ya existe"}
        except Exception as e:
            log(f"❌ {self.name}: Error creando cuenta {account_id}: {e}", "ERROR")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def get_balance(self, account_id):
        """Obtener saldo de cuenta"""
        try:
            account = self.accounts.find_one({"account_id": account_id})
            
            if not account:
                log(f"⚠️ {self.name}: Cuenta {account_id} no encontrada", "WARNING")
                return {"success": False, "message": "Cuenta no encontrada"}
            
            log(f"💰 {self.name}: Saldo obtenido para {account_id}: ${account['balance']:.2f}", "INFO")
            
            return {
                "success": True, 
                "balance": account["balance"],
                "account_id": account_id,
                "owner": account.get("owner", "N/A"),
                "currency": "MXN",
                "server": self.name,
                "version": account.get("version", 0)
            }
            
        except Exception as e:
            log(f"❌ {self.name}: Error obteniendo saldo de {account_id}: {e}", "ERROR")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def deposit(self, account_id, amount):
        """Realizar depósito con control de versiones"""
        try:
            if amount <= 0:
                log(f"⚠️ {self.name}: Intento de depósito inválido para {account_id} - monto: ${amount}", "WARNING")
                return {"success": False, "message": "El monto debe ser positivo"}
            
            # Buscar cuenta
            account = self.accounts.find_one({"account_id": account_id})
            if not account:
                log(f"⚠️ {self.name}: Cuenta {account_id} no encontrada para depósito", "WARNING")
                return {"success": False, "message": "Cuenta no encontrada"}
            
            log(f"💰 {self.name}: Iniciando depósito de ${amount:,.2f} a cuenta {account_id}", "INFO")
            
            # Obtener versión actual
            current_version = account.get("version", 0)
            old_balance = account["balance"]
            
            # Realizar depósito con operación atómica
            result = self.accounts.update_one(
                {"account_id": account_id, "version": current_version},
                {
                    "$inc": {"balance": amount, "version": 1},
                    "$set": {"last_modified": datetime.now()}
                }
            )
            
            if result.modified_count == 0:
                # Posible conflicto de versión, reintentar
                log(f"🔄 {self.name}: Conflicto de versión en depósito a {account_id}, reintentando...", "WARNING")
                return self.deposit(account_id, amount)
            
            # Obtener cuenta actualizada
            updated_account = self.accounts.find_one({"account_id": account_id})
            new_balance = updated_account["balance"]
            new_version = updated_account["version"]
            
            log(f"✅ {self.name}: Depósito completado: ${amount:,.2f} a cuenta {account_id}", "SUCCESS")
            log(f"   📊 Saldo anterior: ${old_balance:,.2f} → Nuevo saldo: ${new_balance:,.2f}", "INFO")
            
            # Registrar transacción
            transaction_id = self.record_transaction(
                account_id=account_id,
                transaction_type="DEPOSIT",
                amount=amount,
                description=f"Depósito en efectivo",
                balance_after=new_balance
            )
            
            # Replicar a otros servidores
            replication_result = self.replicate_to_peers(updated_account)
            
            return {
                "success": True, 
                "message": f"Depósito exitoso. Nuevo saldo: ${new_balance:,.2f}",
                "account": updated_account,
                "transaction_id": transaction_id,
                "replicated_to": replication_result.get("success_count", 0),
                "server": self.name,
                "old_balance": old_balance,
                "new_balance": new_balance
            }
            
        except Exception as e:
            log(f"❌ {self.name}: Error en depósito a {account_id}: {e}", "ERROR")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def withdraw(self, account_id, amount):
        """Realizar retiro con control de versiones y verificación de saldo"""
        try:
            if amount <= 0:
                log(f"⚠️ {self.name}: Intento de retiro inválido para {account_id} - monto: ${amount}", "WARNING")
                return {"success": False, "message": "El monto debe ser positivo"}
            
            # Buscar cuenta
            account = self.accounts.find_one({"account_id": account_id})
            if not account:
                log(f"⚠️ {self.name}: Cuenta {account_id} no encontrada para retiro", "WARNING")
                return {"success": False, "message": "Cuenta no encontrada"}
            
            # Verificar saldo suficiente
            if account["balance"] < amount:
                log(f"❌ {self.name}: Saldo insuficiente en cuenta {account_id}", "WARNING")
                log(f"   💰 Saldo actual: ${account['balance']:,.2f}, Monto solicitado: ${amount:,.2f}", "INFO")
                return {
                    "success": False, 
                    "message": f"Saldo insuficiente. Saldo actual: ${account['balance']:,.2f}",
                    "current_balance": account["balance"]
                }
            
            log(f"💸 {self.name}: Iniciando retiro de ${amount:,.2f} de cuenta {account_id}", "INFO")
            
            # Obtener versión actual
            current_version = account.get("version", 0)
            old_balance = account["balance"]
            
            # Realizar retiro con operación atómica
            result = self.accounts.update_one(
                {"account_id": account_id, "version": current_version, "balance": {"$gte": amount}},
                {
                    "$inc": {"balance": -amount, "version": 1},
                    "$set": {"last_modified": datetime.now()}
                }
            )
            
            if result.modified_count == 0:
                # Posible conflicto de versión o saldo insuficiente
                log(f"🔄 {self.name}: Conflicto en retiro de {account_id}, reintentando...", "WARNING")
                return self.withdraw(account_id, amount)
            
            # Obtener cuenta actualizada
            updated_account = self.accounts.find_one({"account_id": account_id})
            new_balance = updated_account["balance"]
            
            log(f"✅ {self.name}: Retiro completado: ${amount:,.2f} de cuenta {account_id}", "SUCCESS")
            log(f"   📊 Saldo anterior: ${old_balance:,.2f} → Nuevo saldo: ${new_balance:,.2f}", "INFO")
            
            # Registrar transacción
            transaction_id = self.record_transaction(
                account_id=account_id,
                transaction_type="WITHDRAWAL",
                amount=amount,
                description=f"Retiro en efectivo",
                balance_after=new_balance
            )
            
            # Replicar a otros servidores
            replication_result = self.replicate_to_peers(updated_account)
            
            return {
                "success": True, 
                "message": f"Retiro exitoso. Nuevo saldo: ${new_balance:,.2f}",
                "account": updated_account,
                "transaction_id": transaction_id,
                "replicated_to": replication_result.get("success_count", 0),
                "server": self.name,
                "old_balance": old_balance,
                "new_balance": new_balance
            }
            
        except Exception as e:
            log(f"❌ {self.name}: Error en retiro de {account_id}: {e}", "ERROR")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def transfer(self, from_account, to_account, amount):
        """Transferir entre cuentas SIN TRANSACCIONES - Compatible con MongoDB standalone"""
        try:
            if amount <= 0:
                log(f"⚠️ {self.name}: Intento de transferencia inválida - monto: ${amount}", "WARNING")
                return {"success": False, "message": "El monto debe ser positivo"}
            
            if from_account == to_account:
                log(f"⚠️ {self.name}: Intento de transferencia a misma cuenta: {from_account}", "WARNING")
                return {"success": False, "message": "No puedes transferir a la misma cuenta"}
            
            log(f"🔄 {self.name}: INICIANDO TRANSFERENCIA: ${amount:,.2f} de {from_account} a {to_account}", "INFO")
            
            # Verificar cuenta origen
            from_acc = self.accounts.find_one({"account_id": from_account})
            if not from_acc:
                log(f"❌ {self.name}: Cuenta origen {from_account} no encontrada", "ERROR")
                return {"success": False, "message": "Cuenta origen no encontrada"}
            
            # Verificar cuenta destino
            to_acc = self.accounts.find_one({"account_id": to_account})
            if not to_acc:
                log(f"❌ {self.name}: Cuenta destino {to_account} no encontrada", "ERROR")
                return {"success": False, "message": "Cuenta destino no encontrada"}
            
            # Verificar saldo suficiente en origen
            if from_acc["balance"] < amount:
                log(f"❌ {self.name}: Saldo insuficiente en cuenta origen", "ERROR")
                log(f"   💰 {from_account}: ${from_acc['balance']:,.2f}, Monto: ${amount:,.2f}", "INFO")
                return {
                    "success": False, 
                    "message": f"Saldo insuficiente en cuenta origen. Saldo: ${from_acc['balance']:,.2f}"
                }
            
            # Obtener versiones
            from_version = from_acc.get("version", 0)
            to_version = to_acc.get("version", 0)
            
            from_old_balance = from_acc["balance"]
            to_old_balance = to_acc["balance"]
            
            log(f"   📊 Saldos actuales:", "INFO")
            log(f"      {from_account}: ${from_old_balance:,.2f} (v{from_version})", "INFO")
            log(f"      {to_account}: ${to_old_balance:,.2f} (v{to_version})", "INFO")
            
            # ============================================================
            # TRANSFERENCIA SIN TRANSACCIONES - OPERACIONES SECUENCIALES
            # ============================================================
            
            # Paso 1: Debitar cuenta origen
            debit_result = self.accounts.update_one(
                {
                    "account_id": from_account,
                    "version": from_version,
                    "balance": {"$gte": amount}
                },
                {
                    "$inc": {"balance": -amount, "version": 1},
                    "$set": {"last_modified": datetime.now()}
                }
            )
            
            if debit_result.modified_count == 0:
                log(f"❌ {self.name}: Error debitando cuenta origen {from_account}", "ERROR")
                return {"success": False, "message": "Error debitando cuenta origen (conflicto de versión o saldo)"}
            
            # Paso 2: Acreditar cuenta destino
            credit_result = self.accounts.update_one(
                {
                    "account_id": to_account,
                    "version": to_version
                },
                {
                    "$inc": {"balance": amount, "version": 1},
                    "$set": {"last_modified": datetime.now()}
                }
            )
            
            if credit_result.modified_count == 0:
                # Si falla el crédito, REVERTIR el débito
                log(f"❌ {self.name}: Error acreditando cuenta destino, REVIRTIENDO débito...", "ERROR")
                
                # Revertir débito
                self.accounts.update_one(
                    {"account_id": from_account},
                    {
                        "$inc": {"balance": amount, "version": 1},
                        "$set": {"last_modified": datetime.now()}
                    }
                )
                
                return {"success": False, "message": "Error acreditando cuenta destino - Operación revertida"}
            
            # Obtener cuentas actualizadas
            from_acc_updated = self.accounts.find_one({"account_id": from_account})
            to_acc_updated = self.accounts.find_one({"account_id": to_account})
            
            from_new_balance = from_acc_updated["balance"]
            to_new_balance = to_acc_updated["balance"]
            
            log(f"✅ {self.name}: TRANSFERENCIA COMPLETADA EXITOSAMENTE!", "SUCCESS")
            log(f"   📤 {from_account}: ${from_old_balance:,.2f} → ${from_new_balance:,.2f}", "INFO")
            log(f"   📥 {to_account}: ${to_old_balance:,.2f} → ${to_new_balance:,.2f}", "INFO")
            log(f"   💰 Monto transferido: ${amount:,.2f}", "INFO")
            
            # Registrar transacciones
            trans_id_from = self.record_transaction(
                account_id=from_account,
                transaction_type="TRANSFER_OUT",
                amount=amount,
                description=f"Transferencia a {to_account}",
                balance_after=from_new_balance,
                related_account=to_account
            )
            
            trans_id_to = self.record_transaction(
                account_id=to_account,
                transaction_type="TRANSFER_IN",
                amount=amount,
                description=f"Transferencia de {from_account}",
                balance_after=to_new_balance,
                related_account=from_account
            )
            
            # Replicar ambas cuentas CON VERSIÓN ACTUALIZADA
            replication_from = self.replicate_to_peers(from_acc_updated)
            replication_to = self.replicate_to_peers(to_acc_updated)
            
            return {
                "success": True, 
                "message": f"Transferencia exitosa de ${amount:,.2f} a {to_account}",
                "from_account": from_acc_updated,
                "to_account": to_acc_updated,
                "transaction_ids": {"from": trans_id_from, "to": trans_id_to},
                "replicated_to": min(replication_from.get("success_count", 0), replication_to.get("success_count", 0)),
                "server": self.name,
                "old_balances": {
                    "from": from_old_balance,
                    "to": to_old_balance
                },
                "new_balances": {
                    "from": from_new_balance,
                    "to": to_new_balance
                }
            }
            
        except Exception as e:
            log(f"❌ {self.name}: ERROR en transferencia {from_account}→{to_account}: {e}", "ERROR")
            import traceback
            traceback.print_exc()
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # ==================== REPLICACIÓN CORREGIDA ====================
    
    def replicate_to_peers(self, account_data):
        """Replicar datos de cuenta a todos los servidores pares"""
        try:
            peers = self.get_peer_servers()
            success_count = 0
            failed_count = 0
            
            account_id = account_data.get('account_id', 'Desconocida')
            balance = account_data.get('balance', 0)
            version = account_data.get('version', 1)
            
            log(f"🔄 {self.name}: Replicando cuenta {account_id} (${balance:.2f}, v{version}) a {len(peers)} peers...", "INFO")
            
            for peer_proxy, peer_name in peers:
                try:
                    peer_proxy._pyroTimeout = 5
                    result = peer_proxy.force_replicate_account(account_data)
                    
                    if result.get("success", False):
                        success_count += 1
                        log(f"   ✅ {self.name}: Replicado a {peer_name}: {account_id}", "SUCCESS")
                    else:
                        failed_count += 1
                        log(f"   ⚠️ {self.name}: Error replicando a {peer_name}: {result.get('message', 'Unknown')}", "WARNING")
                        
                except Exception as e:
                    failed_count += 1
                    log(f"   ❌ {self.name}: Error conectando a {peer_name}: {e}", "WARNING")
            
            log(f"📊 {self.name}: Replicación completada - Éxitos: {success_count}, Fallos: {failed_count}", "INFO")
            
            return {
                "success": success_count > 0,
                "success_count": success_count,
                "failed_count": failed_count,
                "total_peers": len(peers)
            }
            
        except Exception as e:
            log(f"❌ {self.name}: Error en replicación: {e}", "ERROR")
            return {"success": False, "error": str(e)}
    
    def force_replicate_account(self, account_data):
        """Replicación forzada - VERSIÓN CORREGIDA - SIEMPRE ACTUALIZA SI HAY DIFERENCIA"""
        try:
            account_id = account_data.get("account_id")
            if not account_id:
                log(f"❌ {self.name}: Datos de cuenta inválidos en replicación", "ERROR")
                return {"success": False, "message": "Datos de cuenta inválidos"}
            
            balance = account_data.get("balance", 0)
            version = account_data.get("version", 1)
            
            # Buscar cuenta existente
            existing = self.accounts.find_one({"account_id": account_id})
            
            if existing:
                # Obtener información de versiones
                existing_version = existing.get("version", 0)
                new_version = account_data.get("version", 0)
                existing_balance = existing.get("balance", 0)
                
                # SIEMPRE actualizar si los datos son más nuevos O si hay diferencia de saldo
                needs_update = False
                
                # Comparar balances con tolerancia de 0.01 (1 centavo)
                if abs(balance - existing_balance) > 0.01:
                    needs_update = True
                    log(f"   📊 Balance diferente detectado: ${existing_balance:,.2f} → ${balance:,.2f}", "INFO")
                
                # Comparar versión
                if new_version > existing_version:
                    needs_update = True
                    log(f"   🔄 Versión más nueva detectada: v{existing_version} → v{new_version}", "INFO")
                
                # También actualizar si la versión es igual pero los datos difieren
                if new_version == existing_version and abs(balance - existing_balance) > 0.01:
                    needs_update = True
                    log(f"   ⚠️ Misma versión pero diferente balance, actualizando...", "WARNING")
                
                if needs_update:
                    # Asegurar que account_data tenga todos los campos necesarios
                    account_data_to_save = account_data.copy()
                    
                    # Asegurar fechas
                    if 'last_modified' not in account_data_to_save:
                        account_data_to_save['last_modified'] = datetime.now()
                    
                    try:
                        # Reemplazar la cuenta completa
                        result = self.accounts.replace_one(
                            {"account_id": account_id},
                            account_data_to_save
                        )
                        
                        if result.matched_count > 0 or result.modified_count > 0 or result.upserted_id:
                            log(f"🔄 {self.name}: Cuenta {account_id} actualizada exitosamente", "SUCCESS")
                            log(f"   💰 Nuevo saldo: ${balance:,.2f} (antes: ${existing_balance:,.2f})", "INFO")
                            log(f"   🔄 Versión: v{existing_version} → v{new_version}", "INFO")
                            
                            # Verificar que se guardó correctamente
                            saved = self.accounts.find_one({"account_id": account_id})
                            if saved:
                                saved_balance = saved.get("balance", 0)
                                saved_version = saved.get("version", 0)
                                log(f"   ✅ Verificado en BD: ${saved_balance:,.2f} (v{saved_version})", "SUCCESS")
                            
                            return {"success": True, "message": "Cuenta replicada/actualizada exitosamente"}
                        else:
                            log(f"❌ {self.name}: Error en replace_one para {account_id}: No se actualizó ningún documento", "ERROR")
                            return {"success": False, "message": "No se actualizó ningún documento"}
                        
                    except Exception as replace_error:
                        log(f"❌ {self.name}: Error en replace_one para {account_id}: {replace_error}", "ERROR")
                        return {"success": False, "message": f"Error en replace_one: {str(replace_error)}"}
                else:
                    log(f"ℹ️ {self.name}: Cuenta {account_id} ya está actualizada (v{existing_version}, ${existing_balance:,.2f})", "INFO")
                    return {"success": True, "message": "Cuenta ya estaba actualizada"}
                    
            else:
                # Insertar nueva cuenta
                try:
                    # Asegurar que account_data tenga todos los campos necesarios
                    account_data_to_insert = account_data.copy()
                    if "created_at" not in account_data_to_insert:
                        account_data_to_insert["created_at"] = datetime.now()
                    if "last_modified" not in account_data_to_insert:
                        account_data_to_insert["last_modified"] = datetime.now()
                    
                    result = self.accounts.insert_one(account_data_to_insert)
                    
                    log(f"🆕 {self.name}: Cuenta {account_id} creada via replicación", "SUCCESS")
                    log(f"   💰 Saldo inicial: ${balance:,.2f} (v{account_data.get('version', 1)})", "INFO")
                    
                    # Verificar que se guardó correctamente
                    saved = self.accounts.find_one({"account_id": account_id})
                    if saved:
                        saved_balance = saved.get("balance", 0)
                        log(f"   ✅ Verificado en BD: ${saved_balance:,.2f}", "SUCCESS")
                    
                    return {"success": True, "message": "Cuenta creada exitosamente"}
                    
                except Exception as insert_error:
                    log(f"❌ {self.name}: Error insertando cuenta {account_id}: {insert_error}", "ERROR")
                    return {"success": False, "message": f"Error insertando: {str(insert_error)}"}
                
        except Exception as e:
            log(f"❌ {self.name}: Error en replicación forzada para {account_data.get('account_id', 'desconocida')}: {e}", "ERROR")
            import traceback
            traceback.print_exc()
            return {"success": False, "message": f"Error: {str(e)}"}
    
    # ==================== ADMINISTRACIÓN ====================
    
    def get_all_accounts(self):
        """Obtener todas las cuentas (para administración)"""
        try:
            accounts = list(self.accounts.find({}, {"_id": 0, "password": 0}).sort("account_id", 1))
            
            # Log de información para debugging
            log(f"📋 {self.name}: Obteniendo {len(accounts)} cuentas", "INFO")
            
            # Mostrar primeras 3 cuentas para debugging
            for i, acc in enumerate(accounts[:3]):
                log(f"   {i+1}. {acc.get('account_id')}: {acc.get('owner')} - ${acc.get('balance', 0):,.2f}", "INFO")
            
            if len(accounts) > 3:
                log(f"   ... y {len(accounts) - 3} más", "INFO")
            
            return {
                "success": True, 
                "accounts": accounts,
                "count": len(accounts),
                "server": self.name,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            log(f"❌ {self.name}: Error obteniendo cuentas: {e}", "ERROR")
            return {"success": False, "message": f"Error: {str(e)}"}
    
    def get_account_transactions(self, account_id, limit=20):
        """Obtener transacciones de una cuenta"""
        try:
            transactions = list(self.transactions.find(
                {"account_id": account_id},
                {"_id": 0}
            ).sort("timestamp", pymongo.DESCENDING).limit(limit))
            
            return {
                "success": True,
                "transactions": transactions,
                "count": len(transactions),
                "account_id": account_id,
                "server": self.name
            }
        except Exception as e:
            return {"success": False, "message": f"Error: {str(e)}"}
        
    
    def record_transaction(self, account_id, transaction_type, amount, description, balance_after, related_account=None):
        """Registrar una transacción en el historial"""
        try:
            transaction_id = f"TX{int(time.time() * 1000)}{os.urandom(2).hex()}"
            
            transaction = {
                "transaction_id": transaction_id,
                "account_id": account_id,
                "type": transaction_type,
                "amount": float(amount),
                "description": description,
                "balance_after": float(balance_after),
                "timestamp": datetime.now(),
                "server": self.name,
                "related_account": related_account
            }
            
            self.transactions.insert_one(transaction)
            log(f"📄 {self.name}: Transacción registrada: {transaction_type} de ${amount:,.2f} en {account_id}", "INFO")
            return transaction_id
            
        except Exception as e:
            log(f"⚠️ {self.name}: Error registrando transacción: {e}", "WARNING")
            return None
    
    # ==================== BACKUPS ====================
    
    def backup_database(self):
        """Realizar backup de la base de datos"""
        try:
            create_backup_dir()
            timestamp = datetime.now().strftime("%Y-%m-d_%H-%M-%S")
            backup_path = f"./backups/{self.name}_backup_{timestamp}"
            
            # Intentar usar mongodump si está disponible
            mongodump_path = shutil.which("mongodump")
            if mongodump_path:
                cmd = f'"{mongodump_path}" --host {MONGO_HOST}:{MONGO_PORT} --db {self.db_name} --out "{backup_path}"'
                log(f"{self.name}: Iniciando backup con mongodump...", "INFO")
                
                result = os.system(cmd)
                if result == 0:
                    log(f"{self.name}: Backup completado exitosamente en {backup_path}", "SUCCESS")
                    return {"success": True, "path": backup_path}
                else:
                    log(f"{self.name}: Error en backup con mongodump", "WARNING")
            
            # Fallback: exportar a JSON
            os.makedirs(backup_path, exist_ok=True)
            log(f"{self.name}: Realizando backup en JSON en {backup_path}...", "INFO")
            
            # Backup de cuentas
            accounts = list(self.accounts.find({}))
            accounts_file = os.path.join(backup_path, "accounts.json")
            with open(accounts_file, "w", encoding="utf-8") as f:
                f.write(json_util.dumps(accounts, indent=2))
            
            # Backup de transacciones
            transactions = list(self.transactions.find({}))
            transactions_file = os.path.join(backup_path, "transactions.json")
            with open(transactions_file, "w", encoding="utf-8") as f:
                f.write(json_util.dumps(transactions, indent=2))
            
            # Crear archivo de metadatos
            metadata = {
                "server": self.name,
                "database": self.db_name,
                "backup_time": datetime.now().isoformat(),
                "accounts_count": len(accounts),
                "transactions_count": len(transactions)
            }
            
            metadata_file = os.path.join(backup_path, "metadata.json")
            with open(metadata_file, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, default=str)
            
            log(f"{self.name}: Backup JSON completado exitosamente", "SUCCESS")
            return {"success": True, "path": backup_path}
            
        except Exception as e:
            log(f"{self.name}: Error durante backup: {e}", "ERROR")
            return {"success": False, "message": str(e)}
    
    def setup_backup_scheduler(self):
        """Configurar backup automático cada día a las 2:00 AM"""
        schedule.every().day.at("02:00").do(self.backup_database)
        
        # Backup cada hora para desarrollo (opcional)
        # schedule.every().hour.do(self.backup_database)
        
        def run_scheduler():
            while True:
                schedule.run_pending()
                time.sleep(60)  # Revisar cada minuto
        
        # Ejecutar scheduler en hilo separado
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
        
        log(f"{self.name}: Backup automático programado para las 02:00 AM", "INFO")
    
    def manual_backup(self):
        """Realizar backup manual para pruebas"""
        log(f"{self.name}: Iniciando backup manual...", "INFO")
        result = self.backup_database()
        if result["success"]:
            return {"success": True, "message": f"Backup manual completado en {result.get('path', 'desconocido')}"}
        else:
            return {"success": False, "message": result.get("message", "Error desconocido")}
    
    def get_server_info(self):
        """Obtener información del servidor"""
        accounts_count = self.accounts.count_documents({})
        transactions_count = self.transactions.count_documents({})
        
        # Obtener algunos datos de cuentas para debugging
        sample_accounts = list(self.accounts.find({}, {"account_id": 1, "balance": 1}).limit(3))
        sample_info = ", ".join([f"{acc['account_id']}:${acc['balance']:.2f}" for acc in sample_accounts])
        
        return {
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "database": self.db_name,
            "accounts_count": accounts_count,
            "transactions_count": transactions_count,
            "sample_accounts": sample_info,
            "status": "active",
            "last_backup": "N/A",  # Podrías almacenar esto
            "start_time": getattr(self, '_start_time', datetime.now().isoformat()),
            "mongo_connected": self.client is not None
        }

def start_server(server_config):
    """Iniciar servidor bancario con Pyro5"""
    try:
        log(f"🚀 Preparando servidor {server_config['name']}...", "INFO")
        
        # Crear instancia del servidor
        bank_server = BankServer(server_config)
        bank_server._start_time = datetime.now()
        
        # Configurar Pyro5
        daemon = Pyro5.api.Daemon(host=server_config["host"], port=server_config["port"])
        
        # Registrar con un ID específico
        object_id = f"bankserver_{server_config['name'].lower()}"
        uri = daemon.register(bank_server, objectId=object_id)
        
        log(f"✅ {server_config['name']} registrado con URI: {uri}", "SUCCESS")
        log(f"📌 ID del objeto: {object_id}", "INFO")
        
        # Registrar en name server (opcional)
        try:
            ns = Pyro5.api.locate_ns()
            ns.register(server_config["name"], uri)
            log(f"📝 Servidor registrado en name server como '{server_config['name']}'", "INFO")
        except Exception as e:
            log(f"⚠️ Name server no disponible: {e}", "WARNING")
            log("💡 Ejecuta: pyro5-ns (en otra terminal) para habilitar name server", "INFO")
        
        log(f"🟢 {server_config['name']} listo y esperando conexiones en {server_config['host']}:{server_config['port']}", "SUCCESS")
        log("📌 Presiona Ctrl+C para detener el servidor", "INFO")
        
        # Iniciar loop principal
        daemon.requestLoop()
        
    except Exception as e:
        log(f"❌ Error iniciando servidor {server_config['name']}: {e}", "ERROR")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Verificar argumentos
    if len(sys.argv) != 2:
        print("Uso: python server.py <numero_servidor>")
        print("Ejemplo: python server.py 1")
        print("         python server.py 2")
        print("         python server.py 3")
        sys.exit(1)
    
    try:
        server_num = int(sys.argv[1])
        if server_num < 1 or server_num > 3:
            raise ValueError()
    except ValueError:
        print("❌ Número de servidor debe ser 1, 2 o 3")
        sys.exit(1)
    
    # Obtener configuración del servidor
    servers = get_servers()
    
    if server_num > len(servers):
        print(f"❌ Solo hay {len(servers)} servidores configurados")
        sys.exit(1)
    
    server_config = servers[server_num - 1]
    
    # Mostrar banner
    from utils import print_banner
    print_banner()
    
    print(f"\n🔧 Iniciando Servidor {server_num} ({server_config['name']})")
    print(f"📍 Host: {server_config['host']}:{server_config['port']}")
    print(f"🗄️  Base de datos: {server_config['db_name']}")
    print("="*60)
    
    # Iniciar servidor
    try:
        start_server(server_config)
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido por el usuario")
    except Exception as e:
        print(f"\n❌ Error fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)