from pydantic import BaseModel

class UserRoleOut(BaseModel):
    user_id: str
    role_id: str