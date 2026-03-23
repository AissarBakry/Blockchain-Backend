from fastapi import APIRouter, HTTPException, Depends
from app.config import supabase
from app.schemas.person_schema import PersonCreate, PersonOut, PersonUpdate
from app.services.person_service import create_user_and_person, get_persons, update_person, delete_person
from typing import List
from app.utils.dependencies_utils import get_current_user_id
from app.utils.response_utils import success_response
from app.utils.roles_utils import require_role
from app.utils.audit_utils import audit, log_action
from fastapi import Request


router = APIRouter()

@router.get("/get", response_model=PersonOut)
async def get_person(person_id: str):
    result = supabase.from_("person").select("*").eq("id", person_id).execute()
    if result.error or not result.data:
        raise HTTPException(status_code=404, detail=result.error.message)
    return result.data[0]

@router.post("/register")
@audit(action="CREATE_PERSON", entity_type="person", description="Registro de nueva persona")
async def register_person(
    person: PersonCreate,
    current_user: dict = Depends(require_role(["ADMIN", "SUPERUSER"])),
    request: Request = None
):
    try:
        result = create_user_and_person(person)
        return success_response(
            message="Persona y usuario creados exitosamente", 
            data=result
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/update/{person_id}")
@audit(action="UPDATE_PERSON", entity_type="person")
async def update_person_endpoint(
    person_id: str,
    person: PersonUpdate,
    request: Request,
    current_user: dict = Depends(require_role(["ADMIN", "SUPERUSER"]))
):
    try:
        result = update_person(person_id, person)
        return success_response(
            message="Persona actualizada correctamente",
            data=result
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/delete/{person_id}")
@audit(action="DELETE_PERSON", entity_type="person")
async def delete_person_endpoint(
    person_id: str,
    request: Request,
    current_user: dict = Depends(require_role(["ADMIN", "SUPERUSER"]))
):
    try:
        result = delete_person(person_id)
        return success_response(
            message="Persona eliminada correctamente",
            data=result
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/list", response_model=List[PersonOut])
async def list_persons():
    try:
        return get_persons()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))