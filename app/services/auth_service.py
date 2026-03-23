import os
from fastapi import HTTPException
from passlib.context import CryptContext
#from app.config import supabase
from app.config import get_supabase

FRONTEND_URL = os.getenv("FRONTEND_URL")

def forgot_password_service(email: str):
    try:
        get_supabase().auth.reset_password_for_email(
            email,
            {
                "redirect_to": f"{FRONTEND_URL}/reset-password"
            }
        )
        return {"message": "Si el usuario existe, recibirás un correo."}
    except:
        return {"message": "Si el usuario existe, recibirás un correo."}
    
def update_password_service(access_token: str, new_password: str):
    try:
        supabase = get_supabase()

        # Setear sesión manualmente
        supabase.auth.set_session(access_token, None)

        response = supabase.auth.update_user({
            "password": new_password
        })

        return {"message": "Contraseña actualizada correctamente."}

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error al actualizar la contraseña: {e}")