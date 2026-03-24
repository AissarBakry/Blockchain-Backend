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


def build_qr(data: str):


    qr = qrcode.make(data)

    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")

    qr_bytes = buffer.getvalue()
    qr_base64 = base64.b64encode(qr_bytes).decode("utf-8")

    return qr_bytes, qr_base64

def add_qr_to_pdf(pdf_bytes: bytes, qr_bytes: bytes) -> bytes:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    writer = PdfWriter()

    for page in reader.pages:
        packet = io.BytesIO()
        can = canvas.Canvas(packet, pagesize=letter)

        # ✅ Convertir bytes a imagen válida
        qr_image = ImageReader(io.BytesIO(qr_bytes))

        # Dibujar QR
        can.drawImage(qr_image, x=450, y=50, width=100, height=100)

        can.save()

        packet.seek(0)
        overlay_pdf = PdfReader(packet)
        page.merge_page(overlay_pdf.pages[0])

        writer.add_page(page)

    output = io.BytesIO()
    writer.write(output)

    return output.getvalue()