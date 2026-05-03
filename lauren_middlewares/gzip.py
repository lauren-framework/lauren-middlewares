"""GZip response compression middleware.

Compresses outgoing response bodies whose:

* media type starts with one of the configured ``compressible_types``
  (default: text/*, application/json, application/javascript,
  application/xml, image/svg+xml);
* uncompressed length exceeds ``minimum_size`` bytes (default 500);
* and the request advertises ``gzip`` in its ``Accept-Encoding`` header.

Streaming responses (``Response.stream`` / ``Response.sse``) are
**not** touched — compressing a stream-on-the-wire would buffer the
entire body, defeating the point. If you need streamed gzip, an upstream
ASGI middleware or a CDN is the right place.
"""

from __future__ import annotations

import gzip as _gzip
from typing import Iterable

from lauren import Request, Response, middleware


_DEFAULT_COMPRESSIBLE = (
    "text/",
    "application/json",
    "application/javascript",
    "application/xml",
    "application/x-ndjson",
    "image/svg+xml",
)


def gzip(
    *,
    minimum_size: int = 500,
    compresslevel: int = 6,
    compressible_types: Iterable[str] = _DEFAULT_COMPRESSIBLE,
) -> type:
    """Build a configured GZip compression middleware class.

    Parameters
    ----------
    minimum_size:
        Skip compression for response bodies smaller than this (bytes).
        The default of 500 avoids the per-message overhead on tiny
        responses where compression usually loses (gzip framing alone
        is ~20 bytes).
    compresslevel:
        ``zlib`` compression level 1-9. Higher = smaller + slower.
        Default of 6 is the standard sweet spot.
    compressible_types:
        Content-type prefixes considered compressible. Anything not
        starting with one of these is passed through unchanged.
    """
    if minimum_size < 0:
        raise ValueError("gzip.minimum_size must be ≥ 0")
    if not 1 <= compresslevel <= 9:
        raise ValueError("gzip.compresslevel must be in 1..9")

    cfg_minimum_size = int(minimum_size)
    cfg_compresslevel = int(compresslevel)
    cfg_compressible = tuple(compressible_types)

    def is_compressible(content_type: str) -> bool:
        ct = content_type.lower()
        return any(ct.startswith(t) for t in cfg_compressible)

    async def dispatch(self, request: Request, call_next):
        accept = request.headers.get("accept-encoding", "")
        if "gzip" not in accept.lower():
            return await call_next(request)

        response = await call_next(request)

        # Don't touch streamed responses.
        if response.stream_body is not None:
            return response

        # Already encoded? Don't double-compress.
        if response.headers.get("content-encoding"):
            return response

        body = response.body
        if len(body) < cfg_minimum_size:
            return response

        content_type = response.headers.get("content-type", "")
        if not is_compressible(content_type):
            return response

        compressed = _gzip.compress(body, compresslevel=cfg_compresslevel)

        # Honor the Vary: Accept-Encoding contract for caches/CDNs.
        existing_vary = response.headers.get("vary", "")
        vary_parts = [v.strip() for v in existing_vary.split(",") if v.strip()]
        if not any(p.lower() == "accept-encoding" for p in vary_parts):
            vary_parts.append("Accept-Encoding")

        return (
            response.with_body(compressed)
            .with_header("content-encoding", "gzip")
            .with_header("content-length", str(len(compressed)))
            .with_header("vary", ", ".join(vary_parts))
        )

    cls = type(
        "ConfiguredGZipMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "GZip middleware configured by lauren_middlewares.gzip().",
            "_gzip_config": {
                "minimum_size": cfg_minimum_size,
                "compresslevel": cfg_compresslevel,
                "compressible_types": cfg_compressible,
            },
        },
    )
    return middleware()(cls)


# Default-configured class for users who want zero ceremony.
GZipMiddleware = gzip()
GZipMiddleware.__name__ = "GZipMiddleware"
GZipMiddleware.__qualname__ = "GZipMiddleware"
