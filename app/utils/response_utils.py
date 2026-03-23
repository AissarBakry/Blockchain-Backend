from fastapi.responses import JSONResponse
from pydantic import BaseModel

def to_serializable(data):
    """
    Convierte data a un tipo serializable si es un modelo Pydantic.
    """
    if isinstance(data, BaseModel):
        return data.model_dump()
    return data

def success_response(message: str, data=None, status_code: int = 200):
    """
    Devuelve una respuesta JSON estándar para respuestas exitosas.
    """
    content = {"message": message}
    if data is not None:
        content["data"] = to_serializable(data)
        
    return JSONResponse(
        status_code=status_code,
        content=content
    )
    
def error_response(message: str, status_code: int = 400):
    """
    Devuelve una respuesta JSON estándar para respuestas de error.
    """
    return JSONResponse(
        status_code=status_code,
        content={"error": message}
    )