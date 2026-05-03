"""Cross-Origin Resource Sharing (CORS) middleware.

Implements the W3C CORS spec with the configuration knobs you'd expect
from Starlette / FastAPI:

* ``allow_origins`` — exact origins (``"https://example.com"``) or the
  wildcard ``"*"``;
* ``allow_origin_regex`` — pattern alternative to ``allow_origins`` for
  dynamic subdomains;
* ``allow_methods`` — methods echoed in preflight responses;
* ``allow_headers`` — headers echoed in preflight responses; ``"*"``
  disables the explicit list (and the spec then permits any header
  *except* when credentials are involved);
* ``allow_credentials`` — when ``True``, credentials may be sent. The
  spec forbids combining credentials with the ``"*"`` origin/method/header
  wildcards, so the middleware substitutes the request's actual values
  in those positions;
* ``expose_headers`` — added as ``Access-Control-Expose-Headers`` on
  every response;
* ``max_age`` — preflight cache duration in seconds (default 600).

For preflight (``OPTIONS`` with an ``Origin`` and
``Access-Control-Request-Method`` header), the middleware short-circuits
the chain and returns a 204 directly. For simple/actual requests it
calls ``call_next`` and decorates the response with the appropriate
CORS headers.
"""

from __future__ import annotations

import re
from typing import Iterable

from lauren import Request, Response, middleware


_ALL = "*"

_DEFAULT_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD")


def _build_cors_dispatch(
    *,
    allow_origins: tuple[str, ...],
    allow_origin_regex: re.Pattern[str] | None,
    allow_methods: tuple[str, ...],
    allow_headers: tuple[str, ...],
    allow_credentials: bool,
    expose_headers: tuple[str, ...],
    max_age: int,
):
    """Return a ``dispatch`` coroutine bound to the given configuration."""

    allow_methods_upper = {m.upper() for m in allow_methods}

    def origin_allowed(origin: str) -> bool:
        if _ALL in allow_origins:
            return True
        if origin in allow_origins:
            return True
        if allow_origin_regex is not None and allow_origin_regex.fullmatch(origin):
            return True
        return False

    def allow_origin_value(origin: str) -> str:
        # Credentials + "*" is invalid per spec — echo the (validated)
        # request origin instead.
        if allow_credentials:
            return origin
        if _ALL in allow_origins and allow_origin_regex is None:
            return _ALL
        return origin

    def build_preflight(request: Request, origin: str) -> Response:
        req_method = request.headers.get("access-control-request-method", "")
        req_headers = request.headers.get("access-control-request-headers", "")

        if req_method.upper() not in allow_methods_upper:
            # Fail closed — return 204 with no CORS headers; browser rejects.
            return Response.empty(204)

        headers: dict[str, str] = {
            "access-control-allow-origin": allow_origin_value(origin),
            "access-control-allow-methods": ", ".join(allow_methods),
            "access-control-max-age": str(max_age),
            "vary": "Origin",
        }
        if allow_credentials:
            headers["access-control-allow-credentials"] = "true"

        if _ALL in allow_headers and not allow_credentials:
            headers["access-control-allow-headers"] = "*"
        elif allow_headers:
            if _ALL in allow_headers:
                # credentials + wildcard headers — echo the request's headers
                # if it sent any, otherwise omit the response header (the
                # spec lets the browser fall back to the simple-request
                # header allow-list).
                if req_headers:
                    headers["access-control-allow-headers"] = req_headers
            else:
                headers["access-control-allow-headers"] = ", ".join(allow_headers)

        return Response.empty(204).with_headers(headers)

    def decorate_actual(response: Response, origin: str) -> Response:
        headers: dict[str, str] = {
            "access-control-allow-origin": allow_origin_value(origin),
        }
        if allow_credentials:
            headers["access-control-allow-credentials"] = "true"
        if expose_headers:
            headers["access-control-expose-headers"] = ", ".join(expose_headers)

        # Append-or-set Vary: Origin so caches and CDNs key by origin.
        existing_vary = response.headers.get("vary", "")
        vary_parts = [v.strip() for v in existing_vary.split(",") if v.strip()]
        if not any(p.lower() == "origin" for p in vary_parts):
            vary_parts.append("Origin")
        headers["vary"] = ", ".join(vary_parts)

        return response.with_headers(headers)

    async def dispatch(self, request: Request, call_next):
        origin = request.headers.get("origin")
        if not origin:
            return await call_next(request)

        if not origin_allowed(origin):
            # Origin rejected: do NOT echo it. Pass through so the response
            # carries no CORS headers — browser will reject as expected.
            return await call_next(request)

        if (
            request.method == "OPTIONS"
            and "access-control-request-method" in request.headers
        ):
            return build_preflight(request, origin)

        response = await call_next(request)
        return decorate_actual(response, origin)

    return dispatch


def cors(
    *,
    allow_origins: Iterable[str] = (_ALL,),
    allow_origin_regex: str | None = None,
    allow_methods: Iterable[str] = _DEFAULT_METHODS,
    allow_headers: Iterable[str] = (_ALL,),
    allow_credentials: bool = False,
    expose_headers: Iterable[str] = (),
    max_age: int = 600,
) -> type:
    """Build a configured CORS middleware class.

    Examples
    --------

    Simple — allow a known origin::

        use_middlewares(cors(allow_origins=["https://example.com"]))

    Subdomain wildcard via regex::

        use_middlewares(cors(allow_origin_regex=r"https://[^.]+\\.example\\.com"))

    Authenticated cross-origin requests::

        use_middlewares(cors(
            allow_origins=["https://app.example.com"],
            allow_credentials=True,
            allow_headers=["authorization", "content-type"],
            expose_headers=["x-request-id"],
        ))
    """

    cfg_allow_origins = tuple(allow_origins)
    cfg_allow_origin_regex = (
        re.compile(allow_origin_regex) if allow_origin_regex else None
    )
    cfg_allow_methods = tuple(m.upper() for m in allow_methods)
    cfg_allow_headers = tuple(allow_headers)
    cfg_allow_credentials = bool(allow_credentials)
    cfg_expose_headers = tuple(expose_headers)
    cfg_max_age = int(max_age)

    if (
        cfg_allow_credentials
        and _ALL in cfg_allow_origins
        and cfg_allow_origin_regex is None
    ):
        raise ValueError(
            "CORS configuration error: allow_credentials=True is incompatible with "
            "allow_origins=['*']. Specify explicit origins or use allow_origin_regex."
        )

    dispatch = _build_cors_dispatch(
        allow_origins=cfg_allow_origins,
        allow_origin_regex=cfg_allow_origin_regex,
        allow_methods=cfg_allow_methods,
        allow_headers=cfg_allow_headers,
        allow_credentials=cfg_allow_credentials,
        expose_headers=cfg_expose_headers,
        max_age=cfg_max_age,
    )

    cls = type(
        "ConfiguredCorsMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "CORS middleware configured by lauren_middlewares.cors().",
            # Snapshot the config on the class for introspection / debugging.
            "_cors_config": {
                "allow_origins": cfg_allow_origins,
                "allow_origin_regex": cfg_allow_origin_regex,
                "allow_methods": cfg_allow_methods,
                "allow_headers": cfg_allow_headers,
                "allow_credentials": cfg_allow_credentials,
                "expose_headers": cfg_expose_headers,
                "max_age": cfg_max_age,
            },
        },
    )
    return middleware()(cls)


# A ready-to-use default-config class for users who don't need to tune anything.
CorsMiddleware = cors()
CorsMiddleware.__name__ = "CorsMiddleware"
CorsMiddleware.__qualname__ = "CorsMiddleware"
