from fastapi import FastAPI
from app.config import supabase
from app.routes import auth_routes, document_routes, person_routes, report_routes
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# elimina o comenta estas líneas si existen


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # <- quitar o ajustar
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/ping-db")
def ping_db():
    try:
        # Intentamos leer la primera fila de la tabla "person"
        response = supabase.from_("person").select("*").limit(1).execute()

        return {
            "status": "success",
            "data": response.data
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
        
app.include_router(person_routes.router, prefix="/person", tags=["person"])
app.include_router(document_routes.router, prefix="/document", tags=["document"])
app.include_router(auth_routes.router, prefix="/auth", tags=["auth"])
app.include_router(report_routes.router, prefix="/report", tags=["report"])

