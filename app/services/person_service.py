from fastapi import HTTPException
from app.config import supabase
from app.schemas.person_schema import PersonCreate, PersonOut


def create_user_and_person(person: PersonCreate):
    # 1. Crear usuario en Supabase Auth
    auth_response = supabase.auth.sign_up({
        "email": person.email,
        "password": person.password
    })

    if not auth_response.user:
        raise HTTPException(status_code=400, detail="No se pudo crear el usuario en Auth")

    # 👇 aquí sí puedes usar .id porque es un objeto User
    user_id = str(auth_response.user.id)

    # 2. Insertar en la tabla person
    data = {
        "user_id": user_id,
        "name": person.name,
        "last_name": person.last_name,
        "second_last_name": person.second_last_name,
        "phone": person.phone,
        "state": 1
    }
    person_result = supabase.table("person").insert(data).execute()
    
    #3. Asignar rol
    role = (supabase
            .table("roles")
            .select("id")
            .eq("name", person.role)
            .single()
            .execute())
    
    if not role.data:
        raise HTTPException(status_code=400, detail=f"Rol '{person.role}' no encontrado")
    
    # Insertar relacion
    supabase.table("user_roles").insert({
        "user_id": user_id,
        "role_id": role.data["id"]
    }).execute()
        
    return {
        "id": person_result.data[0]["id"],
        "user_id": user_id
    }

def update_person(person_id: str, person: PersonCreate):
    data = {
        "name": person.name,
        "last_name": person.last_name,
        "second_last_name": person.second_last_name,
        "phone": person.phone
    }

    result = (
        supabase
        .table("person")
        .update(data)
        .eq("id", person_id)
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Persona no encontrada")

    return result.data[0]

def delete_person(person_id: str):
    result = (
        supabase
        .table("person")
        .update({"state": 0})
        .eq("id", person_id)
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Persona no encontrada")

    return {"message": "Persona eliminada correctamente"}

def get_persons():
    #result = supabase.from_("person").select("*").execute()
    result= (
        supabase
        .from_("person_with_user")  # Usar la vista creada en Supabase
        .select("*")
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="No se encontraron personas")
    return result.data
    #if result.error or not result.data:
    #if isinstance(result, list) and not result.data:
    #    raise HTTPException(status_code=404, detail=result.error.message)
    #return result.data