#!/usr/bin/env python3
"""
Parche rápido para el problema de proxies en threads
"""

import re

# Leer middleware.py
with open('middleware.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Reemplazar la función get_server_proxy
old_function = '''def get_server_proxy(self, server_index):
    """Obtener proxy para un servidor específico"""
    if server_index in self.server_proxies:
        return self.server_proxies[server_index]
    
    try:
        server_config = get_servers()[server_index]
        object_id = f"bankserver_{server_config['name'].lower()}"
        uri = f"PYRO:{object_id}@{server_config['host']}:{server_config['port']}"
        proxy = Pyro5.api.Proxy(uri)
        proxy._pyroTimeout = 10
        self.server_proxies[server_index] = proxy
        return proxy
    except Exception as e:
        log(f"❌ Error creando proxy para servidor {server_index}: {e}", "ERROR")
        return None'''

new_function = '''def get_server_proxy(self, server_index):
    """Obtener proxy para un servidor específico - THREAD SAFE"""
    try:
        server_config = get_servers()[server_index]
        object_id = f"bankserver_{server_config['name'].lower()}"
        uri = f"PYRO:{object_id}@{server_config['host']}:{server_config['port']}"
        proxy = Pyro5.api.Proxy(uri)
        proxy._pyroTimeout = 5  # Reducir timeout para heartbeat
        return proxy
    except Exception as e:
        log(f"❌ Error creando proxy para servidor {server_index}: {e}", "ERROR")
        return None'''

# Aplicar el reemplazo
if old_function in content:
    content = content.replace(old_function, new_function)
    with open('middleware.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Parche aplicado exitosamente!")
else:
    print("⚠️ No se encontró la función original. Aplicando búsqueda alternativa...")
    
    # Buscar patrones alternativos
    pattern = r'def get_server_proxy\(self, server_index\):.*?return None'
    if re.search(pattern, content, re.DOTALL):
        # Reemplazar con regex
        content = re.sub(pattern, new_function, content, flags=re.DOTALL)
        with open('middleware.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Parche aplicado usando regex!")
    else:
        print("❌ No se pudo encontrar la función. Edita manualmente el archivo.")