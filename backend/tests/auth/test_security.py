"""Unit tests for core/security.py: password hashing and JWT lifecycle."""

import time
import pytest
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from app.core.security import (
    create_access_token,
    create_refresh_token_value,
    decode_access_token,
    enforce_password_strength,
    hash_password,
    hash_token,
    verify_password,
    TokenType,
)


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------


def test_hash_password_produces_bcrypt_hash():
    hashed = hash_password("ValidP@ss1")
    assert hashed.startswith("$2b$12$")


def test_verify_password_correct():
    pw = "ValidP@ss1"
    assert verify_password(pw, hash_password(pw)) is True


def test_verify_password_wrong():
    hashed = hash_password("ValidP@ss1")
    assert verify_password("WrongP@ss1", hashed) is False


def test_verify_password_malformed_hash():
    """Malformed hashes must return False, not raise exceptions."""
    assert verify_password("SomeP@ss1", "not-a-bcrypt-hash") is False


def test_hash_password_empty_raises():
    with pytest.raises(ValueError):
        hash_password("")


def test_hash_password_not_string_raises():
    with pytest.raises(ValueError):
        hash_password(None)  # type: ignore


# ---------------------------------------------------------------------------
# Password strength enforcement
# ---------------------------------------------------------------------------


def test_enforce_password_strength_valid():
    """Should not raise for a password meeting all requirements."""
    enforce_password_strength("SecureP@ss1")  # no exception


@pytest.mark.parametrize("weak_password", [
    "sh0rt!A",         # < 8 chars
    "alllower1!",      # no uppercase
    "ALLUPPER1!",      # no lowercase
    "NoDigitHere!",    # no digit
    "NoSpecial1A",     # no special char
    "abc",             # too short, no uppercase, no digit, no special
])
def test_enforce_password_strength_weak(weak_password: str):
    with pytest.raises(ValueError):
        enforce_password_strength(weak_password)


# ---------------------------------------------------------------------------
# JWT access token
# ---------------------------------------------------------------------------


def test_create_and_decode_access_token():
    import uuid
    user_id = str(uuid.uuid4())
    token = create_access_token(subject=user_id, role="CUSTOMER")
    payload = decode_access_token(token)
    assert payload["sub"] == user_id
    assert payload["role"] == "CUSTOMER"
    assert payload["type"] == TokenType.ACCESS.value


def test_decode_access_token_wrong_type():
    """A token with type='refresh' must be rejected by decode_access_token."""
    import uuid
    import jwt as pyjwt
    from datetime import datetime, timedelta, timezone
    from app.core.config import settings
    payload = {
        "sub": str(uuid.uuid4()),
        "role": "CUSTOMER",
        "type": "refresh",  # wrong type
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
    }
    token = pyjwt.encode(payload, settings.JWT_SECRET_KEY, algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_decode_access_token_invalid_signature():
    import uuid
    import jwt as pyjwt
    from datetime import datetime, timedelta, timezone
    payload = {
        "sub": str(uuid.uuid4()),
        "role": "CUSTOMER",
        "type": "access",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
    }
    token = pyjwt.encode(payload, "wrong_secret_key", algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_decode_access_token_expired():
    import uuid
    import jwt as pyjwt
    from datetime import datetime, timedelta, timezone
    from app.core.config import settings
    payload = {
        "sub": str(uuid.uuid4()),
        "role": "CUSTOMER",
        "type": "access",
        "iat": datetime.now(timezone.utc) - timedelta(hours=1),
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }
    token = pyjwt.encode(payload, settings.JWT_SECRET_KEY, algorithm="HS256")
    with pytest.raises(ExpiredSignatureError):
        decode_access_token(token)


def test_algorithm_allowlist_rejects_none():
    """The 'none' algorithm must be rejected (CVE prevention)."""
    import uuid
    import jwt as pyjwt
    from datetime import datetime, timedelta, timezone
    payload = {
        "sub": str(uuid.uuid4()),
        "role": "CUSTOMER",
        "type": "access",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
    }
    # Manually craft a token with alg=none
    header = pyjwt.get_unverified_header(
        pyjwt.encode(payload, "secret", algorithm="HS256")
    )
    assert header["alg"] == "HS256"
    with pytest.raises(Exception):
        pyjwt.decode(
            pyjwt.encode(payload, "", algorithm="none"),
            "",
            algorithms=["HS256"],  # allowlist excludes 'none'
        )


# ---------------------------------------------------------------------------
# Refresh token utilities
# ---------------------------------------------------------------------------


def test_create_refresh_token_value_is_64_hex_chars():
    token = create_refresh_token_value()
    assert len(token) == 64
    assert all(c in "0123456789abcdef" for c in token)


def test_hash_token_is_deterministic():
    raw = create_refresh_token_value()
    assert hash_token(raw) == hash_token(raw)


def test_hash_token_is_64_hex_chars():
    raw = create_refresh_token_value()
    digest = hash_token(raw)
    assert len(digest) == 64


def test_different_tokens_produce_different_hashes():
    t1 = create_refresh_token_value()
    t2 = create_refresh_token_value()
    assert t1 != t2
    assert hash_token(t1) != hash_token(t2)
