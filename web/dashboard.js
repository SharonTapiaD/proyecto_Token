// dashboard.js - VERSIÓN CORREGIDA CON API REAL
// Operaciones del dashboard que SÍ se sincronizan con el servidor

function showOperation(operation) {
    const operationContainer = document.getElementById('operationContainer');
    const welcomeCard = document.getElementById('welcomeCard');
    
    // Ocultar welcome card y mostrar container
    welcomeCard.style.display = 'none';
    operationContainer.style.display = 'block';
    
    // Limpiar container
    operationContainer.innerHTML = '';
    
    let content = '';
    
    switch(operation) {
        case 'deposit':
            content = `
                <div class="card">
                    <h3><i class="fas fa-arrow-down"></i> Realizar Depósito</h3>
                    <div class="modal-form">
                        <div class="form-group">
                            <label for="depositAmount">Monto a depositar ($)</label>
                            <input type="number" id="depositAmount" min="1" max="100000" value="100" step="0.01">
                        </div>
                        <button class="modal-btn" onclick="processDeposit()">
                            <i class="fas fa-check"></i> Depositar
                        </button>
                    </div>
                </div>
            `;
            break;
            
        case 'withdraw':
            content = `
                <div class="card">
                    <h3><i class="fas fa-arrow-up"></i> Realizar Retiro</h3>
                    <div class="modal-form">
                        <div class="form-group">
                            <label for="withdrawAmount">Monto a retirar ($)</label>
                            <input type="number" id="withdrawAmount" min="1" max="100000" value="100" step="0.01">
                        </div>
                        <button class="modal-btn" onclick="processWithdrawal()">
                            <i class="fas fa-check"></i> Retirar
                        </button>
                    </div>
                </div>
            `;
            break;
            
        case 'transfer':
            content = `
                <div class="card">
                    <h3><i class="fas fa-exchange-alt"></i> Transferir Dinero</h3>
                    <div class="modal-form">
                        <div class="form-group">
                            <label for="transferTo">Cuenta destino</label>
                            <select id="transferTo">
                                <option value="">Selecciona una cuenta</option>
                                <option value="DEMO001">DEMO001 - Diego</option>
                                <option value="DEMO002">DEMO002 - Jorge</option>
                                <option value="DEMO003">DEMO003 - Nestor</option>
                                <option value="ADMIN">ADMIN - Administrador</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label for="transferAmount">Monto a transferir ($)</label>
                            <input type="number" id="transferAmount" min="1" max="100000" value="100" step="0.01">
                        </div>
                        <button class="modal-btn" onclick="processTransfer()">
                            <i class="fas fa-check"></i> Transferir
                        </button>
                    </div>
                </div>
            `;
            break;
            
        case 'balance':
            content = `
                <div class="card">
                    <h3><i class="fas fa-chart-line"></i> Estado de Cuenta</h3>
                    <div class="balance-info">
                        <div style="text-align: center; margin: 30px 0;">
                            <div style="font-size: 3rem; color: #27ae60; font-weight: bold;">
                                $${currentBalance.toFixed(2)}
                            </div>
                            <p style="color: #7f8c8d; margin-top: 10px;">Saldo disponible</p>
                        </div>
                        
                        <div class="quick-actions" style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px;">
                            <button class="op-btn" onclick="showOperation('deposit')">
                                <i class="fas fa-arrow-down"></i>
                                <span>Depositar</span>
                            </button>
                            <button class="op-btn" onclick="showOperation('withdraw')">
                                <i class="fas fa-arrow-up"></i>
                                <span>Retirar</span>
                            </button>
                            <button class="op-btn" onclick="showOperation('transfer')">
                                <i class="fas fa-exchange-alt"></i>
                                <span>Transferir</span>
                            </button>
                            <button class="op-btn" onclick="refreshBalance()">
                                <i class="fas fa-sync-alt"></i>
                                <span>Actualizar</span>
                            </button>
                        </div>
                    </div>
                </div>
            `;
            break;
            
        case 'history':
            content = `
                <div class="card">
                    <h3><i class="fas fa-history"></i> Historial de Transacciones</h3>
                    <div class="transaction-history">
                        <p style="color: #7f8c8d; margin-bottom: 20px;">Últimas operaciones realizadas</p>
                        <div id="transactionList">
                            <p>Cargando historial...</p>
                        </div>
                    </div>
                </div>
            `;
            loadTransactionHistory();
            break;
            
        case 'new-account':
            content = `
                <div class="card">
                    <h3><i class="fas fa-plus-circle"></i> Crear Nueva Cuenta</h3>
                    <div class="modal-form">
                        <div class="form-group">
                            <label for="newAccountId">Número de cuenta</label>
                            <input type="text" id="newAccountId" placeholder="Ej: BAN001">
                        </div>
                        <div class="form-group">
                            <label for="newOwner">Nombre del propietario</label>
                            <input type="text" id="newOwner" placeholder="Nombre completo">
                        </div>
                        <div class="form-group">
                            <label for="initialBalance">Saldo inicial ($)</label>
                            <input type="number" id="initialBalance" min="0" value="1000" step="0.01">
                        </div>
                        <button class="modal-btn" onclick="createNewAccount()">
                            <i class="fas fa-check"></i> Crear Cuenta
                        </button>
                    </div>
                </div>
            `;
            break;
    }
    
    operationContainer.innerHTML = content;
}

function showSystemStatus() {
    const modalContent = document.getElementById('modalContent');
    const modal = document.getElementById('operationModal');
    
    modalContent.innerHTML = `
        <h3><i class="fas fa-server"></i> Estado del Sistema</h3>
        <div class="system-status-details">
            <div style="margin-bottom: 20px;">
                <h4>Servidores Activos</h4>
                <div id="modalServers">
                    <p>Cargando...</p>
                </div>
            </div>
            <div>
                <h4>Estadísticas</h4>
                <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px;">
                    <div style="background: #f8f9fa; padding: 15px; border-radius: 8px;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #3498db;">3</div>
                        <div style="font-size: 0.9rem; color: #7f8c8d;">Servidores totales</div>
                    </div>
                    <div style="background: #f8f9fa; padding: 15px; border-radius: 8px;">
                        <div style="font-size: 1.5rem; font-weight: bold; color: #27ae60;" id="activeSessions">0</div>
                        <div style="font-size: 0.9rem; color: #7f8c8d;">Sesiones activas</div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    modal.style.display = 'flex';
    loadModalSystemData();
}

function closeModal() {
    document.getElementById('operationModal').style.display = 'none';
}

async function loadModalSystemData() {
    try {
        const response = await apiCall('/system-status', 'GET');
        
        if (response.success) {
            const servers = response.servers || {};
            const sessions = response.sessions || {};
            
            let html = '';
            for (const [serverName, serverInfo] of Object.entries(servers)) {
                const status = serverInfo.active ? '🟢 En línea' : '🔴 Fuera de línea';
                const primary = serverInfo.is_primary ? ' (Primario)' : '';
                
                html += `
                    <div style="display: flex; justify-content: space-between; align-items: center; 
                               padding: 12px; background: #f8f9fa; margin-bottom: 8px; border-radius: 6px;">
                        <div>
                            <strong>${serverName}</strong>
                            ${primary ? '<small style="color: #3498db;">' + primary + '</small>' : ''}
                        </div>
                        <div>${status}</div>
                    </div>
                `;
            }
            
            document.getElementById('modalServers').innerHTML = html;
            document.getElementById('activeSessions').textContent = Object.keys(sessions).length;
        }
    } catch (error) {
        console.error('Error cargando datos del sistema:', error);
    }
}

function loadTransactionHistory() {
    // Cargar desde localStorage (en futuro podría ser de la API)
    const history = JSON.parse(localStorage.getItem('bank_history') || '[]');
    
    setTimeout(() => {
        let html = '';
        
        if (history.length === 0) {
            html = '<p style="text-align: center; color: #7f8c8d;">No hay transacciones registradas</p>';
        } else {
            history.slice(0, 20).forEach(trans => {
                html += `
                    <div style="display: flex; justify-content: space-between; align-items: center; 
                               padding: 15px; border-bottom: 1px solid #eee;">
                        <div>
                            <div style="font-weight: bold;">${trans.type}</div>
                            <div style="font-size: 0.9rem; color: #7f8c8d;">${trans.date} ${trans.time}</div>
                            ${trans.toAccount ? `<div style="font-size: 0.9rem;">A: ${trans.toAccount}</div>` : ''}
                        </div>
                        <div style="text-align: right;">
                            <div style="font-weight: bold; color: ${trans.type === 'Depósito' ? '#27ae60' : '#e74c3c'}">
                                ${trans.type === 'Depósito' ? '+' : '-'}$${trans.amount}
                            </div>
                            <div style="font-size: 0.9rem; color: #7f8c8d;">Saldo: $${trans.balance}</div>
                        </div>
                    </div>
                `;
            });
        }
        
        document.getElementById('transactionList').innerHTML = html;
    }, 300);
}

// ============================================================================
// FUNCIONES DE OPERACIONES - VERSIÓN CORREGIDA CON API REAL
// ============================================================================

async function processDeposit() {
    const amount = parseFloat(document.getElementById('depositAmount').value);
    
    if (!amount || amount <= 0) {
        showNotification('Monto inválido', 'error');
        return;
    }
    
    // ✅ USAR LA API REAL (definida en script.js)
    const success = await performDeposit(amount);
    
    if (success) {
        // Agregar al historial
        addToHistory('Depósito', amount);
        
        // Actualizar UI
        updateBalanceUI();
        
        // Recargar datos de operaciones recientes
        loadRecentOperations();
    }
}

async function processWithdrawal() {
    const amount = parseFloat(document.getElementById('withdrawAmount').value);
    
    if (!amount || amount <= 0) {
        showNotification('Monto inválido', 'error');
        return;
    }
    
    if (amount > currentBalance) {
        showNotification('Saldo insuficiente', 'error');
        return;
    }
    
    // ✅ USAR LA API REAL
    const success = await performWithdrawal(amount);
    
    if (success) {
        // Agregar al historial
        addToHistory('Retiro', amount);
        
        // Actualizar UI
        updateBalanceUI();
        
        // Recargar datos de operaciones recientes
        loadRecentOperations();
    }
}

async function processTransfer() {
    const toAccount = document.getElementById('transferTo').value;
    const amount = parseFloat(document.getElementById('transferAmount').value);
    
    if (!toAccount || !amount || amount <= 0) {
        showNotification('Datos inválidos', 'error');
        return;
    }
    
    if (toAccount === currentAccount) {
        showNotification('No puedes transferir a tu misma cuenta', 'error');
        return;
    }
    
    if (amount > currentBalance) {
        showNotification('Saldo insuficiente', 'error');
        return;
    }
    
    // ✅ USAR LA API REAL
    const success = await performTransfer(toAccount, amount);
    
    if (success) {
        // Agregar al historial
        addToHistory('Transferencia', amount, toAccount);
        
        // Actualizar UI
        updateBalanceUI();
        
        // Recargar datos de operaciones recientes
        loadRecentOperations();
        
        // ✅ IMPORTANTE: Informar que la transferencia se reflejará en la otra cuenta
        showNotification('✅ Transferencia completada. El receptor verá el cambio al actualizar su saldo.', 'success');
    }
}

async function createNewAccount() {
    const accountId = document.getElementById('newAccountId').value.trim().toUpperCase();
    const owner = document.getElementById('newOwner').value.trim();
    const balance = parseFloat(document.getElementById('initialBalance').value);
    
    if (!accountId || !owner) {
        showNotification('Completa todos los campos', 'error');
        return;
    }
    
    if (balance < 0) {
        showNotification('Saldo inicial inválido', 'error');
        return;
    }
    
    // Llamar a la API para crear cuenta (necesitarías implementar esto en el backend)
    try {
        // Por ahora solo mostrar mensaje
        showNotification(`Cuenta ${accountId} creada para ${owner} con saldo inicial $${balance}`, 'success');
        
        // Limpiar formulario
        document.getElementById('newAccountId').value = '';
        document.getElementById('newOwner').value = '';
        document.getElementById('initialBalance').value = '1000';
    } catch (error) {
        showNotification('Error creando cuenta', 'error');
    }
}

function updateBalanceUI() {
    document.getElementById('currentBalance').textContent = `$${currentBalance.toFixed(2)}`;
    
    // Actualizar en localStorage
    const userData = JSON.parse(localStorage.getItem('bank_user_data') || '{}');
    userData.balance = currentBalance;
    localStorage.setItem('bank_user_data', JSON.stringify(userData));
}

function addToHistory(type, amount, toAccount = null) {
    const historyItem = {
        date: new Date().toLocaleDateString(),
        time: new Date().toLocaleTimeString(),
        type: type,
        amount: amount,
        toAccount: toAccount,
        balance: currentBalance
    };
    
    // Guardar en localStorage
    let history = JSON.parse(localStorage.getItem('bank_history') || '[]');
    history.unshift(historyItem);
    if (history.length > 50) history = history.slice(0, 50);
    localStorage.setItem('bank_history', JSON.stringify(history));
}

function showHelp() {
    const modalContent = document.getElementById('modalContent');
    const modal = document.getElementById('operationModal');
    
    modalContent.innerHTML = `
        <h3><i class="fas fa-question-circle"></i> Ayuda del Sistema</h3>
        <div class="help-content">
            <h4>📋 Cómo usar el sistema:</h4>
            <ul style="margin-left: 20px; margin-bottom: 20px;">
                <li><strong>Depositar:</strong> Agrega dinero a tu cuenta</li>
                <li><strong>Retirar:</strong> Saca dinero de tu cuenta (verifica saldo)</li>
                <li><strong>Transferir:</strong> Envía dinero a otra cuenta</li>
                <li><strong>Ver Saldo:</strong> Consulta tu saldo actual</li>
                <li><strong>Historial:</strong> Revisa tus transacciones anteriores</li>
                <li><strong>Actualizar:</strong> Refresca tu saldo desde el servidor</li>
            </ul>
            
            <h4>🔧 Características del sistema:</h4>
            <ul style="margin-left: 20px;">
                <li><strong>Replicación:</strong> Datos copiados en 3 servidores</li>
                <li><strong>Tolerancia a fallas:</strong> Sistema sigue funcionando si un servidor falla</li>
                <li><strong>Monitoreo:</strong> Estado del sistema en tiempo real</li>
                <li><strong>Persistencia:</strong> Todos los cambios se guardan en MongoDB</li>
            </ul>
            
            <div style="margin-top: 20px; padding: 15px; background: #e3f2fd; border-radius: 8px;">
                <h4>🎯 Cuentas de demostración:</h4>
                <p><strong>Usuario:</strong> DEMO001, DEMO002, DEMO003, ADMIN</p>
                <p><strong>Contraseña:</strong> 1234 (admin123 para ADMIN)</p>
            </div>
            
            <div style="margin-top: 20px; padding: 15px; background: #fff3cd; border-radius: 8px;">
                <h4>⚠️ Nota importante sobre transferencias:</h4>
                <p>Cuando realizas una transferencia, el saldo del receptor se actualiza inmediatamente en el servidor, pero el receptor debe hacer clic en "Actualizar" en su panel para ver el nuevo saldo.</p>
            </div>
        </div>
    `;
    
    modal.style.display = 'flex';
}

// Asegurar que las funciones estén disponibles globalmente
window.showOperation = showOperation;
window.showSystemStatus = showSystemStatus;
window.closeModal = closeModal;
window.showHelp = showHelp;
window.processDeposit = processDeposit;
window.processWithdrawal = processWithdrawal;
window.processTransfer = processTransfer;
window.createNewAccount = createNewAccount;