# blockchain_service.py
from web3 import Web3
import json
import os
from app.config import get_supabase
from fastapi import HTTPException

# Conexión a Polygon Mumbai (testnet)
w3 = Web3(Web3.HTTPProvider(os.getenv("POLYGON_RPC_URL")))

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
PRIVATE_KEY = os.getenv("PRIVATE_KEY")

def get_last_hash() -> str:
    """
    Obtiene el hash del último documento firmado en Supabase.
    """
    response = (
        get_supabase()
        .from_("documents")
        .select("id, doc_hash, created_at" )
        .order("created_at", desc=True)  # Orden descendente por ID
        .limit(1)                # Solo el primero (último registrado)
        .execute()
    )
    
    if response.data and len(response.data) > 0:
        last_doc = response.data[0]
        print(f"Último documento ID: {last_doc['id']}")
        return last_doc["doc_hash"]
        
    else:
        raise ValueError("No se encontró ningún documento firmado.")

#print(f"Hash del último documento: {get_last_hash()}")
#hash_document = get_last_hash()
def build_sign_send_register_wrapper():
    hash_document = get_last_hash()
    return build_sign_send_register(hash_document)
#hash_document = build_sign_send_register_wrapper()

def build_sign_send_register(hash_document):
    """Registrar documento en la blockchain y devuelve información de la transacción"""
    if not hash_document:
        raise ValueError("El hash del documento es None")
    #Crear una cuenta desde la clave privada
    account = w3.eth.account.from_key(PRIVATE_KEY)
    nonce = w3.eth.get_transaction_count(account.address)
    
    hash_bytes = Web3.to_bytes(hexstr=hash_document) 
    
    txn = contract.functions.registerDocument(hash_bytes).build_transaction({
        'from': account.address,
        'nonce': nonce,
        'gas': 100000,
        'gasPrice': w3.to_wei('50', 'gwei'),
        'chainId':1337
    })

    #Firmar y enviar la transacción
    signed_txn = w3.eth.account.sign_transaction(txn,PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
    
    # Esperar la confirmación de la transacción
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
    return {
        "tx_hash": w3.to_hex(tx_hash),
        "blockchain_network": "polygon-mumbai",
        "block_number": tx_receipt.blockNumber
    }


def verify_hash_on_chain(doc_hash: str) -> bool:
    """Verifica si el hash existe en la blockchain"""
    
    doc_hash = doc_hash.strip()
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