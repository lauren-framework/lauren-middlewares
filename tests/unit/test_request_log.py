"""Unit tests for request-log middleware."""

from __future__ import annotations

import pytest

from lauren import Response

from lauren_middlewares import RequestLogMiddleware, request_log

from ..conftest import build_request, call_next_returning, passthrough


class _Sink:
    """Capture emitted log records for assertions."""

    def __init__(self) -> None:
        self.records: list[dict] = []

    def __call__(self, record: dict) -> None:
        self.records.append(record)


class TestRequestLogBasic:
    async def test_emits_one_record_per_request(self):
        sink = _Sink()
        mw = request_log(emit=sink)()
        request = build_request("GET", "/x")
        await mw.dispatch(request, passthrough)
        assert len(sink.records) == 1

    async def test_record_has_default_fields(self):
        sink = _Sink()
        mw = request_log(emit=sink)()
        request = build_request("POST", "/items")
        await mw.dispatch(request, passthrough)
        rec = sink.records[0]
        assert rec["method"] == "POST"
        assert rec["path"] == "/items"
        assert rec["status"] == 200
        assert "duration_ms" in rec
        assert rec["duration_ms"] >= 0
        assert "client" in rec
        assert "request_id" in rec

    async def test_request_id_pulled_from_state(self):
        sink = _Sink()
        mw = request_log(emit=sink)()

        async def cn(req):
            req.state.set("request_id", "rid-xyz")
            return Response.json({"ok": True})

        request = build_request("GET", "/x")
        # IMPORTANT: the request_id needs to be set BEFORE log middleware records,
        # but log middleware records AFTER call_next returns — so this works.
        await mw.dispatch(request, cn)
        assert sink.records[0]["request_id"] == "rid-xyz"

    async def test_client_field_extracted(self):
        sink = _Sink()
        mw = request_log(emit=sink)()
        request = build_request("GET", "/x", client_host="9.9.9.9")
        await mw.dispatch(request, passthrough)
        assert sink.records[0]["client"] == "9.9.9.9"


class TestRequestLogErrors:
    async def test_records_on_handler_exception(self):
        sink = _Sink()
        mw = request_log(emit=sink)()

        async def boom(req):
            raise RuntimeError("kaboom")

        request = build_request("GET", "/x")
        with pytest.raises(RuntimeError, match="kaboom"):
            await mw.dispatch(request, boom)

        assert len(sink.records) == 1
        rec = sink.records[0]
        assert rec["status"] == 500
        assert rec.get("error") is True

    async def test_swallows_exceptions_from_emit_callback(self):
        # If the user-supplied emit raises, the request must still succeed.
        def bad_emit(rec):
            raise IOError("disk full")

        mw = request_log(emit=bad_emit)()
        request = build_request("GET", "/x")
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200


class TestRequestLogConfiguration:
    async def test_extra_extractor_merges_in(self):
        sink = _Sink()

        def extra(req, resp, dur):
            return {"tenant": req.headers.get("x-tenant", "?")}

        mw = request_log(emit=sink, extra_extractor=extra)()
        request = build_request("GET", "/x", {"x-tenant": "acme"})
        await mw.dispatch(request, passthrough)
        assert sink.records[0]["tenant"] == "acme"

    async def test_field_whitelist(self):
        sink = _Sink()
        mw = request_log(emit=sink, fields=("method", "path"))()
        request = build_request("GET", "/x")
        await mw.dispatch(request, passthrough)
        rec = sink.records[0]
        assert "method" in rec
        assert "path" in rec
        assert "status" not in rec
        assert "duration_ms" not in rec
