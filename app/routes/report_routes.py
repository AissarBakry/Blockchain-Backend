from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from app.services.report_service import generate_audit_report_pdf, generate_report_pdf, get_filtered_documents
from app.services.report_service import (
    get_report_summary,
    get_documents_last_week,
    get_signature_status
)

router = APIRouter()

@router.get("/dashboard")
def get_dashboard():
    try:
        return {
            "summary": get_report_summary(),
            "weekly": get_documents_last_week(),
            "status": get_signature_status()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/report-pdf-2")
def download_report():
    try:
        data = {
            "summary": get_report_summary(),
            "weekly": get_documents_last_week(),
            "status": get_signature_status()
        }

        pdf = generate_report_pdf(data)

        return StreamingResponse(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=reporte_firmas.pdf"
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard-data")
def get_dashboard_data(
    start_date: str = Query(None, description="Fecha de inicio (YYYY-MM-DD)"),
    end_date: str = Query(None, description="Fecha de fin (YYYY-MM-DD)"),
    search: str = Query(None, description="Término de búsqueda")
):
    try:
        # Retorna la estructura de datos JSON directamente a la interfaz
        report_data = get_filtered_documents(start_date, end_date, search)
        return report_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/report-pdf")
def download_audit_report(
    start_date: str = Query(None, description="Fecha de inicio (YYYY-MM-DD)"),
    end_date: str = Query(None, description="Fecha de fin (YYYY-MM-DD)"),
    search: str = Query(None, description="Término de búsqueda para el nombre del documento"),
    requester_id: str = Query("Sistema", description="ID del usuario que solicita el reporte")
):
    try:
        # 1. Llamar a tu función original exactamente como está.
        # Pasamos None como tercer parámetro (status_filter) para respetar los 4 argumentos originales.
        resultado = get_filtered_documents(start_date, end_date, None, search)
        
        # Como tu función termina con una coma "return filtered_docs,", Python devuelve una tupla.
        # Extraemos la lista de documentos que es el primer elemento [0].
        docs_list = resultado[0] if isinstance(resultado, tuple) else resultado
        
        # 2. Crear los contadores de resumen de forma aislada solo para el PDF
        verified_count = sum(1 for doc in docs_list if doc.get("status") == "Verificado")
        failed_count = sum(1 for doc in docs_list if doc.get("status") == "Fallido")
        
        # 3. Construir la estructura exacta que espera generate_audit_report_pdf
        report_data_pdf = {
            "data": docs_list,
            "summary": {
                "total": len(docs_list),
                "verified": verified_count,
                "failed": failed_count
            }
        }
        
        # 4. Construir cadena de metadatos para impresión
        filtros = f"Desde {start_date or 'Inicio'} hasta {end_date or 'Hoy'} | Búsqueda: {search or 'Ninguna'}"
        
        # 5. Generar PDF pasando el diccionario empaquetado
        pdf = generate_audit_report_pdf(report_data_pdf, filtros, requester_id)

        return StreamingResponse(
            pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=reporte_auditoria.pdf"
            }
        )

    except Exception as e:
        print(f"Error generando PDF: {str(e)}") # Imprime el error en la terminal para depurar
        raise HTTPException(status_code=500, detail=str(e))
