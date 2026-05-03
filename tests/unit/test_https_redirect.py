"""Unit tests for HTTPS-redirect middleware."""

from __future__ import annotations

import pytest

from lauren_middlewares import HttpsRedirectMiddleware, https_redirect

from ..conftest import build_request, passthrough


class TestHttpsRedirectConfiguration:
    def test_invalid_status_rejected(self):
        with pytest.raises(ValueError, match="status"):
            https_redirect(status=200)

    def test_permanent_flag_sets_301(self):
        cls = https_redirect(permanent=True)
        assert cls._https_redirect_config["status"] == 301


class TestHttpsRedirectBehaviour:
    async def test_https_request_passes_through(self):
        mw = HttpsRedirectMiddleware()
        request = build_request(
            "GET",
            "/x",
            {"host": "example.com", "x-forwarded-proto": "https"},
        )
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200

    async def test_http_request_redirected(self):
        mw = HttpsRedirectMiddleware()
        request = build_request(
            "GET",
            "/x",
            {"host": "example.com", "x-forwarded-proto": "http"},
        )
        response = await mw.dispatch(request, passthrough)
        assert response.status == 307
        assert response.headers["location"].startswith("https://example.com")

    async def test_default_status_is_307(self):
        mw = HttpsRedirectMiddleware()
        request = build_request(
            "GET", "/x", {"host": "example.com", "x-forwarded-proto": "http"}
        )
        response = await mw.dispatch(request, passthrough)
        assert response.status == 307

    async def test_permanent_uses_301(self):
        mw = https_redirect(permanent=True)()
        request = build_request(
            "GET", "/x", {"host": "example.com", "x-forwarded-proto": "http"}
        )
        response = await mw.dispatch(request, passthrough)
        assert response.status == 301

    async def test_exempt_paths_passes_through(self):
        mw = https_redirect(exempt_paths=("/health",))()
        request = build_request(
            "GET",
            "/health",
            {"host": "example.com", "x-forwarded-proto": "http"},
        )
        response = await mw.dispatch(request, passthrough)
        # Passthrough — got the 200 from the chained handler.
        assert response.status == 200

    async def test_left_most_x_forwarded_proto_wins(self):
        mw = HttpsRedirectMiddleware()
        request = build_request(
            "GET",
            "/x",
            {"host": "example.com", "x-forwarded-proto": "https, http"},
        )
        response = await mw.dispatch(request, passthrough)
        # https → no redirect.
        assert response.status == 200

    async def test_no_host_falls_through(self):
        # Without a Host header we can't build a useful Location; pass through.
        mw = HttpsRedirectMiddleware()
        request = build_request("GET", "/x", {"x-forwarded-proto": "http"})
        response = await mw.dispatch(request, passthrough)
        assert response.status == 200
