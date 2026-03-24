from app.config import supabase
from app.services.blockchain_service import verify_hash_on_chain
from datetime import datetime, timedelta
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io
from dateutil import parser


def get_report_summary():
    docs = supabase.table("documents").select("doc_hash").execute().data

    total = len(docs)
    verified = 0
    failed = 0

    for doc in docs:
        doc_hash = doc.get("doc_hash")

        if not doc_hash:
            failed += 1
            continue

        try:
            if verify_hash_on_chain(doc_hash):
                verified += 1
            else:
                failed += 1
        except Exception as e:
            print("Error:", e)
            failed += 1

    return {
        "total_documents": total,
        "verified": verified,
        "failed": failed
    }


def get_documents_last_week():
    today = datetime.utcnow()
    week_ago = today - timedelta(days=7)

    docs = (
        supabase
        .table("documents")
        .select("created_at")
        .gte("created_at", week_ago.isoformat())
        .execute()
        .data
    )

    # Inicializar días
    days = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    result = {day: 0 for day in days}

    for doc in docs:
        date = datetime.fromisoformat(doc["created_at"].split("+")[0])
        day_index = date.weekday()  # 0=Lunes
        result[days[day_index]] += 1

    return result

def get_signature_status():
    docs = supabase.table("documents").select("doc_hash").execute().data

    verified = 0
    failed = 0

    for doc in docs:
        doc_hash = doc.get("doc_hash")

        if not doc_hash:
            failed += 1
            continue

        try:
            if verify_hash_on_chain(doc_hash):
                verified += 1
            else:
                failed += 1
        except Exception as e:
            print("Error:", e)
            failed += 1

    return {
        "verified": verified,
        "failed": failed
    }

def generate_report_pdf(data):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()

    elements = []

    elements.append(Paragraph("Reporte de Firmas Digitales", styles["Title"]))
    elements.append(Spacer(1, 20))

    elements.append(Paragraph(f"Documentos: {data['summary']['total_documents']}", styles["Normal"]))
    elements.append(Paragraph(f"Verificados: {data['summary']['verified']}", styles["Normal"]))
    elements.append(Paragraph(f"Fallidos: {data['summary']['failed']}", styles["Normal"]))

    doc.build(elements)
    buffer.seek(0)

    return buffer