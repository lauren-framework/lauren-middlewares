"""Unit tests for rate-limit middleware."""

from __future__ import annotations

import asyncio

import pytest

from lauren import Response

from lauren_middlewares import (
    InMemoryRateLimitStore,
    RateLimitMiddleware,
    rate_limit,
)

from ..conftest import build_request, passthrough


# ---------------------------------------------------------------------------
# Configuration / construction
# ---------------------------------------------------------------------------


class TestRateLimitConfiguration:
    def test_factory_returns_decorated_class(self):
        cls = rate_limit(per_minute=60)
        assert hasattr(cls, "dispatch")
        assert "__lauren_middleware__" in cls.__dict__

    def test_requires_a_rate_window(self):
        with pytest.raises(ValueError, match="exactly one"):
            rate_limit()

    def test_at_most_one_rate_window(self):
        with pytest.raises(ValueError, match="only one"):
            rate_limit(per_second=1, per_minute=60)

    def test_capacity_must_be_positive(self):
        with pytest.raises(ValueError, match="capacity"):
            rate_limit(per_minute=60, capacity=0)

    def test_per_second_sets_correct_refill_rate(self):
        cls = rate_limit(per_second=10)
        assert cls._rate_limit_config["refill_per_second"] == pytest.approx(10.0)

    def test_per_minute_sets_correct_refill_rate(self):
        cls = rate_limit(per_minute=60)
        assert cls._rate_limit_config["refill_per_second"] == pytest.approx(1.0)

    def test_per_hour_sets_correct_refill_rate(self):
        cls = rate_limit(per_hour=3600)
        assert cls._rate_limit_config["refill_per_second"] == pytest.approx(1.0)

    def test_explicit_capacity_overrides_default(self):
        cls = rate_limit(per_second=1, capacity=100)
        assert cls._rate_limit_config["capacity"] == 100


# ---------------------------------------------------------------------------
# In-memory store unit tests
# ---------------------------------------------------------------------------


class TestInMemoryRateLimitStore:
    async def test_first_request_consumes_token(self):
        store = InMemoryRateLimitStore()
        allowed, remaining, _ = await store.consume("k", capacity=2, refill_per_second=1.0)
        assert allowed
        assert remaining == pytest.approx(1.0, abs=0.01)

    async def test_consume_until_empty(self):
        store = InMemoryRateLimitStore()
        for _ in range(5):
            allowed, _, _ = await store.consume("k", 5, 0.0001)  # very slow refill
            assert allowed
        # Sixth request: bucket empty.
        allowed, remaining, reset = await store.consume("k", 5, 0.0001)
        assert not allowed
        assert remaining < 1.0
        assert reset > 0

    async def test_separate_keys_have_separate_buckets(self):
        store = InMemoryRateLimitStore()
        for k in ("a", "b", "c"):
            allowed, _, _ = await store.consume(k, 1, 0.001)
            assert allowed
        # Each key should now be empty.
        for k in ("a", "b", "c"):
            allowed, _, _ = await store.consume(k, 1, 0.001)
            assert not allowed

    async def test_refill_replenishes_tokens_over_time(self):
        store = InMemoryRateLimitStore()
        # Drain.
        for _ in range(3):
            await store.consume("k", 3, 100.0)  # fast refill
        # Wait for refill (100 tokens/s ⇒ should refill quickly).
        await asyncio.sleep(0.05)
        allowed, _, _ = await store.consume("k", 3, 100.0)
        assert allowed

    async def test_concurrent_consumers_serialize(self):
        store = InMemoryRateLimitStore()
        # Capacity 1 with no meaningful refill — exactly one request can win.
        results = await asyncio.gather(
            *[store.consume("k", 1, 0.0001) for _ in range(20)]
        )
        granted = sum(1 for allowed, _, _ in results if allowed)
        assert granted == 1


# ---------------------------------------------------------------------------
# Dispatch behaviour
# ---------------------------------------------------------------------------


class TestRateLimitDispatch:
    async def test_under_limit_passes_with_headers(self):
        mw = rate_limit(per_minute=60)()
        request = build_request("GET", "/x", client_host="1.2.3.4")
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200
        assert response.headers["x-ratelimit-limit"] == "60"
        assert "x-ratelimit-remaining" in response.headers
        assert "x-ratelimit-reset" in response.headers

    async def test_over_limit_returns_429(self):
        # Capacity 1, fast-but-not-instant refill.
        mw = rate_limit(per_second=0.001, capacity=1)()
        request = build_request("GET", "/x", client_host="1.2.3.4")

        first = await mw.dispatch(request, passthrough)
        assert first.status == 200

        second = await mw.dispatch(request, passthrough)
        assert second.status == 429

    async def test_429_envelope_shape(self):
        import json
        mw = rate_limit(per_second=0.001, capacity=1)()
        request = build_request("GET", "/x", client_host="1.2.3.4")
        await mw.dispatch(request, passthrough)
        blocked = await mw.dispatch(request, passthrough)
        body = json.loads(blocked.body)
        assert body["error"]["code"] == "rate_limited"
        assert "retry_after" in body["error"]["detail"]

    async def test_429_includes_retry_after_header(self):
        mw = rate_limit(per_second=0.001, capacity=1)()
        request = build_request("GET", "/x", client_host="1.2.3.4")
        await mw.dispatch(request, passthrough)
        blocked = await mw.dispatch(request, passthrough)
        assert blocked.status == 429
        assert "retry-after" in blocked.headers
        assert blocked.headers["x-ratelimit-remaining"] == "0"

    async def test_separate_clients_get_separate_buckets(self):
        mw = rate_limit(per_second=0.001, capacity=1)()
        for ip in ("1.1.1.1", "2.2.2.2", "3.3.3.3"):
            req = build_request("GET", "/x", client_host=ip)
            response = await mw.dispatch(req, passthrough)
            assert response.status == 200, f"client {ip} should pass first time"

    async def test_custom_key_function(self):
        mw = rate_limit(
            per_second=0.001,
            capacity=1,
            key=lambda req: req.headers.get("x-api-key") or "anon",
        )()
        # Two different api keys → two buckets.
        r1 = build_request("GET", "/x", {"x-api-key": "k1"})
        r2 = build_request("GET", "/x", {"x-api-key": "k2"})
        a1 = await mw.dispatch(r1, passthrough)
        a2 = await mw.dispatch(r2, passthrough)
        assert a1.status == 200
        assert a2.status == 200

        # Same key second time → 429.
        b1 = await mw.dispatch(r1, passthrough)
        assert b1.status == 429

    async def test_exempt_callback_skips_rate_limit(self):
        mw = rate_limit(
            per_second=0.001,
            capacity=1,
            exempt=lambda req: req.path.startswith("/health"),
        )()
        # Hit /health a bunch of times → never throttled.
        for _ in range(5):
            req = build_request("GET", "/health")
            response = await mw.dispatch(req, passthrough)
            assert response.status == 200

    async def test_x_forwarded_for_fallback(self):
        # When client.host is missing, fall back to X-Forwarded-For.
        from lauren.types import ClientInfo, Headers, ServerInfo
        from lauren import Request

        mw = rate_limit(per_second=0.001, capacity=1)()
        req = Request(
            method="GET",
            path="/x",
            headers=Headers([("x-forwarded-for", "9.9.9.9, 10.0.0.1")]),
            client=ClientInfo(host=None, port=None),
            server=ServerInfo(host="srv", port=80),
        )
        response = await mw.dispatch(req, passthrough)
        assert response.status == 200
