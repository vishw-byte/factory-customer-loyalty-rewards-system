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
from typing import Dict, Tuple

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
}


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
