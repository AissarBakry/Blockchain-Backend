from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional


class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: str
    role: str
    
    
class ForgotPasswordRequest(BaseModel):
    email: EmailStr
    
class UpdatePasswordRequest(BaseModel):
    new_password: str
    confirm_password: str
    refresh_token: str
