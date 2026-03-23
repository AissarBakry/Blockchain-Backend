# app/schemas/document_schema.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID

class DocumentCreate(BaseModel):
    doc_name: str
    # file llega como UploadFile en el endpoint

class DocumentOut(BaseModel):
    id: UUID
    owner_user_id: UUID
    doc_name: str
    doc_hash: str
    mime_type: Optional[str]
    byte_size: Optional[int]
    verification_url: Optional[str]
    signed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    state: int
    tx_hash: Optional[str]
    blockchain_network: Optional[str]
    block_number: Optional[int]
    qr_code: Optional[str]  # base64 del QR

class DocumentWithPersonOut(BaseModel):
    id: str
    doc_name: str
    verification_url: str
    created_at: datetime
    state: int
    person_name: str
    person_last_name: str
    person_second_last_name: Optional[str]
    person_email: str
