from fastapi import HTTPException, Header
from app.config import supabase

def get_current_user_id(authorization: str = Header(...)):
    try:
        scheme, token = authorization.split()
        
        if scheme.lower() != "bearer":
            raise ValueError("Formato inválido")

        user = supabase.auth.get_user(token)  # <-- consulta al Auth de Supabase
        
        if not user or not user.user:
            raise HTTPException(status_code=401, detail="Usuario no autenticado")
        
        user_id = str(user.user.id)  # <-- auth.users.id real
        
        #Obtener roles
        roles_result = (
            supabase
            .table("user_roles")
            .select("roles(name)")
            .eq("user_id", user_id)
            .execute()
        )
        roles = []
        if roles_result.data:
            roles = [r["roles"]["name"] for r in roles_result.data]
        return{
            "user_id": user_id,
            "roles": roles
        }
        
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token inválido: {str(e)}")