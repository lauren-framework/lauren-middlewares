"""Unit tests for request-id middleware."""

from __future__ import annotations

import re

from lauren import Response

from lauren_middlewares import RequestIdMiddleware, request_id

from ..conftest import build_request, call_next_returning, passthrough


_UUID_HEX = re.compile(r"^[0-9a-f]{32}$")


class TestRequestIdGeneration:
    async def test_generates_id_when_header_absent(self):
        mw = RequestIdMiddleware()
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, passthrough)
        assert _UUID_HEX.match(response.headers["x-request-id"])

    async def test_id_stored_on_request_state(self):
        mw = RequestIdMiddleware()
        request = build_request("GET", "/x")
        captured = {}

        async def cn(req):
            captured["rid"] = req.state.get("request_id")
            return Response.json({"ok": True})

        response = await mw.dispatch(request, cn)
        assert captured["rid"] is not None
        assert response.headers["x-request-id"] == captured["rid"]


class TestRequestIdPropagation:
    async def test_inbound_id_is_propagated(self):
        mw = RequestIdMiddleware()
        rid = "abcdef0123456789"
        request = build_request("GET", "/x", {"x-request-id": rid})
        response = await mw.dispatch(request, passthrough)
        assert response.headers["x-request-id"] == rid

    async def test_trust_inbound_false_always_mints_new(self):
        mw = request_id(trust_inbound=False)()
        rid = "client-supplied-id"
        request = build_request("GET", "/x", {"x-request-id": rid})
        response = await mw.dispatch(request, passthrough)
        assert response.headers["x-request-id"] != rid
        assert _UUID_HEX.match(response.headers["x-request-id"])


class TestRequestIdConfiguration:
    async def test_custom_header_name(self):
        mw = request_id(header_name="X-Trace-Id")()
        request = build_request("GET", "/x", {"x-trace-id": "abc"})
        response = await mw.dispatch(request, passthrough)
        assert response.headers.get("x-trace-id") == "abc"
        assert response.headers.get("x-request-id") is None

    async def test_custom_state_attr(self):
        mw = request_id(state_attr="trace_id")()
        request = build_request("GET", "/x")
        captured = {}

        async def cn(req):
            captured["trace"] = req.state.get("trace_id")
            captured["default"] = req.state.get("request_id")
            return Response.json({"ok": True})

        await mw.dispatch(request, cn)
        assert captured["trace"] is not None
        assert captured["default"] is None

    async def test_custom_generator(self):
        mw = request_id(generator=lambda: "fixed-id")()
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, passthrough)
        assert response.headers["x-request-id"] == "fixed-id"


class TestRequestIdDoesNotOverrideHandler:
    async def test_handler_set_id_wins(self):
        mw = RequestIdMiddleware()
        cn = call_next_returning(
            Response.json({"ok": True}).with_header("x-request-id", "handler-id")
        )
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, cn)
        assert response.headers["x-request-id"] == "handler-id"
