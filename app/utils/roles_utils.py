from fastapi import Depends, HTTPException
from supabase import create_client
import os
from dotenv import load_dotenv
from fastapi import Depends, HTTPException

from app.utils.dependencies_utils import get_current_user_id

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_user_roles(user_id: str):
    result = (
        supabase
        .table("user_roles")
        .select("roles(name)")
        .eq("user_id", user_id)
        .execute()
    )

    if not result.data:
        return []

    return [r["roles"]["name"] for r in result.data]

#Middleware o dependencia para verificar roles proteccion
def require_role(required_role: str):
    def role_checker(user_id: str = Depends(get_current_user_id)):
        roles = get_user_roles(user_id)

        if required_role not in roles:
            raise HTTPException(status_code=403, detail="No tienes permisos")

        return user_id
    return role_checker




def require_role(required_roles: list[str]):
    def checker(current_user: dict = Depends(get_current_user_id)):
        user_roles = current_user["roles"]

        if not any(role in user_roles for role in required_roles):
            raise HTTPException(status_code=403, detail="No tienes permisos")

        return current_user

    return checker