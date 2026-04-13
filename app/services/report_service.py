from app.config import supabase
from app.services.blockchain_service import verify_hash_on_chain
from datetime import datetime, timedelta
import io
from dateutil import parser
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER

def get_report_summary():
    docs = supabase.table("documents").select("doc_hash").execute().data
    logs = supabase.table("audit_logs").select("action").in_("action", ["VERIFY", "VERIFY_FAILED"]).execute().data
    
    total = len(docs)
    verified = 0
    failed = 0

    for log in logs:
        action = log.get("action")
        
        if action == "VERIFY":
            verified += 1
        elif action == "VERIFY_FAILED":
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
    # Consultamos solo la columna 'action' de la tabla 'audit_logs' para optimizar la descarga de datos
    logs = supabase.table("audit_logs").select("action").in_("action", ["VERIFY", "VERIFY_FAILED"]).execute().data

    verified = 0
    failed = 0

    for log in logs:
        action = log.get("action")
        
        if action == "VERIFY":
            verified += 1
        elif action == "VERIFY_FAILED":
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

def get_audit_logs(start_date=None, end_date=None, action_type=None):
    # Consulta a la tabla audit_logs vista en el esquema
    query = supabase.table("audit_logs").select("*")

    if start_date:
        query = query.gte("created_at", start_date)
    if end_date:
        query = query.lte("created_at", end_date)
    if action_type:
        query = query.eq("action", action_type)

    response = query.order("created_at", desc=True).execute()
    return response.data

def get_filtered_documents(start_date=None, end_date=None, status_filter=None, search_term=None):
    # Se consulta la tabla documents observada en el esquema
    query = supabase.table("vw_documents_report").select(
        "id, doc_name, created_at, doc_hash, owner_name, csv_code")
    logs = supabase.table("audit_logs").select("action").in_("action", ["VERIFY", "VERIFY_FAILED"]).execute().data
    
    if start_date:
        query = query.gte("created_at", start_date)
    if end_date:
        query = query.lte("created_at", end_date)
    if search_term:
        query = query.ilike("doc_name", f"%{search_term}%")

    response = query.execute()
    docs = response.data

    filtered_docs = []
    verified_count = 0
    failed_count = 0
    

    for doc in docs:
        doc_hash = doc.get("doc_hash")
        # Se mantiene la lógica original de verificación
        is_verified = bool(doc_hash and doc_hash.startswith("0x"))

        if status_filter == "verificados" and not is_verified:
            continue
        if status_filter == "fallidos" and is_verified:
            continue

        doc["status"] = "Verificado" if is_verified else "Fallido"
        filtered_docs.append(doc)

        if is_verified:
            verified_count += 1
        else:
            failed_count += 1

    return filtered_docs,
    
def generate_audit_report_pdf(report_data, filters_applied, requester_id="Sistema"):
    buffer = io.BytesIO()
    # Se ajustan los márgenes para un diseño más limpio
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    elements = []

    # --- ESTILOS PERSONALIZADOS ---
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor("#2C3E50"), spaceAfter=5
    )
    subtitle_style = ParagraphStyle(
        'CustomSubtitle', parent=styles['Heading2'], fontSize=13, textColor=colors.HexColor("#2980B9"), spaceAfter=10
    )
    normal_text = ParagraphStyle('NormalText', parent=styles['Normal'], fontSize=10, textColor=colors.black)
    
    footer_style = ParagraphStyle(
        'FooterStyle', parent=styles['Italic'], fontSize=9, alignment=TA_CENTER, textColor=colors.grey
    )

    # --- 📌 ENCABEZADO Y LOGO ---
    # Ruta local de la imagen proporcionada (Se debe asegurar que el archivo exista en el servidor)
    ruta_logo = "/home/aissar/Project-blockchain/blockchain-backend/app/assets/logo_blocksign.png" 
    try:
        logo = Image(ruta_logo, width=1.2*inch, height=1.2*inch)
    except Exception:
        # Fallback en caso de no encontrar la imagen
        logo = Paragraph("<b>[Logo BlockSign]</b>", normal_text)

    # Metadatos alineados a la izquierda
    header_info = [
        Paragraph("<b>Reporte Detallado de Auditoría</b>", title_style),
        Spacer(1, 5),
        Paragraph(f"<b>Fecha de generación:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}", normal_text),
        Paragraph(f"<b>Generado por ID:</b> {requester_id}", normal_text),
        Paragraph(f"<b>Filtros aplicados:</b> {filters_applied}", normal_text)
    ]

    # Tabla para posicionar Título a la izquierda y Logo a la derecha
    header_table = Table([[header_info,logo]], colWidths=[4.5*inch, 1.5*inch])
    header_table.setStyle(TableStyle([
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 20))

    # --- 📊 RESUMEN GENERAL (Horizontal) ---
    elements.append(Paragraph("Resumen de la Consulta", subtitle_style))
    summary = report_data["summary"]

    summary_data = [
        ["Total Documentos", "Firmas Verificadas", "Firmas Fallidas"],
        [summary['total'], summary['verified'], summary['failed']]
    ]
    summary_table = Table(summary_data, colWidths=[2*inch, 2*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ECF0F1")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # --- 📅 ACTIVIDAD SEMANAL (Dinámica en base a filtros) ---
    elements.append(Paragraph("Distribución por Día (Datos Filtrados)", subtitle_style))
    
    days = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    weekly_counts = {day: 0 for day in days}

    # Se calcula la distribución basándose en los datos ya filtrados de la BD
    for d in report_data["data"]:
        if d.get("created_at") and d["created_at"] != "N/A":
            try:
                date_obj = parser.parse(d["created_at"])
                day_index = date_obj.weekday()
                weekly_counts[days[day_index]] += 1
            except:
                continue

    weekly_table_data = [["Día", "Documentos Firmados"]]
    for day in days:
        weekly_table_data.append([day, weekly_counts[day]])

    weekly_table = Table(weekly_table_data, colWidths=[2*inch, 2*inch])
    weekly_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#9B59B6")), # Tono púrpura similar al dashboard
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    elements.append(weekly_table)
    elements.append(Spacer(1, 20))

    # --- 📈 TABLA DE DETALLES DE DOCUMENTOS ---
    elements.append(Paragraph("Detalle de Documentos", subtitle_style))

    table_data = [["Nombre del Documento", "Fecha", "Hash", "Estado", "Code"]]

    for d in report_data["data"]:
        doc_name = d.get("doc_name", "Sin nombre")
        created_at = d.get("created_at", "N/A")[:10]
        doc_hash = d.get("doc_hash")
        # Mostrar los primeros 6 y últimos 4 caracteres del hash para estética
        hash_display = f"{doc_hash[:6]}...{doc_hash[-4:]}" if doc_hash and len(doc_hash) > 10 else "N/A"
        status = d.get("status", "Desconocido")
        csv_code = d.get("csv_code", "N/A")
        
        table_data.append([doc_name, created_at, hash_display, status, csv_code])

    detail_table = Table(table_data, colWidths=[2*inch, 0.9*inch, 1.2*inch, 0.9*inch, 1*inch])
    detail_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1ABC9C")), # Tono turquesa similar al dashboard
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        # Filas intercaladas para mayor legibilidad
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#FDFDFD"), colors.HexColor("#F4F6F7")])
    ]))
    elements.append(detail_table)

    # --- 🧾 FOOTER ---
    elements.append(Spacer(1, 40))
    elements.append(Paragraph("Sistema de Verificación de Firmas Digitales basado en Blockchain - BlockSign", footer_style))

    doc.build(elements)
    buffer.seek(0)

    return buffer