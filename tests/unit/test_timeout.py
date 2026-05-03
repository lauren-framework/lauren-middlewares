"""Unit tests for timeout middleware."""

from __future__ import annotations

import asyncio
import json

import pytest

from lauren import Response

from lauren_middlewares import TimeoutMiddleware, timeout

from ..conftest import build_request, passthrough


class TestTimeoutConfiguration:
    def test_seconds_must_be_positive(self):
        with pytest.raises(ValueError, match="seconds"):
            timeout(seconds=0)
        with pytest.raises(ValueError, match="seconds"):
            timeout(seconds=-1)


class TestTimeoutDispatch:
    async def test_fast_handler_passes_through(self):
        mw = timeout(seconds=1.0)()
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200

    async def test_slow_handler_returns_504(self):
        mw = timeout(seconds=0.05)()

        async def slow(req):
            await asyncio.sleep(0.5)
            return Response.json({"ok": True})

        request = build_request("GET", "/x")
        response = await mw.dispatch(request, slow)
        assert response.status == 504
        body = json.loads(response.body)
        assert body["error"]["code"] == "request_timeout"
        assert body["error"]["detail"]["timeout_seconds"] == 0.05

    async def test_handler_finishing_just_in_time(self):
        mw = timeout(seconds=0.5)()

        async def finishes(req):
            await asyncio.sleep(0.05)
            return Response.json({"ok": True})

        request = build_request("GET", "/x")
        response = await mw.dispatch(request, finishes)
        assert response.status == 200

    async def test_handler_exception_propagates(self):
        # A handler raising before the timeout should raise out of the middleware,
        # so other layers (exception handlers) can do their thing.
        mw = timeout(seconds=1.0)()

        async def boom(req):
            raise ValueError("explode")

        request = build_request("GET", "/x")
        with pytest.raises(ValueError, match="explode"):
            await mw.dispatch(request, boom)

    async def test_default_class_thirty_seconds(self):
        # Sanity check on the default class — fast handler passes.
        mw = TimeoutMiddleware()
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200
