from app.config import supabase
from app.services.blockchain_service import verify_hash_on_chain
from datetime import datetime, timedelta
import io
from dateutil import parser
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime
import io

def get_report_summary():
    docs = supabase.table("documents").select("doc_hash").execute().data

    total = len(docs)
    verified = 0
    failed = 0

    for doc in docs:
        doc_hash = doc.get("doc_hash")
        
        if doc_hash and doc_hash.startswith("0x"):
            verified += 1
        else:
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
        try:
            date = parser.parse(doc["created_at"])
            day_index = date.weekday()  # 0=Lunes
            result[days[day_index]] += 1
        except Exception as e:
            print("Error parsing date:", e)
            continue
        

    return result

def get_signature_status():
    docs = supabase.table("documents").select("doc_hash").execute().data

    verified = 0
    failed = 0

    for doc in docs:
        doc_hash = doc.get("doc_hash")
        if doc_hash and doc_hash.startswith("0x"):
            verified += 1
        else:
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

    # 📌 TÍTULO
    elements.append(Paragraph("Reporte de Firmas Digitales", styles["Title"]))
    elements.append(Spacer(1, 10))

    # 📅 FECHA
    elements.append(Paragraph(
        f"Fecha de generación: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 20))

    # 📊 RESUMEN
    elements.append(Paragraph("Resumen General", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    summary = data["summary"]

    elements.append(Paragraph(f"Total de documentos: {summary['total_documents']}", styles["Normal"]))
    elements.append(Paragraph(f"Verificados: {summary['verified']}", styles["Normal"]))
    elements.append(Paragraph(f"Fallidos: {summary['failed']}", styles["Normal"]))
    elements.append(Spacer(1, 20))

    # 📈 ESTADO DE FIRMAS (TABLA)
    elements.append(Paragraph("Estado de Firmas", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    status = data["status"]

    table_data = [
        ["Estado", "Cantidad"],
        ["Verificados", status["verified"]],
        ["Fallidos", status["failed"]],
    ]

    table = Table(table_data)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 20))

    # 📅 ACTIVIDAD SEMANAL
    elements.append(Paragraph("Actividad Última Semana", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    weekly = data["weekly"]

    weekly_table_data = [["Día", "Documentos"]]

    for day, count in weekly.items():
        weekly_table_data.append([day, count])

    weekly_table = Table(weekly_table_data)
    weekly_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
    ]))

    elements.append(weekly_table)

    # 🧾 FOOTER
    elements.append(Spacer(1, 30))
    elements.append(Paragraph(
        "Sistema de Verificación de Firmas Digitales basado en Blockchain",
        styles["Italic"]
    ))

    # GENERAR PDF
    doc.build(elements)
    buffer.seek(0)

    return buffer

def generate_report_pdf_2(data):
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