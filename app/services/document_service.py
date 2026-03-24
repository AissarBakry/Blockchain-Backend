import io, base64
from datetime import datetime
from app.config import get_supabase, supabase
from app.services.hashing_service import sha256_hex
from fastapi import HTTPException
from app.services.qr_service import build_qr
from app.services.blockchain_service import build_sign_send_register, verify_hash_on_chain

APP_BASE = "http://127.0.0.1:8000"  # en producción cambia al dominio real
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

    # 2. Generar verification_url
    verification_url = f"{APP_BASE}/document/verify-document"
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
        "qr_code": qr_base64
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

def verify_document_file(file_bytes: bytes):
    # 1. Calcular hash del archivo
    doc_hash = sha256_hex(file_bytes)

    # 2. Buscar en base de datos
    db_response = (
        supabase
        .table("documents")
        .select("*")
        .eq("doc_hash", doc_hash)
        .execute()
    )

    document = db_response.data[0] if db_response.data else None

    # 3. Verificar en blockchain
    exists_on_chain = verify_hash_on_chain(doc_hash)

    # 4. Resultado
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


