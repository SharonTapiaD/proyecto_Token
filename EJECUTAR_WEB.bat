@echo off
chcp 65001 >nul
title 🏦 SISTEMA BANCARIO SIMPLIFICADO
color 0A

echo ========================================
echo     🏦 SISTEMA BANCARIO SIMPLIFICADO
echo ========================================
echo.

echo 🔍 Verificando dependencias...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python no encontrado
    pause
    exit /b 1
)
echo ✅ Python instalado

echo.
echo 🚀 Iniciando componentes...
echo.

echo 1. Servidor 1 (bank1:5001)...
start "Servidor 1" cmd /k "python server.py 1"
timeout /t 3 /nobreak >nul

echo 2. Servidor 2 (bank2:5002)...
start "Servidor 2" cmd /k "python server.py 2"
timeout /t 3 /nobreak >nul

echo 3. Servidor 3 (bank3:5003)...
start "Servidor 3" cmd /k "python server.py 3"
timeout /t 3 /nobreak >nul

echo 4. Middleware...
start "Middleware" cmd /k "python middleware.py"
timeout /t 5 /nobreak >nul

echo 5. Web Server (http://localhost:8000)...
start "Web Server" cmd /k "python web_server.py"
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo ✅ SISTEMA INICIADO
echo.
echo 🌐 Web: http://localhost:8000
echo.
echo 👥 Cuentas de prueba:
echo    DEMO001 - 1234
echo    DEMO002 - 1234
echo    DEMO003 - 1234
echo.
echo 💡 Para probar:
echo    1. Abre http://localhost:8000
echo    2. Login con DEMO001
echo    3. Transfiere a DEMO002
echo    4. Verifica que el saldo se guarde
echo ========================================
echo.
pause