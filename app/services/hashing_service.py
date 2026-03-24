def sha256_hex(file_bytes: bytes) -> str:
    import hashlib
    return "0x" + hashlib.sha256(file_bytes).hexdigest()
