"""
Unit tests for core/generator.py and core/hashing.py:
- Cryptographic entropy calculation
- Base32 character set validation
- Uniqueness and absence of ambiguous characters
- Keyed HMAC-SHA256 determinism and collision resistance
- Secret key isolation from database
"""

import hmac
import pytest

from app.core.config import settings
from app.core.generator import (
    CROCKFORD_BASE32,
    generate_product_code,
    generate_serial_number,
    is_valid_code_format,
    normalize_code,
)
from app.core.hashing import compute_code_hash, verify_code_hash


def test_crockford_base32_character_set():
    """Verify Crockford Base32 alphabet contains 32 characters and excludes ambiguous glyphs."""
    assert len(CROCKFORD_BASE32) == 32
    # Must omit 0, O, 1, I to prevent human transcription errors
    for ambiguous in ("0", "O", "1", "I"):
        assert ambiguous not in CROCKFORD_BASE32


def test_generate_product_code_format_and_entropy():
    """
    Verify code length is 16 Crockford Base32 symbols formatted as XXXX-XXXX-XXXX-XXXX.
    Entropy = 16 * 5 bits = 80 bits.
    """
    code = generate_product_code()
    assert len(code) == 19  # 16 characters + 3 hyphens
    parts = code.split("-")
    assert len(parts) == 4
    for part in parts:
        assert len(part) == 4
        assert all(c in CROCKFORD_BASE32 for c in part)


def test_normalize_code_handles_spaces_and_hyphens():
    """Verify normalize_code strips hyphens, spaces, and converts to uppercase."""
    raw = " k9b2-7r4w-n8m3-zp5q "
    normalized = normalize_code(raw)
    assert normalized == "K9B27R4WN8M3ZP5Q"
    assert len(normalized) == 16


def test_is_valid_code_format():
    """Verify is_valid_code_format accepts valid Crockford Base32 and rejects invalid."""
    assert is_valid_code_format("K9B2-7R4W-N8M3-ZP5Q") is True
    assert is_valid_code_format("k9b27r4wn8m3zp5q") is True
    assert is_valid_code_format("TOO-SHORT") is False
    assert is_valid_code_format("K9B2-7R4W-N8M3-ZP5I") is False  # 'I' is not in Base32
    assert is_valid_code_format("K9B2-7R4W-N8M3-ZP50") is False  # '0' is not in Base32


def test_generate_serial_number():
    """Verify deterministic serial number formatting."""
    serial = generate_serial_number("BATCH-001", 1)
    assert serial == "SN-BATCH-001-000001"
    serial_42 = generate_serial_number("BATCH-001", 42)
    assert serial_42 == "SN-BATCH-001-000042"


def test_compute_code_hash_is_deterministic():
    """Same code produces identical 64-char HMAC-SHA256 hex digest."""
    code = "K9B2-7R4W-N8M3-ZP5Q"
    h1 = compute_code_hash(code)
    h2 = compute_code_hash(code)
    assert h1 == h2
    assert len(h1) == 64
    assert all(c in "0123456789abcdef" for c in h1)


def test_compute_code_hash_normalizes_before_hashing():
    """Formatted and unformatted lowercase versions produce identical hash."""
    h_formatted = compute_code_hash("K9B2-7R4W-N8M3-ZP5Q")
    h_raw = compute_code_hash("k9b27r4wn8m3zp5q")
    h_spaces = compute_code_hash("  K9B2 7R4W N8M3 ZP5Q  ")
    assert h_formatted == h_raw == h_spaces


def test_verify_code_hash_success_and_failure():
    """Constant-time verification accurately identifies matching and non-matching digests."""
    code = "K9B2-7R4W-N8M3-ZP5Q"
    expected_hash = compute_code_hash(code)
    assert verify_code_hash(code, expected_hash) is True
    assert verify_code_hash("WRONG-CODE-HERE1", expected_hash) is False
    assert verify_code_hash(code, "a" * 64) is False


def test_keyed_hmac_requires_secret_key():
    """Changing secret key produces completely distinct digests for identical code."""
    code = "K9B2-7R4W-N8M3-ZP5Q"
    h_default = compute_code_hash(code, secret_key="key_alpha")
    h_different = compute_code_hash(code, secret_key="key_beta")
    assert h_default != h_different


def test_uniqueness_over_sample():
    """Generate 1,000 codes and assert 100% uniqueness (no collisions)."""
    codes = {generate_product_code() for _ in range(1000)}
    assert len(codes) == 1000
    hashes = {compute_code_hash(c) for c in codes}
    assert len(hashes) == 1000


# ---------------------------------------------------------------------------
# 5. Manifest AES-256-GCM Encryption Tests
# ---------------------------------------------------------------------------


def test_manifest_encryption_roundtrip():
    """Verify that AES-256-GCM authenticated encryption decrypts faithfully."""
    from app.core.encryption import encrypt_manifest, decrypt_manifest

    sample_csv = "serial_number,product_code,qr_payload\nSN-2026-001,A2B3-C4D5-E6F7-G8H9,https://claim?c=1\n"
    ciphertext, nonce = encrypt_manifest(sample_csv)

    assert isinstance(ciphertext, bytes)
    assert isinstance(nonce, bytes)
    assert len(nonce) == 12  # Standard 96-bit GCM nonce
    assert ciphertext != sample_csv.encode("utf-8")

    decrypted = decrypt_manifest(ciphertext, nonce)
    assert decrypted == sample_csv


def test_manifest_encryption_tamper_detection():
    """Verify that tampering with ciphertext triggers an authentication failure."""
    from cryptography.exceptions import InvalidTag
    from app.core.encryption import encrypt_manifest, decrypt_manifest

    sample_csv = "serial_number,product_code,qr_payload\nSN-2026-002,X9Y8-Z7W6-V5U4-T3S2,https://claim?c=2\n"
    ciphertext, nonce = encrypt_manifest(sample_csv)

    # Tamper with the ciphertext (flip first byte)
    tampered_bytes = bytearray(ciphertext)
    tampered_bytes[0] ^= 0xFF
    tampered_ciphertext = bytes(tampered_bytes)

    with pytest.raises(InvalidTag):
        decrypt_manifest(tampered_ciphertext, nonce)


def test_hkdf_key_derivation_independent_and_distinct():
    """Verify that HKDF-SHA256 produces an independent 32-byte key with domain separation."""
    from app.core.config import settings
    from app.core.encryption import derive_manifest_key_hkdf, HKDF_MANIFEST_SALT, HKDF_MANIFEST_INFO

    key1 = derive_manifest_key_hkdf()
    assert len(key1) == 32
    assert isinstance(key1, bytes)

    # Must NOT equal the raw HMAC secret
    assert key1 != settings.CODE_HMAC_SECRET_KEY.encode("utf-8")

    # Domain separation: different info context yields distinct key
    key2 = derive_manifest_key_hkdf(info=b"alternate-context-v2")
    assert key1 != key2

    # Different salt yields distinct key
    key3 = derive_manifest_key_hkdf(salt=b"alternate-salt-v2")
    assert key1 != key3


def test_manifest_encryption_legacy_backward_compatibility():
    """Verify backward compatibility: manifests encrypted with legacy key still decrypt."""
    import hashlib
    import os
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from app.core.config import settings
    from app.core.encryption import decrypt_manifest

    # Manually encrypt with legacy SHA-256 derivation
    raw_secret = settings.CODE_HMAC_SECRET_KEY.encode("utf-8")
    legacy_key = hashlib.sha256(b"FACTORY_MANIFEST_ENCRYPTION_SALT:" + raw_secret).digest()
    aesgcm = AESGCM(legacy_key)
    nonce = os.urandom(12)
    sample_text = "serial_number,product_code,qr_payload\nLEGACY-001,ABCD-EFGH-JKLM-NPQR,https://claim"
    ciphertext = aesgcm.encrypt(nonce, sample_text.encode("utf-8"), None)

    # decrypt_manifest should gracefully fallback and decrypt legacy ciphertext
    decrypted = decrypt_manifest(ciphertext, nonce)
    assert decrypted == sample_text

