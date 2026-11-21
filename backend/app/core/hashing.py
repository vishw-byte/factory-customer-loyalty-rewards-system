"""
Keyed HMAC-SHA256 digestion for product codes.

CRITICAL SECURITY INVARIANT:
- Plaintext codes are NEVER persisted in the database.
- Database records store only deterministic 64-character hex digests:
  code_hash = HMAC-SHA256(key=CODE_HMAC_SECRET_KEY, msg=normalized_code)
- CODE_HMAC_SECRET_KEY is a private cryptographic secret key loaded from
  server environment memory (Settings), distinct from JWT and session keys.
- Even if the PostgreSQL database is compromised, attackers cannot reconstruct
  valid scratch-off packaging codes.
"""

import hashlib
import hmac
from typing import Optional

from app.core.config import settings
from app.core.generator import normalize_code


def compute_code_hash(code: str, secret_key: Optional[str] = None) -> str:
    """
    Compute a deterministic HMAC-SHA256 digest of a normalized product code.

    Args:
        code: Plaintext product code (formatted or unformatted).
        secret_key: Optional key override (defaults to settings.CODE_HMAC_SECRET_KEY).

    Returns:
        64-character lowercase hexadecimal HMAC-SHA256 digest string.
    """
    normalized = normalize_code(code)
    if not normalized:
        raise ValueError("Cannot compute HMAC digest for empty code")

    key = secret_key or settings.CODE_HMAC_SECRET_KEY
    if not key or not key.strip():
        raise ValueError("CODE_HMAC_SECRET_KEY must be configured in environment")

    digest = hmac.new(
        key=key.encode("utf-8"),
        msg=normalized.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    return digest.lower()


def verify_code_hash(code: str, expected_hash: str, secret_key: Optional[str] = None) -> bool:
    """
    Constant-time verification of a plaintext code against an expected HMAC digest.

    Args:
        code: Submitted plaintext product code.
        expected_hash: Stored 64-character HMAC digest from database.
        secret_key: Optional secret key override.

    Returns:
        True if the computed digest matches expected_hash; False otherwise.
    """
    try:
        computed = compute_code_hash(code, secret_key=secret_key)
        return hmac.compare_digest(computed, expected_hash.lower())
    except (ValueError, TypeError):
        return False
