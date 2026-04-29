from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


class EncryptionService:
    def __init__(self, encryption_key: str | None):
        self._ephemeral_key = False
        key_bytes = None
        if encryption_key:
            try:
                key_bytes = encryption_key.encode("utf-8")
                Fernet(key_bytes)
            except Exception:
                key_bytes = None
        if key_bytes is None:
            key_bytes = Fernet.generate_key()
            self._ephemeral_key = True
        self._fernet = Fernet(key_bytes)

    @property
    def is_ephemeral_key(self) -> bool:
        return self._ephemeral_key

    def encrypt(self, plain_text: str) -> str:
        token = self._fernet.encrypt(plain_text.encode("utf-8"))
        return token.decode("utf-8")

    def decrypt(self, cipher_text: str) -> str:
        try:
            return self._fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
        except (InvalidToken, UnicodeDecodeError):
            return "[unavailable]"


@lru_cache
def get_encryption_service() -> EncryptionService:
    settings = get_settings()
    return EncryptionService(settings.encryption_key)
