#!/usr/bin/env python3
"""
Script para verificar saldos en MongoDB
"""

import pymongo
from config import MONGO_HOST, MONGO_PORT, get_servers

def check_all_balances():
    """Verificar saldos de todas las cuentas en todas las bases de datos"""
    print("\n" + "="*60)
    print("💰 VERIFICACIÓN DE SALDOS EN MONGODB")
    print("="*60)
    
    client = pymongo.MongoClient(MONGO_HOST, MONGO_PORT)
    
    for server_config in get_servers():
        db_name = server_config['db_name']
        db = client[db_name]
        
        print(f"\n🗄️ Base de datos: {db_name}")
        print("-"*40)
        
        accounts = list(db.accounts.find({}, {"_id": 0, "account_id": 1, "owner": 1, "balance": 1}))
        
        for account in accounts:
            print(f"   {account.get('account_id')}: {account.get('owner')} - ${account.get('balance', 0):,.2f}")
        
        if not accounts:
            print("   ❌ No hay cuentas en esta base de datos")
    
    client.close()
    print("\n" + "="*60)

if __name__ == "__main__":
    check_all_balances()