"""
Cryptographic encryption utilities for ephemeral manifest data.
Uses AES-256-GCM (Galois/Counter Mode) authenticated encryption.
"""

from datetime import datetime, timezone
import hashlib
import os
from typing import Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings


def _derive_encryption_key() -> bytes:
    """
    Derive a 256-bit (32-byte) AES key from the server's CODE_HMAC_SECRET_KEY.
    Uses SHA-256 KDF to guarantee exactly 32 bytes for AES-256.
    """
    raw_secret = settings.CODE_HMAC_SECRET_KEY.encode("utf-8")
    # Domain-separated key derivation
    return hashlib.sha256(b"FACTORY_MANIFEST_ENCRYPTION_SALT:" + raw_secret).digest()


def encrypt_manifest(plaintext: str) -> Tuple[bytes, bytes]:
    """
    Encrypt a plaintext manifest string using AES-256-GCM.

    Returns:
        Tuple of (ciphertext_with_tag, 12_byte_nonce)
    """
    key = _derive_encryption_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # 96-bit CSPRNG standard nonce for GCM
    data = plaintext.encode("utf-8")
    ciphertext = aesgcm.encrypt(nonce, data, None)
    return ciphertext, nonce


def decrypt_manifest(ciphertext: bytes, nonce: bytes) -> str:
    """
    Decrypt and verify an AES-256-GCM ciphertext manifest.

    Raises:
        cryptography.exceptions.InvalidTag: If data or tag has been tampered with.
    """
    key = _derive_encryption_key()
    aesgcm = AESGCM(key)
    decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
    return decrypted_bytes.decode("utf-8")
