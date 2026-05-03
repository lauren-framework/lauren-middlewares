"""Unit tests for GZip compression middleware."""

from __future__ import annotations

import gzip as _gzip

import pytest

from lauren import Response

from lauren_middlewares import GZipMiddleware, gzip

from ..conftest import build_request, call_next_returning


class TestGZipConfiguration:
    def test_factory_returns_decorated_class(self):
        cls = gzip()
        assert hasattr(cls, "dispatch")
        assert "__lauren_middleware__" in cls.__dict__

    def test_default_class_is_usable(self):
        assert hasattr(GZipMiddleware, "dispatch")

    def test_minimum_size_validation(self):
        with pytest.raises(ValueError, match="minimum_size"):
            gzip(minimum_size=-1)

    def test_compresslevel_validation(self):
        with pytest.raises(ValueError, match="compresslevel"):
            gzip(compresslevel=0)
        with pytest.raises(ValueError, match="compresslevel"):
            gzip(compresslevel=10)


class TestGZipDispatch:
    async def test_skips_when_client_doesnt_accept_gzip(self):
        mw = gzip(minimum_size=10)()
        big_body = b"x" * 10_000
        cn = call_next_returning(
            Response.json({"data": big_body.decode()}).with_header(
                "content-type", "application/json"
            )
        )
        request = build_request("GET", "/x")  # no Accept-Encoding
        response = await mw.dispatch(request, cn)
        assert response.headers.get("content-encoding") is None

    async def test_compresses_large_compressible_body(self):
        mw = gzip(minimum_size=100)()
        big = ("hello world! " * 200).encode()  # ~2.6 KB, very compressible
        cn = call_next_returning(
            Response(big, status=200).with_header("content-type", "text/plain")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip, deflate, br"})
        response = await mw.dispatch(request, cn)
        assert response.headers.get("content-encoding") == "gzip"
        # Decompressing should give us the original.
        assert _gzip.decompress(response.body) == big
        # Content-Length must reflect the compressed size.
        assert int(response.headers["content-length"]) == len(response.body)
        # Smaller than original.
        assert len(response.body) < len(big)

    async def test_skips_below_minimum_size(self):
        mw = gzip(minimum_size=1024)()
        small = b"hello"
        cn = call_next_returning(
            Response(small).with_header("content-type", "text/plain")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        assert response.headers.get("content-encoding") is None
        assert response.body == small

    async def test_skips_non_compressible_media_type(self):
        mw = gzip(minimum_size=10)()
        body = b"\x00" * 5000
        cn = call_next_returning(
            Response(body).with_header("content-type", "image/png")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        assert response.headers.get("content-encoding") is None

    async def test_skips_already_encoded(self):
        mw = gzip()()
        body = b"already-encoded-payload" * 200
        cn = call_next_returning(
            Response(body)
            .with_header("content-type", "text/plain")
            .with_header("content-encoding", "br")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        # Content-encoding is unchanged.
        assert response.headers.get("content-encoding") == "br"
        assert response.body == body

    async def test_skips_streaming_responses(self):
        mw = gzip()()

        async def stream():
            yield b"chunk1"
            yield b"chunk2"

        cn = call_next_returning(
            Response.stream(stream(), media_type="text/plain")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        # Streamed responses are not touched.
        assert response.headers.get("content-encoding") is None

    async def test_vary_accept_encoding_added(self):
        mw = gzip(minimum_size=10)()
        body = ("a" * 1000).encode()
        cn = call_next_returning(
            Response(body).with_header("content-type", "text/plain")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        assert "Accept-Encoding" in response.headers["vary"]

    async def test_existing_vary_preserved(self):
        mw = gzip(minimum_size=10)()
        body = ("a" * 1000).encode()
        cn = call_next_returning(
            Response(body)
            .with_header("content-type", "text/plain")
            .with_header("vary", "Origin")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        v = response.headers["vary"]
        assert "Origin" in v
        assert "Accept-Encoding" in v

    async def test_compressible_types_custom(self):
        mw = gzip(minimum_size=10, compressible_types=["application/x-foo"])()
        body = ("abc" * 1000).encode()
        # Default text/plain is no longer compressible.
        cn = call_next_returning(
            Response(body).with_header("content-type", "text/plain")
        )
        request = build_request("GET", "/x", {"accept-encoding": "gzip"})
        response = await mw.dispatch(request, cn)
        assert response.headers.get("content-encoding") is None

        # But application/x-foo is.
        cn2 = call_next_returning(
            Response(body).with_header("content-type", "application/x-foo")
        )
        response2 = await mw.dispatch(request, cn2)
        assert response2.headers.get("content-encoding") == "gzip"
