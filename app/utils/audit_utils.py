from datetime import datetime
from supabase import create_client
import os

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def log_action(user_id: str, action: str, entity_type: str, entity_id: str = None, description: str = None, ip_address: str = None):
    try:
        supabase.table("audit_logs").insert({
            "user_id": user_id,
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "description": description,
            "ip_address": ip_address,
            "created_at": datetime.utcnow().isoformat()
        }).execute()
    except Exception as e:
        print(f"Error logging audit: {e}")
        
        
from functools import wraps
from fastapi import Request

def audit(action: str, entity_type: str, description: str = None):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request: Request = kwargs.get("request", None)
            current_user = kwargs.get("current_user", None)
            current_user_id = kwargs.get("current_user_id", None)

            user_id = None

            if current_user and isinstance(current_user, dict):
                user_id = current_user.get("user_id")
            elif current_user_id:
                user_id = current_user_id
            #user_id = kwargs.get("current_user_id", None)

            response = await func(*args, **kwargs)

            try:
                entity_id = None

                # Intentar obtener ID del resultado
                if isinstance(response, dict):
                    if "id" in response:
                        entity_id = response["id"]
                    elif "data" in response and isinstance(response["data"],dict):
                        entity_id = response["data"].get("id")
                ip_address=request.client.host if request else "N/A"

                log_action(
                    user_id=user_id,
                    action=action,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    description=f"{action} en {entity_type}",
                    ip_address=ip_address
                )
            except Exception as e:
                print(f"Audit decorator error: {e}")

            return response
        return wrapper
    return decorator