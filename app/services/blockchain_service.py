# blockchain_service.py
from web3 import Web3
import json
import os
from app.config import get_supabase
from fastapi import HTTPException

# Conexión a Polygon Mumbai (testnet)
w3 = Web3(Web3.HTTPProvider(os.getenv("POLYGON_RPC_URL")))

if not w3.is_connected():
    raise Exception("No se pudo conectar a la red blockchain. Verifica POLYGON_RPC_URL.")

# Cargar contrato compilado
with open("app/build/DocumentRegistry.json") as f:
    contract_json = json.load(f)

#Extraer ABI del contrato
contract_abi = contract_json["abi"]

# Dirección del contrato desplegado
contract_address = os.getenv("CONTRACT_ADDRESS")
if not Web3.is_checksum_address(contract_address):
    contract_address = Web3.to_checksum_address(contract_address)


# Crear instancia del contrato
contract = w3.eth.contract(address=contract_address, abi=contract_abi)

# Clave privada del backend desde variables de entorno
PRIVATE_KEY = os.getenv("WALLET_PRIVATE_KEY")



def build_sign_send_register(hash_document):
    """Registrar documento en la blockchain y devuelve información de la transacción"""
    if not hash_document:
        raise ValueError("Hash vacío")

    if not hash_document.startswith("0x"):
        hash_document = "0x" + hash_document

    if len(hash_document) != 66:
        raise ValueError(f"❌ Hash inválido, longitud: {len(hash_document)}")
    
    #Crear una cuenta desde la clave privada
    account = w3.eth.account.from_key(PRIVATE_KEY)
    nonce = w3.eth.get_transaction_count(account.address, 'pending')
    
    hash_bytes = Web3.to_bytes(hexstr=hash_document) 
    
    txn = contract.functions.registerDocument(hash_bytes).build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 200000,
        'gasPrice': w3.eth.gas_price,
        'chainId': int(os.getenv("CHAIN_ID"))
    })

    #Firmar y enviar la transacción
    signed_txn = w3.eth.account.sign_transaction(txn,PRIVATE_KEY)
    
    print("🚀 Enviando transacción...")
    
    tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
    
    tx_hash_hex = w3.to_hex(tx_hash)
    
    print("TX HASH:", tx_hash_hex)
    
    # Esperar la confirmación de la transacción
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    
    print("✅ Confirmada en bloque:", tx_receipt.blockNumber)
    
    return {
        "tx_hash": tx_hash_hex,
        "block_number": tx_receipt.blockNumber
    }


def verify_hash_on_chain(doc_hash: str) -> bool:
    """Verifica si el hash existe en la blockchain"""
    
    if not doc_hash:
        return False
    #Asegurarse de que empiece con 0x
    if not doc_hash.startswith("0x"):
        doc_hash = "0x" + doc_hash
        
    # convertir a bytes32
    if len(doc_hash) != 66:
        raise ValueError("El hash del documento debe tener 66 caracteres (0x + 64 hexadecimales)")
    
    hash_bytes = Web3.to_bytes(hexstr=doc_hash)
    
    return contract.functions.verifyDocument(hash_bytes).call()

def get_record():
    #result = supabase.from_("person").select("*").execute()
    result= (
        get_supabase()
        .from_("documents")  
        .select("*")
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="No se encontraron documentos")
    return result.data