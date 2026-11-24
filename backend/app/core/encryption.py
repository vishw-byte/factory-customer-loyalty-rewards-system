"""
Cryptographic encryption utilities for ephemeral manifest data.
Uses AES-256-GCM (Galois/Counter Mode) authenticated encryption.
Key derivation is performed via HKDF-SHA256 (RFC 5869) with explicit domain separation.
"""

import hashlib
import os
from typing import Tuple

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import settings

# Explicit domain separation salt and info context for manifest encryption (RFC 5869)
HKDF_MANIFEST_SALT = b"FACTORY_LOYALTY_MANIFEST_SALT_V1"
HKDF_MANIFEST_INFO = b"factory-loyalty-rewards:ephemeral-manifest-aes256gcm:v1"


def derive_manifest_key_hkdf(
    salt: bytes = HKDF_MANIFEST_SALT,
    info: bytes = HKDF_MANIFEST_INFO,
) -> bytes:
    """
    Derive an independent 256-bit (32-byte) AES key from the server's CODE_HMAC_SECRET_KEY
    using HKDF-SHA256 (RFC 5869) with explicit domain separation.

    The raw HMAC secret is never used directly as an AES key.
    """
    raw_secret = (
        settings.MANIFEST_ENCRYPTION_KEY.encode("utf-8")
        if settings.MANIFEST_ENCRYPTION_KEY
        else settings.CODE_HMAC_SECRET_KEY.encode("utf-8")
    )
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=info,
    )
    return hkdf.derive(raw_secret)


def _derive_legacy_encryption_key() -> bytes:
    """Legacy SHA-256 derivation kept strictly for backward compatibility with in-flight manifests."""
    raw_secret = (
        settings.MANIFEST_ENCRYPTION_KEY.encode("utf-8")
        if settings.MANIFEST_ENCRYPTION_KEY
        else settings.CODE_HMAC_SECRET_KEY.encode("utf-8")
    )
    return hashlib.sha256(b"FACTORY_MANIFEST_ENCRYPTION_SALT:" + raw_secret).digest()


def encrypt_manifest(plaintext: str) -> Tuple[bytes, bytes]:
    """
    Encrypt a plaintext manifest string using AES-256-GCM.

    Returns:
        Tuple of (ciphertext_with_tag, 12_byte_nonce)
    """
    key = derive_manifest_key_hkdf()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # 96-bit CSPRNG standard nonce for GCM
    data = plaintext.encode("utf-8")
    ciphertext = aesgcm.encrypt(nonce, data, None)
    return ciphertext, nonce


def decrypt_manifest(ciphertext: bytes, nonce: bytes) -> str:
    """
    Decrypt and verify an AES-256-GCM ciphertext manifest.
    Tries HKDF-SHA256 derived key first, with fallback to legacy SHA-256 key
    for backward compatibility with in-flight unexpired manifests.

    Raises:
        cryptography.exceptions.InvalidTag: If data or tag has been tampered with.
    """
    key = derive_manifest_key_hkdf()
    aesgcm = AESGCM(key)
    try:
        decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted_bytes.decode("utf-8")
    except Exception:
        # Fallback to legacy key derivation for backward compatibility
        legacy_key = _derive_legacy_encryption_key()
        legacy_aesgcm = AESGCM(legacy_key)
        decrypted_bytes = legacy_aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted_bytes.decode("utf-8")
