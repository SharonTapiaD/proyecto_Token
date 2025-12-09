#!/usr/bin/env python3
"""
Servidor web SIMPLIFICADO - SIN WEBSOCKET
"""

import http.server
import socketserver
import json
import sys
import os
import time
from urllib.parse import parse_qs, urlparse, unquote
from http import HTTPStatus

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Importar middleware
middleware = None
try:
    from middleware import BankingMiddleware
    from utils import log, print_banner
    from config import WEB_PORT, API_PREFIX
    
    log("🌐 Conectando middleware...", "INFO")
    middleware = BankingMiddleware()
    log("✅ Middleware conectado", "SUCCESS")
    
except Exception as e:
    log(f"⚠️ Middleware no disponible: {e}", "WARNING")

class BankingHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        web_dir = os.path.join(os.path.dirname(__file__), 'web')
        if os.path.exists(web_dir):
            os.chdir(web_dir)
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path.startswith(API_PREFIX):
            self.handle_api_get(parsed_path)
        else:
            super().do_GET()
    
    def do_POST(self):
        parsed_path = urlparse(self.path)
        
        if parsed_path.path.startswith(API_PREFIX):
            self.handle_api_post(parsed_path)
        else:
            self.send_error(HTTPStatus.NOT_FOUND, "No encontrado")
    
    def handle_api_get(self, parsed_path):
        try:
            if parsed_path.path == f'{API_PREFIX}/accounts':
                self.handle_api_accounts()
            elif parsed_path.path == f'{API_PREFIX}/balance':
                self.handle_api_balance(parsed_path)
            elif parsed_path.path == f'{API_PREFIX}/system-status':
                self.handle_api_system_status()
            else:
                self.send_json_response({
                    "success": False,
                    "message": "Endpoint no encontrado"
                }, HTTPStatus.NOT_FOUND)
                
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_post(self, parsed_path):
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(post_data)
            
            if parsed_path.path == f'{API_PREFIX}/login':
                self.handle_api_login(data)
            elif parsed_path.path == f'{API_PREFIX}/logout':
                self.handle_api_logout(data)
            elif parsed_path.path == f'{API_PREFIX}/deposit':
                self.handle_api_deposit(data)
            elif parsed_path.path == f'{API_PREFIX}/withdraw':
                self.handle_api_withdraw(data)
            elif parsed_path.path == f'{API_PREFIX}/transfer':
                self.handle_api_transfer(data)
            else:
                self.send_json_response({
                    "success": False,
                    "message": "Endpoint no encontrado"
                }, HTTPStatus.NOT_FOUND)
                
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_accounts(self):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            result = middleware.get_all_accounts_from_primary()
            self.send_json_response(result)
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_balance(self, parsed_path):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            query = parse_qs(parsed_path.query)
            account_id = query.get('account_id', [''])[0]
            
            if not account_id:
                self.send_json_response({
                    "success": False,
                    "message": "Falta account_id"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            result = middleware.get_balance(account_id, "web")
            self.send_json_response(result)
            
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_system_status(self):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            })
            return
        
        try:
            status = middleware.get_server_status()
            sessions = middleware.get_active_sessions()
            
            self.send_json_response({
                "success": True,
                "servers": status,
                "sessions": sessions
            })
            
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_login(self, data):
        """Manejar login con validación de contraseña"""
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            account_id = str(data.get('account_id', '')).upper()
            password = str(data.get('password', ''))
            
            if not account_id:
                self.send_json_response({
                    "success": False,
                    "message": "Falta account_id"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            # Validar que se proporcionó contraseña
            if not password:
                self.send_json_response({
                    "success": False,
                    "message": "Falta contraseña"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            log(f"🔑 Intentando login para cuenta: {account_id}", "INFO")
            
            result = middleware.login(account_id, "web", password)
            
            # Registrar resultado del login
            if result.get("success"):
                log(f"✅ Login exitoso para cuenta: {account_id}", "SUCCESS")
            else:
                log(f"❌ Login fallido para cuenta: {account_id} - {result.get('message', 'Error desconocido')}", "WARNING")
            
            self.send_json_response(result)
            
        except Exception as e:
            log(f"❌ Error en login: {e}", "ERROR")
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_logout(self, data):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            account_id = str(data.get('account_id', '')).upper()
            
            if not account_id:
                self.send_json_response({
                    "success": False,
                    "message": "Falta account_id"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            result = middleware.logout(account_id, "web")
            self.send_json_response(result)
            
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_deposit(self, data):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            account_id = str(data.get('account_id', '')).upper()
            amount = float(data.get('amount', 0))
            
            if not account_id or amount <= 0:
                self.send_json_response({
                    "success": False,
                    "message": "Datos inválidos"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            result = middleware.deposit(account_id, amount, "web")
            self.send_json_response(result)
            
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_withdraw(self, data):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            account_id = str(data.get('account_id', '')).upper()
            amount = float(data.get('amount', 0))
            
            if not account_id or amount <= 0:
                self.send_json_response({
                    "success": False,
                    "message": "Datos inválidos"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            result = middleware.withdraw(account_id, amount, "web")
            self.send_json_response(result)
            
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def handle_api_transfer(self, data):
        if not middleware:
            self.send_json_response({
                "success": False,
                "message": "Middleware no disponible"
            }, HTTPStatus.SERVICE_UNAVAILABLE)
            return
        
        try:
            from_account = str(data.get('from_account', '')).upper()
            to_account = str(data.get('to_account', '')).upper()
            amount = float(data.get('amount', 0))
            
            if not from_account or not to_account or amount <= 0:
                self.send_json_response({
                    "success": False,
                    "message": "Datos inválidos"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            if from_account == to_account:
                self.send_json_response({
                    "success": False,
                    "message": "No transferir a misma cuenta"
                }, HTTPStatus.BAD_REQUEST)
                return
            
            result = middleware.transfer(from_account, to_account, amount, "web")
            self.send_json_response(result)
            
        except Exception as e:
            self.send_json_response({
                "success": False,
                "message": f"Error: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR)
    
    def send_json_response(self, data, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        response_json = json.dumps(data, default=str)
        self.wfile.write(response_json.encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(HTTPStatus.OK)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

def start_web_server(port=WEB_PORT):
    web_dir = os.path.join(os.path.dirname(__file__), 'web')
    
    if not os.path.exists(web_dir):
        print("❌ Carpeta 'web' no encontrada")
        return
    
    original_dir = os.getcwd()
    os.chdir(web_dir)
    
    handler = BankingHTTPHandler
    
    try:
        with socketserver.TCPServer(("", port), handler) as httpd:
            print("\n" + "="*60)
            print("🌐 SERVICIO WEB INICIADO")
            print("="*60)
            print(f"📍 URL: http://localhost:{port}")
            print(f"📁 Directorio: {web_dir}")
            print(f"🔧 Middleware: {'✅ Conectado' if middleware else '❌ No disponible'}")
            
            print("\n📋 ENDPOINTS DISPONIBLES:")
            print(f"   GET  {API_PREFIX}/accounts        - Todas las cuentas")
            print(f"   GET  {API_PREFIX}/balance         - Saldo")
            print(f"   POST {API_PREFIX}/login           - Login (requiere contraseña)")
            print(f"   POST {API_PREFIX}/transfer        - Transferir")
            print(f"   POST {API_PREFIX}/deposit         - Depositar")
            print(f"   POST {API_PREFIX}/withdraw        - Retirar")
            
            print("\n👥 CUENTAS DE PRUEBA (CONTRASEÑAS):")
            print("   DEMO001 - 1234")
            print("   DEMO002 - 1234")
            print("   DEMO003 - 1234")
            print("   ADMIN - admin123")
            print("="*60)
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n👋 Servidor web detenido")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        os.chdir(original_dir)

def main():
    print_banner()
    print("\n🔧 INICIANDO SERVIDOR WEB SIMPLIFICADO")
    print("="*60)
    
    try:
        start_web_server()
    except KeyboardInterrupt:
        print("\n👋 Servidor detenido")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()