# utils.py - Utilidades comunes para el sistema bancario

import datetime
import os
import json
from bson import json_util

def log(message, level="INFO"):
    """Función para registrar mensajes con timestamp y nivel"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_message = f"[{timestamp}] [{level}] {message}"
    
    # Colores para consola (solo en Windows/Linux con soporte)
    colors = {
        "INFO": "\033[94m",      # Azul
        "SUCCESS": "\033[92m",   # Verde
        "WARNING": "\033[93m",   # Amarillo
        "ERROR": "\033[91m",     # Rojo
        "DEBUG": "\033[90m",     # Gris
        "RESET": "\033[0m"       # Reset
    }
    
    # Imprimir en consola con colores si es posible
    try:
        print(f"{colors.get(level, '')}{log_message}{colors['RESET']}")
    except:
        print(log_message)
    
    # Guardar en archivo de log (siempre sin colores)
    log_dir = "./logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Log del día
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    log_file = f"{log_dir}/system_{today}.log"
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_message + "\n")
    
    # También guardar en log general
    general_log = f"{log_dir}/system.log"
    with open(general_log, "a", encoding="utf-8") as f:
        f.write(log_message + "\n")

def create_backup_dir():
    """Crear directorio de backups si no existe"""
    from config import BACKUP_DIR
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
        log(f"Directorio de backup creado: {BACKUP_DIR}", "INFO")
    return BACKUP_DIR

def validate_account_data(account_data):
    """Validar datos de cuenta bancaria"""
    required_fields = ["account_id", "owner", "balance"]
    
    # Verificar campos requeridos
    for field in required_fields:
        if field not in account_data:
            return False, f"Campo requerido faltante: {field}"
    
    # Validar tipos de datos
    if not isinstance(account_data["account_id"], str) or not account_data["account_id"].strip():
        return False, "ID de cuenta inválido"
    
    if not isinstance(account_data["owner"], str) or not account_data["owner"].strip():
        return False, "Nombre del propietario inválido"
    
    try:
        balance = float(account_data["balance"])
        if balance < 0:
            return False, "El saldo no puede ser negativo"
    except (ValueError, TypeError):
        return False, "Saldo inválido"
    
    return True, "Datos válidos"

def format_currency(amount):
    """Formatear cantidad como moneda"""
    try:
        amount_float = float(amount)
        return f"${amount_float:,.2f}"
    except:
        return f"${amount}"

def get_timestamp():
    """Obtener timestamp actual en formato legible"""
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_datetime():
    """Obtener fecha y hora actual"""
    return datetime.datetime.now()

def parse_datetime(dt_string):
    """Parsear string de fecha/hora"""
    try:
        return datetime.datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
    except:
        try:
            return datetime.datetime.strptime(dt_string, "%Y-%m-%d %H:%M:%S")
        except:
            return datetime.datetime.now()

def json_serialize(obj):
    """Serializar objeto a JSON (maneja datetime y ObjectId)"""
    return json.dumps(obj, default=json_util.default, indent=2)

def json_deserialize(json_str):
    """Deserializar JSON a objeto"""
    return json.loads(json_str, object_hook=json_util.object_hook)

def create_directory_structure():
    """Crear estructura de directorios necesaria"""
    directories = [
        "./logs",
        "./backups",
        "./web",
        "./web/assets",
        "./web/css",
        "./web/js"
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            log(f"Directorio creado: {directory}", "INFO")
    
    return True

def check_database_connection():
    """Verificar conexión a MongoDB"""
    try:
        from config import MONGO_HOST, MONGO_PORT
        import pymongo
        
        client = pymongo.MongoClient(
            MONGO_HOST, 
            MONGO_PORT,
            serverSelectionTimeoutMS=5000
        )
        client.server_info()
        log("✅ Conexión a MongoDB exitosa", "SUCCESS")
        return True
    except Exception as e:
        log(f"❌ Error conectando a MongoDB: {e}", "ERROR")
        return False

def generate_account_number(prefix="BANK"):
    """Generar número de cuenta único (para demostración)"""
    import random
    import time
    
    timestamp = int(time.time() * 1000) % 10000
    random_num = random.randint(1000, 9999)
    return f"{prefix}{timestamp:04d}{random_num:04d}"

def mask_account_number(account_id, visible_chars=4):
    """Enmascarar número de cuenta para mostrar"""
    if len(account_id) <= visible_chars:
        return account_id
    
    masked = "X" * (len(account_id) - visible_chars) + account_id[-visible_chars:]
    return masked

def calculate_hash(data):
    """Calcular hash simple para verificación de datos"""
    import hashlib
    data_str = json.dumps(data, sort_keys=True)
    return hashlib.md5(data_str.encode()).hexdigest()[:8]

def format_time_delta(seconds):
    """Formatear diferencia de tiempo en texto legible"""
    if seconds < 60:
        return f"{int(seconds)} segundos"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{int(minutes)} minutos"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{int(hours)} horas"
    else:
        days = seconds // 86400
        return f"{int(days)} días"

def print_banner():
    """Imprimir banner del sistema"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║         SISTEMA BANCARIO DISTRIBUIDO v2.0                ║
    ║       Con Interfaz Web y Replicación Automática          ║
    ║                                                          ║
    ║  🏦  Tolerancia a Fallas      🔄  Replicación            ║
    ║  🌐  Interfaz Web             💾  Backups Automáticos    ║
    ║  🔒  Control de Concurrencia  📊  Monitoreo en Tiempo Real║
    ╚══════════════════════════════════════════════════════════╝
    """
    print(banner)

def cleanup_old_logs(days_to_keep=7):
    """Limpiar logs antiguos"""
    import glob
    from datetime import datetime, timedelta
    
    log_dir = "./logs"
    if not os.path.exists(log_dir):
        return
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    
    for log_file in glob.glob(f"{log_dir}/system_*.log"):
        try:
            # Extraer fecha del nombre del archivo
            filename = os.path.basename(log_file)
            date_str = filename.replace("system_", "").replace(".log", "")
            file_date = datetime.strptime(date_str, "%Y-%m-%d")
            
            if file_date < cutoff_date:
                os.remove(log_file)
                log(f"Log antiguo eliminado: {filename}", "INFO")
        except:
            pass

if __name__ == "__main__":
    # Pruebas de las funciones
    print_banner()
    print("🔧 Probando funciones de utilidades...")
    
    # Test log
    log("Este es un mensaje de información", "INFO")
    log("Este es un mensaje de éxito", "SUCCESS")
    log("Este es un mensaje de advertencia", "WARNING")
    log("Este es un mensaje de error", "ERROR")
    
    # Test validación
    test_account = {"account_id": "TEST001", "owner": "Juan Pérez", "balance": 1000}
    valid, message = validate_account_data(test_account)
    print(f"Validación de cuenta: {valid} - {message}")
    
    # Test formato moneda
    print(f"Formato moneda: {format_currency(1234567.89)}")
    
    # Test máscara cuenta
    print(f"Cuenta enmascarada: {mask_account_number('BANK1234567890')}")
    
    # Crear directorios
    create_directory_structure()
    
    print("\n✅ Utils.py cargado correctamente")