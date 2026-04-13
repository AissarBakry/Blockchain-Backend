from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional

class PersonBase(BaseModel):
    name: str
    last_name: str
    second_last_name : Optional[str] = None
    phone: str

class PersonCreate(PersonBase):
    email: EmailStr
    #password: str
    role: str

class PersonUpdate(BaseModel):
    name: str
    last_name: str
    second_last_name: Optional[str] = None
    phone: str

class PersonOut(PersonBase):
    id: str
    created_at: datetime
    state: int
    email: EmailStr
    role: str

