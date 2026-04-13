# app/services/qr_service.py
import io, base64
from tkinter import Image
from pypdf import PdfReader, PdfWriter
import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader 
from PIL import Image
import qrcode
import io
import base64
from reportlab.lib.colors import black


def build_qr(data: str):

    qr = qrcode.make(data)

    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")

    qr_bytes = buffer.getvalue()
    qr_base64 = base64.b64encode(qr_bytes).decode("utf-8")

    return qr_bytes, qr_base64

def add_qr_to_pdf(pdf_bytes: bytes, qr_bytes: bytes, csv_code: str, verification_url: str) -> bytes:
    """
    Agrega el QR y el texto del CSV al documento PDF.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    writer = PdfWriter()

    for page in reader.pages:
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=letter)

        # Dibujar QR (ajuste de altura en 'y' para dar espacio al texto abajo)
        qr_image = ImageReader(io.BytesIO(qr_bytes))
        can.drawImage(qr_image, x=450, y=80, width=80, height=80)

        # Configuración de tipografía
        can.setFillColor(black)
        
        # Dibujar código CSV
        can.setFont("Helvetica-Bold", 10)
        can.drawString(450, 65, f"CSV: {csv_code}")
        
        # Dibujar instrucciones de verificación
        can.setFont("Helvetica", 8)
        can.drawString(450, 50, "Para verificar la autenticidad")
        can.drawString(450, 40, "de este documento ingrese a:")
        
        # Dibujar URL
        can.setFont("Helvetica-Oblique", 7)
        can.drawString(450, 30, verification_url)

        can.save()

        packet.seek(0)
        overlay_pdf = PdfReader(packet)
        page.merge_page(overlay_pdf.pages[0])

        writer.add_page(page)

    output = io.BytesIO()
    writer.write(output)

    return output.getvalue()