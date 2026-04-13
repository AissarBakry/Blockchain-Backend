import base64
import hashlib

def sha256_hex(file_bytes: bytes) -> str:
    return "0x" + hashlib.sha256(file_bytes).hexdigest()

def generate_csv_from_hash(doc_hash: str) -> str:
    """
    Genera un Código Seguro de Verificación (CSV) legible
    a partir del hash del documento.
    """
    # Se elimina el prefijo de la blockchain
    clean_hash = doc_hash.replace("0x", "")
    
    # Se toman los primeros 10 bytes del hash para generar un código corto
    hash_bytes = bytes.fromhex(clean_hash[:20])
    
    # Se codifica en Base32 (excluye números como el 0 o el 1 que se confunden con letras)
    b32_encoded = base64.b32encode(hash_bytes).decode("utf-8").replace("=", "")
    
    # Formato final estilo bloque: XXXX-XXXX-XXXX
    csv_code = f"{b32_encoded[:4]}-{b32_encoded[4:8]}-{b32_encoded[8:12]}"
    
    return csv_code.upper()