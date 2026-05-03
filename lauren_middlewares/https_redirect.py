"""HTTPS-redirect middleware.

Redirects plain-HTTP requests to the same URL with the ``https://``
scheme. The middleware honors the ``X-Forwarded-Proto`` header (set by
most reverse proxies / load balancers) so it works correctly behind a
TLS-terminating proxy.

Pair with :func:`lauren_middlewares.security_headers` (which ships HSTS
by default) to make the upgrade sticky on subsequent visits.
"""

from __future__ import annotations

from lauren import Request, Response, middleware


def _scheme_of(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-proto", "")
    if forwarded:
        # The header may legitimately be "https, http" through multiple proxies;
        # the leftmost is the most-recent client-facing scheme.
        return forwarded.split(",")[0].strip().lower()
    # Fall back to the URL the framework thinks we're using.
    return request.url.split("://", 1)[0].lower() if "://" in request.url else "http"


def https_redirect(
    *,
    status: int = 307,
    permanent: bool = False,
    exempt_paths: tuple[str, ...] = (),
) -> type:
    """Build a configured HTTPS-redirect middleware class.

    Parameters
    ----------
    status:
        Redirect status code. Default 307 preserves the request method
        and body (HTTP/1.1 spec). Use ``301`` for "permanent" redirects
        when you want browsers and search engines to remember the
        upgrade — though setting ``permanent=True`` is the more
        readable knob.
    permanent:
        Convenience flag — sets ``status=301`` if True.
    exempt_paths:
        Tuple of path prefixes that should NOT be redirected. Useful
        for healthcheck endpoints accessed by an internal load balancer
        over HTTP.
    """
    if permanent:
        status = 301

    if status not in (301, 302, 303, 307, 308):
        raise ValueError(
            f"https_redirect.status must be one of 301/302/303/307/308; got {status}"
        )

    cfg_status = status
    cfg_exempt = tuple(exempt_paths)

    async def dispatch(self, request: Request, call_next):
        if cfg_exempt and any(request.path.startswith(p) for p in cfg_exempt):
            return await call_next(request)

        scheme = _scheme_of(request)
        if scheme == "https":
            return await call_next(request)

        # Build the upgraded URL.
        host = request.headers.get("host", "")
        path_qs = request.path
        if "://" in request.url:
            # Try to grab everything after the host in the original URL.
            try:
                _, rest = request.url.split("://", 1)
                rest_path = rest[rest.find("/") :] if "/" in rest else "/"
                path_qs = rest_path
            except Exception:
                path_qs = request.path

        if not host:
            # Without a Host header we can't build a useful upgrade URL.
            # Fall through to call_next so the request still has a chance.
            return await call_next(request)

        new_url = f"https://{host}{path_qs}"
        return Response.redirect(new_url, status=cfg_status)

    cls = type(
        "ConfiguredHttpsRedirectMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "HTTPS-redirect middleware configured by lauren_middlewares.https_redirect().",
            "_https_redirect_config": {
                "status": cfg_status,
                "exempt_paths": cfg_exempt,
            },
        },
    )
    return middleware()(cls)


# Default-configured class.
HttpsRedirectMiddleware = https_redirect()
HttpsRedirectMiddleware.__name__ = "HttpsRedirectMiddleware"
HttpsRedirectMiddleware.__qualname__ = "HttpsRedirectMiddleware"
