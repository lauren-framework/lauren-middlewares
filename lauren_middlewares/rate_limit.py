"""Token-bucket rate-limiting middleware.

Implements a per-key sliding-window token-bucket. Each key (by default,
the requesting client's IP) gets ``capacity`` tokens that refill at a
constant rate. A request consumes one token; when the bucket is empty
the middleware short-circuits with a ``429 Too Many Requests`` response
carrying a ``Retry-After`` header so well-behaved clients can back off.

Configuration knobs:

* ``per_minute`` / ``per_second`` / ``per_hour`` — convenience knobs that
  set both the refill rate and the capacity (a "burst" knob is exposed
  separately if you want capacity ≠ rate-per-window).
* ``capacity`` — token-bucket size (default: matches the rate window).
* ``key`` — function ``(request) -> str`` to derive the bucket key.
  Defaults to ``request.client.host`` with a fallback to ``"anonymous"``.
* ``store`` — pluggable backend implementing :class:`RateLimitStore`.
  Default is :class:`InMemoryRateLimitStore` (process-local; not safe
  across multiple workers — for production multi-worker setups, supply
  a Redis-backed implementation).
* ``exempt`` — function ``(request) -> bool`` returning ``True`` to
  skip rate-limiting entirely (e.g. for healthchecks or internal IPs).

Response headers on every successful request:

* ``X-RateLimit-Limit`` — bucket capacity.
* ``X-RateLimit-Remaining`` — tokens left after this request.
* ``X-RateLimit-Reset`` — seconds until the bucket fully refills.
"""

from __future__ import annotations

import asyncio
import time
from typing import Awaitable, Callable, Protocol

from lauren import Request, Response, middleware


class RateLimitStore(Protocol):
    """Pluggable storage backend.

    Implementations must be safe under concurrent access. The default
    in-process implementation uses an asyncio lock; a Redis-backed
    implementation would use ``EVAL`` / ``Lua`` to keep the consume
    operation atomic.
    """

    async def consume(
        self, key: str, capacity: int, refill_per_second: float
    ) -> tuple[bool, float, float]:
        """Try to consume one token.

        Returns a triple ``(allowed, remaining, reset_seconds)`` where:

        * ``allowed`` — True if the request is permitted (a token was
          consumed), False otherwise.
        * ``remaining`` — tokens left after the (attempted) consume.
        * ``reset_seconds`` — seconds until the bucket is fully
          refilled (or 0 once full). Useful for ``Retry-After``.
        """


class InMemoryRateLimitStore:
    """Process-local token-bucket store.

    Uses a single ``asyncio.Lock`` to serialize consume operations
    across the in-flight requests of one process. For multi-worker
    deployments swap in a Redis (or similar) backend so all workers
    share state.
    """

    def __init__(self) -> None:
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = asyncio.Lock()

    async def consume(
        self, key: str, capacity: int, refill_per_second: float
    ) -> tuple[bool, float, float]:
        async with self._lock:
            now = time.monotonic()
            tokens, last = self._buckets.get(key, (float(capacity), now))

            # Refill based on elapsed time.
            elapsed = max(0.0, now - last)
            tokens = min(float(capacity), tokens + elapsed * refill_per_second)

            if tokens >= 1.0:
                tokens -= 1.0
                self._buckets[key] = (tokens, now)
                # reset = how long until full (relative).
                missing = capacity - tokens
                reset = missing / refill_per_second if refill_per_second > 0 else 0.0
                return True, tokens, reset

            self._buckets[key] = (tokens, now)
            # We need 1 - tokens additional tokens for the next request.
            seconds_to_one_token = (
                (1.0 - tokens) / refill_per_second if refill_per_second > 0 else 0.0
            )
            return False, tokens, seconds_to_one_token


def _default_key(request: Request) -> str:
    client = getattr(request, "client", None)
    if client is not None and getattr(client, "host", None):
        return client.host
    # Fall back to X-Forwarded-For (only for trusted proxies).
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return "anonymous"


def rate_limit(
    *,
    per_second: float | None = None,
    per_minute: float | None = None,
    per_hour: float | None = None,
    capacity: int | None = None,
    key: Callable[[Request], str] = _default_key,
    store: RateLimitStore | None = None,
    exempt: Callable[[Request], bool] | None = None,
) -> type:
    """Build a configured rate-limit middleware class.

    Examples
    --------

    60 requests per minute per client IP::

        use_middlewares(rate_limit(per_minute=60))

    Burst of 10, sustained 1/s, per authenticated user::

        use_middlewares(rate_limit(
            per_second=1,
            capacity=10,
            key=lambda req: req.state.get("user_id") or _default_key(req),
        ))

    Skip healthchecks::

        use_middlewares(rate_limit(
            per_minute=60,
            exempt=lambda req: req.path.startswith("/health"),
        ))
    """
    rates = sum(1 for x in (per_second, per_minute, per_hour) if x is not None)
    if rates == 0:
        # Fail loud at config time — silent "infinite rate" middleware is a
        # confusing default if someone forgets to set one.
        raise ValueError(
            "rate_limit requires exactly one of per_second / per_minute / per_hour"
        )
    if rates > 1:
        raise ValueError(
            "rate_limit accepts only one of per_second / per_minute / per_hour"
        )

    if per_second is not None:
        refill_per_second = float(per_second)
        default_cap = int(per_second)
    elif per_minute is not None:
        refill_per_second = float(per_minute) / 60.0
        default_cap = int(per_minute)
    else:  # per_hour
        assert per_hour is not None
        refill_per_second = float(per_hour) / 3600.0
        default_cap = int(per_hour)

    bucket_capacity = int(capacity) if capacity is not None else max(1, default_cap)
    if bucket_capacity < 1:
        raise ValueError("rate_limit capacity must be ≥ 1")
    if refill_per_second <= 0:
        raise ValueError("rate_limit refill rate must be > 0")

    backend = store or InMemoryRateLimitStore()
    user_exempt = exempt

    async def dispatch(self, request: Request, call_next):
        if user_exempt is not None and user_exempt(request):
            return await call_next(request)

        bucket_key = key(request)
        allowed, remaining, reset = await backend.consume(
            bucket_key, bucket_capacity, refill_per_second
        )

        if not allowed:
            retry_after = max(1, int(round(reset)))
            return Response.json(
                {
                    "error": {
                        "code": "rate_limited",
                        "message": "rate limit exceeded",
                        "detail": {"retry_after": retry_after},
                    }
                },
                status=429,
            ).with_headers(
                {
                    "retry-after": str(retry_after),
                    "x-ratelimit-limit": str(bucket_capacity),
                    "x-ratelimit-remaining": "0",
                    "x-ratelimit-reset": str(retry_after),
                }
            )

        response = await call_next(request)
        return response.with_headers(
            {
                "x-ratelimit-limit": str(bucket_capacity),
                "x-ratelimit-remaining": str(int(remaining)),
                "x-ratelimit-reset": str(max(0, int(round(reset)))),
            }
        )

    cls = type(
        "ConfiguredRateLimitMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Rate-limit middleware configured by lauren_middlewares.rate_limit().",
            "_rate_limit_config": {
                "capacity": bucket_capacity,
                "refill_per_second": refill_per_second,
                "store": backend,
            },
        },
    )
    return middleware()(cls)


# Default-configured class — 60 requests per minute per client IP.
RateLimitMiddleware = rate_limit(per_minute=60)
RateLimitMiddleware.__name__ = "RateLimitMiddleware"
RateLimitMiddleware.__qualname__ = "RateLimitMiddleware"
