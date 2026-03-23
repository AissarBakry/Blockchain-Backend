# app/services/qr_service.py
import io, base64
from tkinter import Image
from pypdf import PdfReader, PdfWriter
import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from PIL import Image



def build_qr(data: str):
    import qrcode
    import io
    import base64

    qr = qrcode.make(data)

    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")

    qr_bytes = buffer.getvalue()
    qr_base64 = base64.b64encode(qr_bytes).decode()

    return qr_bytes, qr_base64

def add_qr_to_pdf(original_pdf_bytes: bytes, qr_base64: str) -> bytes:
    """
    Inserta un QR (en base64) en la esquina inferior derecha del PDF.
    Lo incrusta en todas las páginas del documento.
    Devuelve el nuevo PDF en bytes.
    """
    # Decodificar QR base64
    qr_bytes = base64.b64decode(qr_base64)
    qr_image = Image.open(io.BytesIO(qr_bytes))

    # Leer el PDF original
    original_pdf = PdfReader(io.BytesIO(original_pdf_bytes))
    writer = PdfWriter()

    # Recorremos todas las páginas
    for page in original_pdf.pages:
        # Obtener tamaño de la página actual
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)

        # Crear un PDF temporal (overlay)
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=(width, height))

        # Tamaño del QR (ajustable)
        qr_width = 1 * inch
        qr_height = 1 * inch

        # Posición en la esquina inferior derecha
        margin = 0.5 * inch
        x = width - qr_width - margin
        y = margin

        # Dibujar imagen QR en el PDF temporal
        can.drawInlineImage(qr_image, x, y, qr_width, qr_height)
        can.save()

        # Mover puntero del PDF temporal
        packet.seek(0)
        qr_pdf = PdfReader(packet)

        # Combinar la página original con el QR
        page.merge_page(qr_pdf.pages[0])
        writer.add_page(page)

    # Exportar resultado
    output = io.BytesIO()
    writer.write(output)
    output.seek(0)

    return output.read()
