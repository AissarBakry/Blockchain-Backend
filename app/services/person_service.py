from fastapi import HTTPException
from app.config import get_supabase, supabase
from app.schemas.person_schema import PersonCreate, PersonOut
import random
import string

def generate_6_digit_password() -> str:
    """Genera una contraseña aleatoria de exactamente 6 dígitos numéricos."""
    return ''.join(random.choices(string.digits, k=6))

def send_welcome_email(email: str, password: str):
    """
    Simulación del envío de correo. Aquí integrarás tu proveedor real.
    """
    print(f"📧 [EMAIL ENVIADO a {email}] Tu contraseña de acceso es: {password}")

def create_user_and_person_2(person: PersonCreate):
    # IMPORTANTE: Debes usar el cliente con la SERVICE_ROLE_KEY
    supabase_admin = get_supabase() 

    # 1. Generar la contraseña de 6 dígitos
    temp_password = generate_6_digit_password()

    # 2. Crear usuario en Supabase Auth vía Admin
    try:
        auth_response = supabase_admin.auth.admin.create_user({
            "email": person.email,
            "password": temp_password,
            "user_metadata": {
                "temp_pass": temp_password, # Guardamos aquí para la plantilla de correo
                "first_name": person.name
            },
            "email_confirm": True # Lo confirmamos para que el login sea inmediato
        })
        
        if not auth_response.user:
            raise HTTPException(status_code=400, detail="Error al crear usuario en Auth")
            
        user_id = str(auth_response.user.id)

    except Exception as e:
        # Validación de "Correo Falso" o Inválido
        error_str = str(e).lower()
        if "invalid email" in error_str or "bad format" in error_str:
            raise HTTPException(status_code=400, detail="El correo electrónico es falso o tiene un formato inválido.")
        if "already registered" in error_str or "exists" in error_str:
            raise HTTPException(status_code=400, detail="Este correo ya está registrado.")
        raise HTTPException(status_code=500, detail=f"Error de Supabase: {str(e)}")

    # 3. Insertar datos en tabla 'person'
    try:
        person_data = {
            "user_id": user_id,
            "name": person.name,
            "last_name": person.last_name,
            "second_last_name": person.second_last_name,
            "phone": person.phone,
            "state": 1
        }
        person_result = supabase_admin.table("person").insert(person_data).execute()

        # 4. Asignar Rol
        role_res = supabase_admin.table("roles").select("id").eq("name", person.role).single().execute()
        if role_res.data:
            supabase_admin.table("user_roles").insert({
                "user_id": user_id,
                "role_id": role_res.data["id"]
            }).execute()

        # 5. DISPARAR EL CORREO REAL DE SUPABASE
        # Usamos invite_user_by_email para que Supabase mande el correo oficial.
        # El usuario recibirá el correo y podrá loguearse con sus 6 dígitos.
        supabase_admin.auth.admin.invite_user_by_email(person.email)

        return {
            "id": person_result.data[0]["id"],
            "user_id": user_id,
            "temp_password_sent": True,
            "message": "Usuario creado y correo enviado exitosamente."
        }

    except Exception as e:
        # Si algo falla en la DB, borramos el usuario de Auth para no dejar basura
        supabase_admin.auth.admin.delete_user(user_id)
        raise HTTPException(status_code=500, detail=f"Error en base de datos: {str(e)}")
    
def create_user_and_person(person: PersonCreate):
    
    generete_password = generate_6_digit_password()
    # 1. Crear usuario en Supabase Auth
    auth_response = supabase.auth.sign_up({
        "email": person.email,
        "password": generete_password,
        #"password": person.password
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
    
    send_welcome_email(person.email, generete_password)
        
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