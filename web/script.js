// Configuración
const API_URL = 'http://192.168.100.109:8000/api';
let currentUser = null;
let currentAccount = null;
let currentBalance = 0;

// Inicialización
document.addEventListener('DOMContentLoaded', function() {
    // Verificar si estamos en login o dashboard
    if (document.getElementById('loginForm')) {
        setupLoginPage();
    } else if (document.getElementById('welcomeUser')) {
        setupDashboard();
    }
});

// Página de Login - VERSIÓN CON API REAL
function setupLoginPage() {
    const loginForm = document.getElementById('loginForm');
    const loginButton = document.getElementById('loginButton');
    const errorMessage = document.getElementById('errorMessage');
    
    loginForm.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const username = document.getElementById('username').value.trim().toUpperCase();
        const password = document.getElementById('password').value;
        
        // Mostrar loading
        loginButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Verificando...';
        loginButton.disabled = true;
        
        try {
            // Llamar a la API REAL para login
            const response = await apiCall('/login', 'POST', {
                account_id: username,
                password: password,
                client_id: 'web_user_' + Date.now()
            });
            
            if (response.success) {
                // Guardar datos de sesión
                localStorage.setItem('bank_user', username);
                localStorage.setItem('bank_user_data', JSON.stringify({
                    owner: response.owner || username,
                    balance: response.balance || 0
                }));
                
                // Mostrar éxito
                showLoginMessage('success', '¡Credenciales correctas! Redirigiendo...');
                
                // Redirigir al dashboard después de 1.5 segundos
                setTimeout(() => {
                    window.location.href = 'dashboard.html';
                }, 1500);
            } else {
                // Mostrar error
                showLoginMessage('error', response.message || 'Usuario o contraseña incorrectos');
                loginButton.innerHTML = '<i class="fas fa-sign-in-alt"></i> Iniciar Sesión';
                loginButton.disabled = false;
                
                // Efecto de shake
                loginForm.classList.add('shake');
                setTimeout(() => {
                    loginForm.classList.remove('shake');
                }, 500);
            }
            
        } catch (error) {
            console.error('Error en login:', error);
            showLoginMessage('error', 'Error de conexión con el servidor');
            loginButton.innerHTML = '<i class="fas fa-sign-in-alt"></i> Iniciar Sesión';
            loginButton.disabled = false;
        }
    });
    
    // Agregar estilo shake
    const style = document.createElement('style');
    style.textContent = `
        @keyframes shake {
            0%, 100% { transform: translateX(0); }
            10%, 30%, 50%, 70%, 90% { transform: translateX(-5px); }
            20%, 40%, 60%, 80% { transform: translateX(5px); }
        }
        .shake {
            animation: shake 0.5s ease;
        }
    `;
    document.head.appendChild(style);
    
    // Autocompletar para pruebas
    const urlParams = new URLSearchParams(window.location.search);
    const demoUser = urlParams.get('demo');
    if (demoUser) {
        document.getElementById('username').value = demoUser;
        document.getElementById('password').value = demoUser === 'ADMIN' ? 'admin123' : '1234';
    }
}

function showLoginMessage(type, text) {
    const errorMessage = document.getElementById('errorMessage');
    const errorText = document.getElementById('errorText');
    
    if (type === 'success') {
        errorMessage.style.background = '#d4edda';
        errorMessage.style.borderLeftColor = '#28a745';
        errorMessage.querySelector('i').className = 'fas fa-check-circle';
        errorMessage.querySelector('i').style.color = '#28a745';
    } else {
        errorMessage.style.background = '#f8d7da';
        errorMessage.style.borderLeftColor = '#dc3545';
        errorMessage.querySelector('i').className = 'fas fa-exclamation-circle';
        errorMessage.querySelector('i').style.color = '#dc3545';
    }
    
    errorText.textContent = text;
    errorMessage.classList.add('show');
    
    // Auto-ocultar mensaje de éxito
    if (type === 'success') {
        setTimeout(() => {
            errorMessage.classList.remove('show');
        }, 3000);
    }
}

// Dashboard - VERSIÓN CON API REAL
function setupDashboard() {
    // Cargar usuario desde localStorage
    const savedUser = localStorage.getItem('bank_user');
    const savedUserData = JSON.parse(localStorage.getItem('bank_user_data') || '{}');
    
    if (!savedUser || !savedUserData) {
        // Si no hay usuario, redirigir al login
        window.location.href = 'index.html';
        return;
    }
    
    currentUser = savedUser;
    currentAccount = savedUser;
    
    // Cargar saldo REAL desde la API
    loadRealBalance();
    
    // Actualizar UI con datos básicos
    document.getElementById('welcomeUser').textContent = savedUserData.owner || savedUser;
    document.getElementById('welcomeAccount').textContent = `Cuenta: ${savedUser}`;
    
    // Cargar datos del sistema
    loadSystemData();
    loadRecentOperations();
    
    // Configurar intervalos de actualización
    setInterval(loadSystemData, 10000);
    setInterval(loadRecentOperations, 15000);
    
    // Configurar evento de logout
    document.querySelector('.btn-logout').addEventListener('click', logout);
}

// Función para cargar saldo REAL desde la API
async function loadRealBalance() {
    try {
        const response = await apiCall('/balance?account_id=' + currentAccount + '&client_id=web_user', 'GET');
        
        if (response.success) {
            currentBalance = response.balance;
            document.getElementById('currentBalance').textContent = `$${currentBalance.toFixed(2)}`;
            
            // Actualizar localStorage con saldo real
            const userData = JSON.parse(localStorage.getItem('bank_user_data') || '{}');
            userData.balance = currentBalance;
            localStorage.setItem('bank_user_data', JSON.stringify(userData));
        } else {
            showNotification('Error cargando saldo: ' + response.message, 'error');
        }
    } catch (error) {
        console.error('Error cargando saldo:', error);
    }
}

function loadSystemData() {
    // Cargar datos REALES del sistema
    apiCall('/system-status', 'GET')
        .then(response => {
            if (response.success) {
                updateSystemUI(response.servers, response.sessions);
            }
        })
        .catch(error => {
            console.error('Error cargando estado del sistema:', error);
        });
}

function updateSystemUI(servers, sessions) {
    // Actualizar estado de servidores
    const serversStatusEl = document.getElementById('serversStatus');
    if (serversStatusEl) {
        let html = '';
        for (const [serverName, serverInfo] of Object.entries(servers)) {
            html += `
                <div class="server-status-item">
                    <span>${serverName}</span>
                    <div class="status-indicator">
                        <i class="fas fa-circle ${serverInfo.active ? 'status-online' : 'status-offline'}"></i>
                        <span>${serverInfo.active ? 'En línea' : 'Fuera de línea'}</span>
                        ${serverInfo.is_primary ? '<small>(Primario)</small>' : ''}
                    </div>
                </div>
            `;
        }
        serversStatusEl.innerHTML = html;
    }
    
    // Actualizar sesiones activas
    const activeSessionsEl = document.getElementById('activeSessions');
    if (activeSessionsEl) {
        let html = '';
        for (const [accountId, sessionInfo] of Object.entries(sessions)) {
            html += `
                <div class="session-item">
                    <span>${accountId}</span>
                    <span>Cliente ${sessionInfo.client_id}</span>
                </div>
            `;
        }
        activeSessionsEl.innerHTML = html;
    }
}

function loadRecentOperations() {
    // En un sistema real, aquí harías una llamada a la API para transacciones
    // Por ahora cargamos desde localStorage
    const history = JSON.parse(localStorage.getItem('bank_history') || '[]');
    
    const recentOpsEl = document.getElementById('recentOperations');
    if (recentOpsEl) {
        let html = '';
        
        // Mostrar últimas 5 operaciones
        const recentOps = history.slice(0, 5);
        
        if (recentOps.length === 0) {
            html = '<div class="op-log"><i class="fas fa-info-circle"></i><div><strong>No hay operaciones recientes</strong></div></div>';
        } else {
            recentOps.forEach(op => {
                let icon = 'fa-info-circle';
                let text = '';
                
                switch(op.type) {
                    case 'Depósito':
                        icon = 'fa-arrow-down';
                        text = `Depósito: +$${op.amount}`;
                        break;
                    case 'Retiro':
                        icon = 'fa-arrow-up';
                        text = `Retiro: -$${op.amount}`;
                        break;
                    case 'Transferencia':
                        icon = 'fa-exchange-alt';
                        text = `Transferencia: $${op.amount} a ${op.toAccount || 'otra cuenta'}`;
                        break;
                }
                
                html += `
                    <div class="op-log">
                        <i class="fas ${icon}"></i>
                        <div>
                            <strong>${text}</strong>
                            <small>${op.date} ${op.time}</small>
                        </div>
                    </div>
                `;
            });
        }
        
        recentOpsEl.innerHTML = html;
    }
}

function logout() {
    if (!currentAccount) {
        window.location.href = 'index.html';
        return;
    }
    
    apiCall('/logout', 'POST', {
        account_id: currentAccount,
        client_id: 'web_user'
    }).finally(() => {
        // Siempre limpiar y redirigir
        localStorage.removeItem('bank_user');
        localStorage.removeItem('bank_user_data');
        localStorage.removeItem('bank_history');
        window.location.href = 'index.html';
    });
}

// Utilidades
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    
    let icon = 'fa-info-circle';
    switch(type) {
        case 'success': icon = 'fa-check-circle'; break;
        case 'error': icon = 'fa-exclamation-circle'; break;
        case 'warning': icon = 'fa-exclamation-triangle'; break;
    }
    
    notification.innerHTML = `
        <i class="fas ${icon}"></i>
        <span>${message}</span>
    `;
    
    document.getElementById('notificationContainer').appendChild(notification);
    
    // Auto-remover después de 5 segundos
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// API Call (para operaciones reales)
async function apiCall(endpoint, method = 'GET', data = null) {
    try {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            }
        };
        
        if (data && (method === 'POST' || method === 'PUT')) {
            options.body = JSON.stringify(data);
        }
        
        const response = await fetch(`${API_URL}${endpoint}`, options);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('Error en API call:', error);
        return { 
            success: false, 
            message: 'Error de conexión con el servidor. Verifica que el middleware esté ejecutándose.' 
        };
    }
}

// Funciones para operaciones bancarias (llamadas a API real)
async function performDeposit(amount) {
    try {
        const response = await apiCall('/deposit', 'POST', {
            account_id: currentAccount,
            amount: amount,
            client_id: 'web_user'
        });
        
        if (response.success) {
            showNotification(`Depósito de $${amount} realizado exitosamente`, 'success');
            await loadRealBalance(); // Recargar saldo real
            return true;
        } else {
            showNotification('Error en depósito: ' + response.message, 'error');
            return false;
        }
    } catch (error) {
        showNotification('Error de conexión: ' + error.message, 'error');
        return false;
    }
}

async function performWithdrawal(amount) {
    try {
        const response = await apiCall('/withdraw', 'POST', {
            account_id: currentAccount,
            amount: amount,
            client_id: 'web_user'
        });
        
        if (response.success) {
            showNotification(`Retiro de $${amount} realizado exitosamente`, 'success');
            await loadRealBalance(); // Recargar saldo real
            return true;
        } else {
            showNotification('Error en retiro: ' + response.message, 'error');
            return false;
        }
    } catch (error) {
        showNotification('Error de conexión: ' + error.message, 'error');
        return false;
    }
}

async function performTransfer(toAccount, amount) {
    try {
        const response = await apiCall('/transfer', 'POST', {
            from_account: currentAccount,
            to_account: toAccount,
            amount: amount,
            client_id: 'web_user'
        });
        
        if (response.success) {
            showNotification(`Transferencia de $${amount} a ${toAccount} realizada exitosamente`, 'success');
            await loadRealBalance(); // Recargar saldo real
            return true;
        } else {
            showNotification('Error en transferencia: ' + response.message, 'error');
            return false;
        }
    } catch (error) {
        showNotification('Error de conexión: ' + error.message, 'error');
        return false;
    }
}

// Funciones para el dashboard (serán usadas por dashboard.js)
async function refreshData() {
    await loadRealBalance();
    loadSystemData();
    showNotification('Datos actualizados', 'info');
}

async function refreshBalance() {
    await loadRealBalance();
    showNotification('Saldo actualizado', 'info');
}

// Exportar funciones para uso en dashboard.js
window.performDeposit = performDeposit;
window.performWithdrawal = performWithdrawal;
window.performTransfer = performTransfer;
window.refreshData = refreshData;
window.refreshBalance = refreshBalance;
window.apiCall = apiCall;
window.showNotification = showNotification;
window.currentBalance = currentBalance;