from pydantic import BaseModel

class RoleOut(BaseModel):
    id: str
    name: str
    
class RoleCreate(BaseModel):
    name: str