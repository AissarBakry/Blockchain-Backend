import io, base64
from datetime import datetime
import os

from web3 import Web3
from app.config import get_supabase, supabase
from app.services.hashing_service import sha256_hex, generate_csv_from_hash
from fastapi import HTTPException
from app.services.qr_service import build_qr
from app.services.blockchain_service import build_sign_send_register, verify_hash_on_chain
from dotenv import load_dotenv


load_dotenv()
FRONTEND_URL = os.getenv("FRONTEND_URL")
# en producción cambia al dominio real
supabase = get_supabase()  # Obtener instancia de Supabase para usar en este servicio

def sign_document(owner_user_id: str, doc_name: str, file_bytes: bytes, mime_type: str):
    """
    Firmado de documento (solo metadatos, no se guarda el archivo).
    """
    # 1. Calcular hash
    doc_hash = sha256_hex(file_bytes)
    
    print("HASH GENERADO:", doc_hash)
    
    if not doc_hash:
        raise ValueError("No se pudo calcular el hash del documento")

    csv_code = generate_csv_from_hash(doc_hash)
    # 2. Generar verification_url
    verification_url = f"{FRONTEND_URL}/validate-document?hash={doc_hash}"
    #verification_url = f"{FRONTEND_URL}/validate-document?csv={csv_code}"
    # 2.1 Generar QR en base64
    qr_bytes, qr_base64 = build_qr(verification_url)

    # 3. Preparar payload para DB
    payload = {
        "owner_user_id": owner_user_id,
        "doc_name": doc_name,
        "doc_hash": doc_hash,
        "mime_type": mime_type,
        "byte_size": len(file_bytes),
        "verification_url": verification_url,
        "signed_at": datetime.utcnow().isoformat(),
        "created_at": datetime.utcnow().isoformat(),
        "qr_code": qr_base64,
        "csv_code": csv_code,
    }

    # 4. Insertar en Supabase
    res = supabase.from_("documents").insert(payload).execute()
    
    if not res.data:
        raise RuntimeError("No se pudo insertar el documento en Supabase")
    
    result = res.data[0]
    
    try:
        print("ENVIANDO A BLOCKCHAIN...", doc_hash)

        blockchain_result = build_sign_send_register(doc_hash)

        # 6. Guardar TX en BD
        supabase.from_("documents").update({
            "tx_hash": blockchain_result["tx_hash"],
            "block_number": blockchain_result["block_number"]
        }).eq("id", result["id"]).execute()

    except Exception as e:
        print("⚠️ Error en blockchain:", str(e))
        blockchain_result = None

    result["blockchain"] = blockchain_result
    result["qr_bytes"] = qr_bytes

    
    return result # devuelve el registro recién creado

def normalize_hash(doc_hash: str):
    return doc_hash.replace("0x", "").lower()

def verify_document_file(file_bytes: bytes, hash_from_qr: str):
    
    print("HASH RECIBIDO PARA VERIFICAR:", hash_from_qr)
    # 1. Calcular hash exacto del archivo
    doc_hash = sha256_hex(file_bytes)  # SIN 0x
    print("HASH A VERIFICAR:", doc_hash)

    # 2. Buscar en DB con hash EXACTO
    db_response = supabase.table("documents").select("*").eq("doc_hash", doc_hash).execute()
    document = db_response.data[0] if db_response.data else None
    print("DOCUMENTO ENCONTRADO EN DB:", document)

    # 3. Consultar blockchain SOLO si existe en DB
    exists_on_chain = False
    if document:
        #blockchain_hash = doc_hash  # para blockchain
        blockchain_hash = hash_from_qr
        try:
            exists_on_chain = verify_hash_on_chain(blockchain_hash)
        except Exception as e:
            print("⚠️ Error al verificar en blockchain:", e)
            exists_on_chain = False

    return {
        "doc_hash": doc_hash,
        "exists_in_database": document is not None,
        "exists_on_blockchain": exists_on_chain,
        "document": document
    }

def get_documents_with_persons():
    #result = supabase.from_("documents").select("*, person(*)").execute()
    result= (
        supabase
        .from_("documents_with_persons")  # Usar la vista creada en Supabase
        .select("*")
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="No se encontraron documentos")
    return result.data

def verify_document_by_csv(csv_code: str):
    """
    Permite validar un documento digitando manualmente el Código Seguro de Verificación.
    """
    # 1. Buscar en DB mediante el código CSV ingresado
    db_response = supabase.table("documents").select("*").eq("csv_code", csv_code).execute()
    document = db_response.data[0] if db_response.data else None

    if not document:
        return {
            "csv_code": csv_code,
            "exists_in_database": False,
            "exists_on_blockchain": False,
            "document": None
        }
        
    # 2. Consultar blockchain SOLO si el CSV existe en la base de datos
    exists_on_chain = False
    try:
        # Se usa el doc_hash almacenado para validar contra Polygon
        exists_on_chain = verify_hash_on_chain(document["doc_hash"])
    except Exception as e:
        print("⚠️ Error al verificar en blockchain:", e)
        exists_on_chain = False

    return {
        "csv_code": csv_code,
        "exists_in_database": True,
        "exists_on_blockchain": exists_on_chain,
        "firmado": document["signed_at"],
        "document": document
    }

