import base64
import io
from typing import List
from fastapi import APIRouter, BackgroundTasks, Header, Query, Request, UploadFile, File, Depends, HTTPException
from fastapi.params import Form
from fastapi.responses import StreamingResponse
from app.schemas.document_schema import DocumentOut, DocumentWithPersonOut
from app.services.document_service import get_documents_with_persons, sign_document, verify_document_file
from app.config import supabase
from app.services.blockchain_service import build_sign_send_register, get_record, verify_hash_on_chain
from app.services.qr_service import add_qr_to_pdf
from app.utils.dependencies_utils import get_current_user_id
from app.utils.response_utils import success_response
from app.utils.audit_utils import log_action
from app.utils.roles_utils import require_role

router = APIRouter()



@router.post("/sign")
async def sign_endpoint(
    doc_name: str = Form(...),
    file: UploadFile = File(...),
    current_user_id: dict = Depends(require_role(["SIGNER", "ADMIN", "SUPERUSER"])),
    request: Request = None
):
    try:
        # 1.Leer bytes del archivo subido
        file_bytes = await file.read()
        # 2. Firmar documento (metadatos) y guardar en Supabase
        result = sign_document(
            owner_user_id=current_user_id["user_id"],
            doc_name=doc_name,  
            file_bytes=file_bytes,
            mime_type=file.content_type
        )
        
        doc_hash = result["doc_hash"]
        doc_id = result["id"]
        qr_bytes = result["qr_code"]
        verify_documention_url = result["verification_url"]
        
        # 3. Insertar QR visual en el PDF en memoria
        pdf_with_qr_bytes = add_qr_to_pdf(file_bytes, qr_bytes)
        
        # 4. Codificar PDF final en base 64 para devolverlo
        pdf_with_qr_base64 = base64.b64encode(pdf_with_qr_bytes).decode('utf-8')
        
        # 5. Registrar hash en blockchain
        blockchain_result = build_sign_send_register(doc_hash)
        
        # 6. Actualizar docuemnto en Supabase con datos de blockchain
        supabase.from_("documents").update({
            "tx_hash": blockchain_result["tx_hash"],
            "blockchain_network": blockchain_result["blockchain_network"],
            "block_number": blockchain_result["block_number"]
        }).eq("id", doc_id).execute()
        
        #7. Auditoria
        log_action(
            user_id=current_user_id["user_id"],
            action="SIGN",
            entity_type="DOCUMENT",
            entity_id=doc_id,
            description=f"Documento '{doc_name}' firmado y registrado en blockchain",
            ip_address=request.client.host if request else "N/A"
        )
        

        return StreamingResponse(
            io.BytesIO(pdf_with_qr_bytes), 
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={doc_name}_firmado.pdf"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/verify-document")
async def verify_document_file_endpoint(file: UploadFile = File(...)):
    try:
        file_bytes = await file.read()

        result = verify_document_file(file_bytes)

        return success_response(
            message="Verificación completada",
            data=result
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


    try:
        # 1. Buscar el documento en Supabase
        response = supabase.table("documents").select("*").eq("id", doc_id).single().execute()
        if not response.data:
            raise HTTPException(status_code=404, detail="Documento no encontrado")

        document = response.data

        # 2. Validar que pertenece al usuario actual
        if document["owner_user_id"] != current_user_id:
            raise HTTPException(status_code=403, detail="No tienes acceso a este documento")

        # 3. Consultar en blockchain
        from app.services.blockchain_service import verify_hash_on_chain
        exists_on_chain = verify_hash_on_chain(document["doc_hash"])

        # 4. Responder con info
        return {
            "doc_id": document["id"],
            "doc_name": document["doc_name"],
            "doc_hash": document["doc_hash"],
            "tx_hash": document.get("tx_hash"),
            "block_number": document.get("block_number"),
            "blockchain_network": document.get("blockchain_network"),
            "exists_on_chain": exists_on_chain
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

        
@router.get("/record", response_model=List[DocumentOut])
async def list_persons():
    try:
        return get_record()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.get("/documents_with_persons", response_model=List[DocumentWithPersonOut])
async def list_documents_with_persons():
    try:
        return get_documents_with_persons()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    