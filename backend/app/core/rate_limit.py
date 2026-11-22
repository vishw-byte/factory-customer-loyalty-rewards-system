"""
In-process endpoint-scoped rate limiter using a token-bucket algorithm.

Design and documented limitations:
  - State is stored in a module-level dictionary — it is LOCAL to each
    Uvicorn worker process.
  - In a multi-worker deployment (e.g., 4 Uvicorn workers) the effective
    limit is multiplied by the number of workers because each process
    maintains its own independent bucket.
  - For production multi-worker deployments, replace this implementation
    with a Redis-backed SlowAPI or a shared-memory approach (e.g., Redis
    + Lua token bucket script).
  - This implementation is intentionally simple and dependency-free,
    adequate for single-worker development and staging environments.

Rate-limit policy (from SECURITY.md / ASSUMPTIONS.md):
  - Login endpoint: 10 attempts per IP per 60-second window.
  - Register endpoint: 5 attempts per IP per 60-second window.
  - Refresh endpoint: 20 attempts per IP per 60-second window.
  - Exceeding the limit returns HTTP 429 with Retry-After header.
  - Accounts are NEVER locked because of failed login attempts —
    only the endpoint is throttled per IP, neutralising third-party DoS.
"""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

from app.core.exceptions import RateLimitException

logger = logging.getLogger(__name__)


@dataclass
class _Bucket:
    """Simple fixed-window token bucket."""

    max_calls: int
    window_seconds: int
    _calls: list = field(default_factory=list)

    def is_allowed(self) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        # Prune timestamps outside the window
        self._calls = [t for t in self._calls if t > cutoff]
        if len(self._calls) >= self.max_calls:
            return False
        self._calls.append(now)
        return True

    @property
    def retry_after(self) -> int:
        if not self._calls:
            return 0
        oldest = self._calls[0]
        remaining = self.window_seconds - (time.monotonic() - oldest)
        return max(1, int(remaining))


# Keyed by (endpoint_name, ip_address) → _Bucket
_buckets: Dict[Tuple[str, str], _Bucket] = defaultdict(lambda: _Bucket(0, 0))

# Endpoint rate-limit configuration: (max_calls, window_seconds)
_LIMITS: Dict[str, Tuple[int, int]] = {
    "login": (10, 60),
    "register": (5, 60),
    "refresh": (20, 60),
    "claim_code_ip": (10, 60),
}

# Customer-level failed claim attempt tracking:
# 5 failed code scans in 15 minutes (900 seconds) triggers a 15-minute cooldown (900 seconds).
_failed_claim_attempts: Dict[str, list] = defaultdict(list)
_claim_cooldowns: Dict[str, float] = {}


def _get_bucket(endpoint: str, ip: str) -> _Bucket:
    key = (endpoint, ip)
    if key not in _buckets:
        max_calls, window = _LIMITS.get(endpoint, (60, 60))
        _buckets[key] = _Bucket(max_calls=max_calls, window_seconds=window)
    return _buckets[key]


def check_rate_limit(endpoint: str, ip: str) -> None:
    """
    Check rate limit for a given endpoint and IP address.

    Raises RateLimitException (HTTP 429) when the limit is exceeded.
    Does nothing when the endpoint has no configured limit.
    """
    if endpoint not in _LIMITS:
        return
    bucket = _get_bucket(endpoint, ip)
    if not bucket.is_allowed():
        logger.warning("Rate limit exceeded: endpoint=%s ip=%s", endpoint, ip)
        raise RateLimitException(retry_after=bucket.retry_after)


def check_claim_rate_limit(customer_id: str, ip: str) -> None:
    """
    Check rate limits specific to code claiming.

    1. IP-level throttling: Maximum 10 scan attempts per minute per IP.
    2. Customer-level failed attempts: 5 failed code scans within 15 minutes triggers
       a 15-minute cooldown on the code claim endpoint.
    Crucially: This NEVER locks the customer's account for login or wallet viewing.
    """
    # 1. IP check
    check_rate_limit("claim_code_ip", ip)

    # 2. Check active cooldown
    now = time.monotonic()
    cid_str = str(customer_id)
    if cid_str in _claim_cooldowns:
        cooldown_until = _claim_cooldowns[cid_str]
        if now < cooldown_until:
            remaining = max(1, int(cooldown_until - now))
            logger.warning("Customer claim cooldown active: customer_id=%s retry_after=%s", cid_str, remaining)
            raise RateLimitException(
                retry_after=remaining,
                detail=f"Too many failed claim attempts. Claim cooldown active for {remaining} seconds.",
            )
        else:
            del _claim_cooldowns[cid_str]
            _failed_claim_attempts.pop(cid_str, None)

    # 3. Check failure history in 15m window
    history = _failed_claim_attempts.get(cid_str, [])
    cutoff = now - 900
    valid_history = [t for t in history if t > cutoff]
    _failed_claim_attempts[cid_str] = valid_history

    if len(valid_history) >= 5:
        _claim_cooldowns[cid_str] = now + 900
        logger.warning("Customer reached 5 failed claims, triggering 15m cooldown: customer_id=%s", cid_str)
        raise RateLimitException(
            retry_after=900,
            detail="Too many failed claim attempts. 15-minute claim cooldown initiated.",
        )


def record_claim_failure(customer_id: Optional[str]) -> None:
    """Record a failed claim attempt for the customer."""
    if not customer_id:
        return
    now = time.monotonic()
    cid_str = str(customer_id)
    history = _failed_claim_attempts[cid_str]
    cutoff = now - 900
    valid_history = [t for t in history if t > cutoff]
    valid_history.append(now)
    _failed_claim_attempts[cid_str] = valid_history

    if len(valid_history) >= 5:
        _claim_cooldowns[cid_str] = now + 900


def record_claim_success(customer_id: str) -> None:
    """Clear failure history upon a successful code claim."""
    cid_str = str(customer_id)
    _failed_claim_attempts.pop(cid_str, None)
    _claim_cooldowns.pop(cid_str, None)


def reset_rate_limit_state() -> None:
    """Reset all in-memory buckets and claim counters (for test isolation)."""
    _buckets.clear()
    _failed_claim_attempts.clear()
    _claim_cooldowns.clear()


def get_client_ip(request) -> str:
    """
    Extract the best-available client IP from the request.

    Respects X-Forwarded-For when present (reverse proxy scenario).
    Falls back to the direct connection IP.
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # First IP in the chain is the original client
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"
