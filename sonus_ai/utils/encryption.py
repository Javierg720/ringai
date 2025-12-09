"""
PII Encryption utilities for Sonus AI.

Provides symmetric encryption for sensitive data like phone numbers
using Fernet encryption (AES-128-CBC with HMAC-SHA256).
"""

import os
import base64
import logging
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


class PIIEncryptor:
    """Encrypt/decrypt PII data using Fernet symmetric encryption."""

    def __init__(self, secret_key: Optional[str] = None):
        """Initialize with secret key from env or parameter.

        Args:
            secret_key: Optional encryption key. If not provided, uses
                       PII_ENCRYPTION_KEY environment variable.
        """
        key = secret_key or os.getenv("PII_ENCRYPTION_KEY", "")
        if not key:
            # Generate a default key (warn in logs)
            logger.warning(
                "PII_ENCRYPTION_KEY not set! Using auto-generated key. "
                "Set PII_ENCRYPTION_KEY environment variable for production."
            )
            key = Fernet.generate_key().decode()

        # Derive a proper Fernet key from the secret
        if len(key) != 44:  # Not a valid Fernet key
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b"sonus_ai_salt",  # Static salt, key provides entropy
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(key.encode()))
        else:
            key = key.encode()

        self._fernet = Fernet(key)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt a string, return base64 encoded ciphertext.

        Args:
            plaintext: The string to encrypt

        Returns:
            Base64-encoded encrypted string, or original if empty
        """
        if not plaintext:
            return plaintext
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt base64 encoded ciphertext.

        Args:
            ciphertext: The encrypted string to decrypt

        Returns:
            Decrypted string, or original if decryption fails (legacy data)
        """
        if not ciphertext:
            return ciphertext
        try:
            return self._fernet.decrypt(ciphertext.encode()).decode()
        except (InvalidToken, Exception) as e:
            # Return as-is if decryption fails (legacy unencrypted data)
            logger.debug(f"Decryption failed, returning as-is (legacy data): {e}")
            return ciphertext

    def is_encrypted(self, value: str) -> bool:
        """Check if a value appears to be encrypted.

        Encrypted values from Fernet start with 'gAAAAA' due to the
        versioning byte and timestamp in the Fernet token format.

        Args:
            value: String to check

        Returns:
            True if the value appears to be Fernet-encrypted
        """
        if not value:
            return False
        # Fernet tokens are base64-urlsafe and start with version byte
        # They typically start with 'gAAAAA' and are 100+ chars
        return value.startswith("gAAAAA") and len(value) > 80


# Singleton instance
_encryptor: Optional[PIIEncryptor] = None


def get_encryptor() -> PIIEncryptor:
    """Get the singleton PIIEncryptor instance.

    Returns:
        PIIEncryptor: The singleton encryptor instance
    """
    global _encryptor
    if _encryptor is None:
        _encryptor = PIIEncryptor()
    return _encryptor


def encrypt_phone(phone: str) -> str:
    """Encrypt phone number.

    Args:
        phone: Phone number to encrypt

    Returns:
        Encrypted phone number string
    """
    return get_encryptor().encrypt(phone)


def decrypt_phone(encrypted: str) -> str:
    """Decrypt phone number.

    Handles backward compatibility with unencrypted legacy data.

    Args:
        encrypted: Encrypted phone number (or plain phone for legacy data)

    Returns:
        Decrypted phone number
    """
    return get_encryptor().decrypt(encrypted)


def is_phone_encrypted(phone: str) -> bool:
    """Check if a phone number is encrypted.

    Args:
        phone: Phone number to check

    Returns:
        True if the phone appears to be encrypted
    """
    return get_encryptor().is_encrypted(phone)


def encrypt_pii(value: str) -> str:
    """Encrypt any PII value.

    Args:
        value: PII value to encrypt

    Returns:
        Encrypted value string
    """
    return get_encryptor().encrypt(value)


def decrypt_pii(encrypted: str) -> str:
    """Decrypt any PII value.

    Handles backward compatibility with unencrypted legacy data.

    Args:
        encrypted: Encrypted value (or plain value for legacy data)

    Returns:
        Decrypted value
    """
    return get_encryptor().decrypt(encrypted)
