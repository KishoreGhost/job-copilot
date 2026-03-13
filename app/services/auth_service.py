import base64
import os
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from app.config import settings


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive a Fernet key from the master password + salt."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


# Use a fixed salt derived from the master password for simplicity.
# In production, store a unique salt per credential.
_SALT = os.environ.get("PROFILE_MASTER_PASSWORD", "default-salt")[:16].encode().ljust(16, b"\0")
_KEY = _derive_key(settings.PROFILE_MASTER_PASSWORD, _SALT)
_fernet = Fernet(_KEY)


def encrypt(plaintext: str) -> str:
    """Encrypt a string and return base64 ciphertext."""
    return _fernet.encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    """Decrypt base64 ciphertext back to plaintext."""
    return _fernet.decrypt(ciphertext.encode()).decode()
