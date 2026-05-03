"""Request body-size limit middleware.

Reject requests whose declared ``Content-Length`` exceeds the configured
maximum, *before* the body is even read. This is a cheap, fast-fail
defense against accidental or malicious oversize uploads — and it
complements the framework's own ``max_body_size`` (which catches the
case where ``Content-Length`` was lied about and the actual stream is
larger).

A 413 ``Payload Too Large`` is returned with a structured error envelope.
"""

from __future__ import annotations

from lauren import Request, Response, middleware


def body_size_limit(
    *,
    max_bytes: int,
    methods_with_body: tuple[str, ...] = ("POST", "PUT", "PATCH"),
) -> type:
    """Build a configured body-size-limit middleware class.

    Parameters
    ----------
    max_bytes:
        Maximum permitted ``Content-Length`` value, in bytes.
    methods_with_body:
        Tuple of methods whose bodies will be validated. Default checks
        ``POST``, ``PUT``, and ``PATCH`` only — ``GET`` / ``DELETE`` /
        ``HEAD`` are pass-through.
    """
    if max_bytes < 1:
        raise ValueError("body_size_limit.max_bytes must be ≥ 1")
    cfg_max = int(max_bytes)
    cfg_methods = tuple(m.upper() for m in methods_with_body)

    async def dispatch(self, request: Request, call_next):
        if request.method.upper() not in cfg_methods:
            return await call_next(request)

        content_length_header = request.headers.get("content-length")
        if content_length_header is None:
            # Chunked / unknown — let the framework's own max_body_size
            # check it as bytes flow in.
            return await call_next(request)

        try:
            declared = int(content_length_header)
        except (TypeError, ValueError):
            return Response.json(
                {
                    "error": {
                        "code": "invalid_content_length",
                        "message": "Content-Length header is not a valid integer",
                    }
                },
                status=400,
            )

        if declared > cfg_max:
            return Response.json(
                {
                    "error": {
                        "code": "request_body_too_large",
                        "message": f"request body exceeds maximum of {cfg_max} bytes",
                        "detail": {"limit": cfg_max, "declared": declared},
                    }
                },
                status=413,
            )

        return await call_next(request)

    cls = type(
        "ConfiguredBodySizeLimitMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Body-size-limit middleware configured by lauren_middlewares.body_size_limit().",
            "_body_size_config": {"max_bytes": cfg_max, "methods": cfg_methods},
        },
    )
    return middleware()(cls)


# Default-configured class — 1 MiB cap.
BodySizeLimitMiddleware = body_size_limit(max_bytes=1024 * 1024)
BodySizeLimitMiddleware.__name__ = "BodySizeLimitMiddleware"
BodySizeLimitMiddleware.__qualname__ = "BodySizeLimitMiddleware"
