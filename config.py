# config.py - VERSIÓN CORREGIDA
import socket
import sys

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

# ========== CONFIGURACIÓN ÚNICA PARA TODOS ==========

# ¡ESTAS SON LAS IPs REALES DE CADA SERVIDOR!
# MODIFÍCALAS SEGÚN TUS COMPAÑEROS:
IP_SERVER1 = "192.168.100.109"  # TU IP (donde corre middleware)
IP_SERVER2 = "192.168.100.109"  # IP real del Compañero 1
IP_SERVER3 = "192.168.100.109"  # IP real del Compañero 2

# ESTA CONFIGURACIÓN ES LA MISMA PARA TODOS LOS ARCHIVOS
# NO HAY "if is_server" NI "else" - SOLO UNA LISTA
SERVERS = [
    {"name": "Server1", "host": IP_SERVER1, "port": 5001, "db_name": "bank1"},
    {"name": "Server2", "host": IP_SERVER2, "port": 5002, "db_name": "bank2"},
    {"name": "Server3", "host": IP_SERVER3, "port": 5003, "db_name": "bank3"}
]

# Resto de configuración (igual para todos)
MONGO_HOST = "127.0.0.1"
MONGO_PORT = 27017
HEARTBEAT_INTERVAL = 5
BACKUP_DIR = "./backups"
WEB_PORT = 8000
API_PREFIX = "/api"

def get_servers():
    return SERVERS

# Mostrar info útil
if __name__ == "_main_":
    print("="*60)
    print("✅ CONFIGURACIÓN CORRECTA:")
    print(f"📍 Server1 (Middleware/Web): {IP_SERVER1}:5001")
    print(f"📍 Server2: {IP_SERVER2}:5002")
    print(f"📍 Server3: {IP_SERVER3}:5003")
    print(f"🌐 Clientes: http://{IP_SERVER1}:{WEB_PORT}")
    print("="*60)