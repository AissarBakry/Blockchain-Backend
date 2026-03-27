from fastapi import APIRouter, HTTPException, Header, Request
from pydantic import BaseModel
from app.config import get_supabase
from app.schemas.auth_schema import ForgotPasswordRequest, LoginRequest, LoginResponse, UpdatePasswordRequest
from app.services.auth_service import forgot_password_service, update_password_service
from app.utils.audit_utils import log_action, audit
from supabase import create_client
import os

router = APIRouter()


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest, http_request: Request):
    supabase = get_supabase()
    try:

        response =supabase.auth.sign_in_with_password({
            "email": request.email,
            "password": request.password
        })

        if not response.user:
            raise HTTPException(status_code=400, detail="Usuario o contraseña incorrectos")

        user_id = response.user.id

        role_response = supabase.table("user_roles") \
            .select("roles(name)") \
            .eq("user_id", user_id) \
            .execute()

        user_role = role_response.data[0]["roles"]["name"]
        print("ROL DEL USUARIO:", user_role)
        #Auditoria
        log_action(
            user_id=user_id,
            action="LOGIN",
            entity_type="auth",
            description="Inicio de sesión exitoso",
            ip_address= http_request.client.host if http_request else None
        )
    
        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "user_id": str(response.user.id),
            "role": str(user_role),
            "prueba": "prueba"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/forgot-password")
@audit(action="FORGOT-PASSWORD", entity_type="AUTH", description="Solicitud de restablecimiento de contraseña")
async def forgot_password(request: ForgotPasswordRequest):
    """
    Envía un correo para restablecer la contraseña usando Supabase Auth.
    """
    return forgot_password_service(request.email)

@router.post("/update-password")
@audit(action="UPDATE_PASSWORD", entity_type="AUTH", description="Actualización de contraseña")
async def update_password(
    request: UpdatePasswordRequest,
    http_request: Request,
    authorization: str = Header(None)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token de acceso no proporcionado")

    if request.new_password != request.confirm_password:
        raise HTTPException(status_code=400, detail="Las contraseñas no coinciden")

    access_token = authorization.split(" ")[1]
    refresh_token = request.refresh_token
    result = update_password_service(access_token, request.new_password, refresh_token)

    # 🔥 AUDITORIA
    try:
        supabase = get_supabase()
        user = supabase.auth.get_user(access_token)

        log_action(
            user_id=user.user.id if user and user.user else None,
            action="UPDATE_PASSWORD",
            entity_type="auth",
            description="Usuario actualizó su contraseña",
            ip_address=http_request.client.host if http_request else None
        )
    except Exception as e:
        print(f"Audit error: {e}")

    return result