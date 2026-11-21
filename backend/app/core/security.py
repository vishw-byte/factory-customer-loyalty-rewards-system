"""
Core security utilities: password hashing (bcrypt) and JWT lifecycle management.

Design principles:
- bcrypt with 12 rounds: documented in SECURITY.md; passlib[bcrypt] wraps bcrypt
  with constant-time verification automatically.
- JWT: PyJWT with strict algorithm allowlisting (HS256 only).
  Algorithm is NEVER accepted from the token header; it is specified only
  in the server-side verification call.
- Refresh tokens: opaque 32-byte CSPRNG secrets whose SHA-256 hex digest is
  stored in the database (never the raw token).
- No passwords are logged at any level.
"""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional

import bcrypt
import jwt
from jwt.exceptions import DecodeError, ExpiredSignatureError, InvalidTokenError

from app.core.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BCRYPT_ROUNDS: int = 12
ALGORITHM = settings.JWT_ALGORITHM  # "HS256" – never accept from token header


class TokenType(str, Enum):
    ACCESS = "access"
    REFRESH = "refresh"


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------


def hash_password(plain_password: str) -> str:
    """
    Hash a plaintext password with bcrypt (12 rounds).

    Uses bcrypt directly for maximum control over rounds and encoding.
    The returned value is a UTF-8 decoded bcrypt hash string suitable
    for storage in the ``password_hash`` column.

    Raises:
        ValueError: if password is empty or not a string.
    """
    if not isinstance(plain_password, str) or not plain_password:
        raise ValueError("Password must be a non-empty string")
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plaintext password against its bcrypt hash in constant time.

    Returns False for any exception (malformed hash, encoding error) rather
    than propagating it — the caller must treat False as authentication failure.
    Never logs the plaintext password.
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        # Log only at DEBUG to avoid timing side-channels from verbose logs
        logger.debug("Password verification encountered an unexpected error")
        return False


def enforce_password_strength(password: str) -> None:
    """
    Raise ValueError if password does not meet minimum strength requirements.

    Policy (documented in SECURITY.md):
    - At least 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character from the allowed set
    """
    errors: list[str] = []
    if len(password) < 8:
        errors.append("at least 8 characters")
    if not any(c.isupper() for c in password):
        errors.append("at least one uppercase letter")
    if not any(c.islower() for c in password):
        errors.append("at least one lowercase letter")
    if not any(c.isdigit() for c in password):
        errors.append("at least one digit")
    if not any(c in "!@#$%^&*()_+-=[]{}|;':\",./<>?" for c in password):
        errors.append("at least one special character (!@#$%^&*...)")
    if errors:
        raise ValueError("Password must contain " + ", ".join(errors))


# ---------------------------------------------------------------------------
# JWT creation and verification
# ---------------------------------------------------------------------------


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(
    subject: str,
    role: str,
    extra_claims: Optional[dict[str, Any]] = None,
) -> str:
    """
    Create a short-lived JWT access token.

    Claims:
        sub  – user UUID as string
        role – UserRole value
        type – "access"
        iat  – issued-at (UTC)
        exp  – expiry (UTC)
    """
    now = _utc_now()
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": TokenType.ACCESS.value,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token_value() -> str:
    """
    Generate a cryptographically random opaque refresh token (32 bytes → 64 hex chars).

    This raw value is returned to the client via Set-Cookie / response body.
    Only its SHA-256 digest is stored in the database.
    """
    return secrets.token_hex(32)


def hash_token(raw_token: str) -> str:
    """
    Compute the SHA-256 hex digest of an opaque token string.
    Used to derive the database-stored ``token_hash`` from the raw refresh token.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def decode_access_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT access token.

    Security controls:
    - algorithms parameter is an allowlist; HS256 only. The token's own
      ``alg`` header is ignored — PyJWT enforces the server-specified list.
    - Checks expiry, signature, and type claim.

    Raises:
        jwt.ExpiredSignatureError: token has passed its ``exp`` claim.
        jwt.InvalidTokenError: signature invalid, malformed, wrong type, etc.
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[ALGORITHM],  # strict allowlist
        )
    except ExpiredSignatureError:
        raise
    except (DecodeError, InvalidTokenError) as exc:
        raise InvalidTokenError(f"Invalid token: {exc}") from exc

    if payload.get("type") != TokenType.ACCESS.value:
        raise InvalidTokenError("Token type mismatch: expected access token")

    return payload
