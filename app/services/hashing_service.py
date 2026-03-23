import hashlib

def sha256_hex(data: bytes) -> str:
    """Devuelve hash SHA-256 en hexadecimal (64 caracteres)."""
    return hashlib.sha256(data).hexdigest()
