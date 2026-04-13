import base64
import io
from typing import List

from fastapi import APIRouter, BackgroundTasks, Header, Query, Request, UploadFile, File, Depends, HTTPException
from fastapi.params import Form
from fastapi.responses import StreamingResponse
from app.schemas.document_schema import DocumentOut, DocumentWithPersonOut
from app.services.document_service import get_documents_with_persons, sign_document, verify_document_by_csv, verify_document_file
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
        qr_bytes = result["qr_bytes"]
        verify_documention_url = result["verification_url"]
        csv_code = result["csv_code"]
        
        # 3. Insertar QR visual en el PDF en memoria
        pdf_with_qr_bytes = add_qr_to_pdf(
            pdf_bytes=file_bytes, 
            qr_bytes=qr_bytes,
            csv_code=csv_code,
            verification_url=verify_documention_url
        )
        
        # 4. Codificar PDF final en base 64 para devolverlo
        pdf_with_qr_base64 = base64.b64encode(pdf_with_qr_bytes).decode('utf-8')
            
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
        error_str = str(e)
        # Manejo específico para el error de CSV duplicado (Código PostgreSQL 23505)
        if "23505" in error_str and "documents_csv_code_key" in error_str:
            raise HTTPException(
                status_code=409, # 409 Conflict es el código HTTP correcto para duplicados
                detail="Este documento ya ha sido firmado y registrado en el sistema previamente."
            )
            
        # Manejo para cualquier otro error imprevisto
        raise HTTPException(
            status_code=500, 
            detail=f"Error interno del servidor: {error_str}"
        )


@router.post("/verify-document")
async def verify_document_file_endpoint(
    file: UploadFile = File(...),
    hash: str = Form(...)  # 👈 aquí recibes el hash
):
    try:
        file_bytes = await file.read()

        print("📌 Hash recibido desde frontend:", hash)

        result = verify_document_file(file_bytes, hash)

        return success_response(
            message="Verificación completada",
            data=result
        )

    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/verify-by-csv")
async def verify_document_by_csv_endpoint(
    csv_code: str ,
    request: Request = None,
):
    # UUID nulo para auditorías de intentos fallidos sin documento asociado
    nil_uuid = "00000000-0000-0000-0000-000000000000"

    try:
        print("📌 CSV recibido desde frontend:", csv_code)

        result = verify_document_by_csv(csv_code)

        if not result["exists_in_database"]:
            log_action(
                user_id=None,
                action="VERIFY_FAILED",
                entity_type="DOCUMENT_CSV",
                entity_id=nil_uuid,
                description=f"Intento de verificación fallido. CSV no encontrado: {csv_code}",
                ip_address=request.client.host if request else "N/A"
            )

            return success_response(
                message="No se encontró ningún documento asociado a ese Código Seguro de Verificación.",
                data=result,
                status_code=200
            )

        log_action(
            user_id=None, # Nulo porque el portal es público
            action="VERIFY",
            entity_type="DOCUMENT",
            entity_id=result["document"]["id"],
            description=f"Documento verificado correctamente mediante CSV: {csv_code}",
            ip_address=request.client.host if request else "N/A"
        )
        
        return success_response(
            message="Verificación en blockchain completada",
            data=result
        )
    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail=str(e))

        
@router.get("/record", response_model=List[DocumentWithPersonOut])
async def list_persons():
    try:
        return get_documents_with_persons()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    

    
    
