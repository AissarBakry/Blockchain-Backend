from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.services.report_service import generate_report_pdf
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

@router.get("/report-pdf")
def download_report():
    data = {
        "summary": get_report_summary(),
        "weekly": get_documents_last_week(),
        "status": get_signature_status()
    }

    pdf = generate_report_pdf(data)

    return StreamingResponse(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=reporte.pdf"}
    )
    
@router.get("/report-pdf")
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