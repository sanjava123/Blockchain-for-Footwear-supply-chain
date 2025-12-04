import os
from cryptography.fernet import Fernet

# Load key from environment
QR_KEY = os.getenv("QR_ENCRYPTION_KEY")

# Create Fernet
fernet = Fernet(QR_KEY)

def encrypt_qr(image_bytes: bytes) -> bytes:
    return fernet.encrypt(image_bytes)

def decrypt_qr(encrypted_bytes: bytes) -> bytes:
    return fernet.decrypt(encrypted_bytes)
