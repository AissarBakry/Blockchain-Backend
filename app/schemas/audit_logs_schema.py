from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from uuid import UUID

class AuditLogSchema(BaseModel):
    id: UUID
    user_id: Optional[UUID]
    action: str
    entity_type: str
    entity_id: Optional[UUID]
    description: Optional[str]
    ip_address: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True