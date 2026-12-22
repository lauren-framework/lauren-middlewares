"""HTTPS-redirect middleware.

Redirects plain-HTTP requests to the same URL with the ``https://`` scheme.

Behind a TLS-terminating proxy the application only sees HTTP, so something has to say
which scheme the client used. ``X-Forwarded-Proto`` is client-controlled until a proxy
you trust writes it, so it is ignored unless you say which peers to believe:

* ``LaurenFactory.create(..., proxy=ProxyConfig(trusted=[...]))`` (recommended): Lauren
  resolves ``request.scheme`` for the whole application, and this middleware uses it;
* ``trusted_proxies=[...]`` here, for this middleware alone.

Without either, a proxied HTTPS request looks like HTTP and is redirected again and
again. A warning is logged the first time a request looks like that.
"""

from __future__ import annotations

import ipaddress
import logging
from collections.abc import Callable, Iterable
from typing import Any

from lauren import CallNext, Request, Response, middleware

from ._support import (
    MiddlewareOptionError,
    as_tuple,
    client_authority,
    error_response,
    path_and_query,
)

logger = logging.getLogger("lauren_middlewares.https_redirect")

#: ``trusted_proxies`` value for a proxy on the same machine.
LOOPBACK_PROXIES: tuple[str, ...] = ("127.0.0.1", "::1")


def _compile_proxies(names: tuple[str, ...]) -> Callable[[str | None], bool]:
    """Compile addresses, networks, ``"unix"`` and ``"*"`` into a peer predicate."""
    networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for name in names:
        if name in ("*", "unix"):
            continue
        try:
            networks.append(ipaddress.ip_network(name, strict=False))
        except ValueError:
            raise MiddlewareOptionError(
                f"https_redirect.trusted_proxies: {name!r} is not an IP address, "
                "a CIDR network, 'unix' or '*'"
            ) from None

    def is_trusted(host: str | None) -> bool:
        if "*" in names:
            return True
        if not host or host == "unix":
            return "unix" in names
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            return False
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
            address = address.ipv4_mapped
        return any(address in network for network in networks)

    return is_trusted


def https_redirect(
    *,
    status: int = 307,
    permanent: bool = False,
    exempt_paths: str | Iterable[str] = (),
    trusted_proxies: str | Iterable[str] = (),
) -> type[Any]:
    """Build a configured HTTPS-redirect middleware class.

    Parameters
    ----------
    status:
        Redirect status code. The default 307 keeps the method and body.
    permanent:
        Shorthand for ``status=301``.
    exempt_paths:
        Path prefixes that are not redirected, such as a health check an internal
        load balancer calls over HTTP. ``"/health"`` also covers ``"/healthz"``.
    trusted_proxies:
        Addresses and CIDR networks of the proxies whose ``X-Forwarded-Proto`` is
        believed (also ``"unix"`` for Unix-socket peers and ``"*"`` for any peer).
        The last value in the header counts: it is the one the direct peer wrote.
        Not needed when the application has a ``ProxyConfig``.
    """
    if permanent:
        status = 301
    if status not in (301, 302, 303, 307, 308):
        raise MiddlewareOptionError(
            f"https_redirect.status must be one of 301/302/303/307/308; got {status}"
        )
    exempt = as_tuple(exempt_paths)
    proxies = as_tuple(trusted_proxies)
    is_trusted = _compile_proxies(proxies)
    warned = False

    def is_https(request: Request) -> bool:
        nonlocal warned
        if request.scheme == "https":
            return True
        forwarded = ",".join(request.headers.getall("x-forwarded-proto"))
        if forwarded.rpartition(",")[2].strip().lower() != "https":
            return False
        if is_trusted(request.client.host):
            return True
        if not warned:
            warned = True
            logger.warning(
                "https_redirect() ignored 'X-Forwarded-Proto: https' from an untrusted peer. "
                "If that peer is your proxy, clients are now in a redirect loop: configure "
                "LaurenFactory.create(proxy=ProxyConfig(trusted=[...])) or pass "
                "trusted_proxies=[...]."
            )
        return False

    async def dispatch(self: Any, request: Request, call_next: CallNext) -> Response:
        if request.path.startswith(exempt) or is_https(request):
            return await call_next(request)
        if not request.headers.get("host"):
            # Without a Host header there is no URL to redirect to.
            return await call_next(request)
        authority = client_authority(request)
        if authority is None:
            return error_response(400, "invalid_host_header", "Host header is not valid")
        host, port = authority
        # The HTTP default port does not serve HTTPS; other ports are kept as they are.
        netloc = host if port in (None, 80, 443) else f"{host}:{port}"
        return Response.redirect(f"https://{netloc}{path_and_query(request)}", status=status)

    cls = type(
        "ConfiguredHttpsRedirectMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "HTTPS-redirect middleware built by lauren_middlewares.https_redirect().",
            "_https_redirect_config": {
                "status": status,
                "exempt_paths": exempt,
                "trusted_proxies": proxies,
            },
        },
    )
    return middleware()(cls)


# Default-configured class.
HttpsRedirectMiddleware = https_redirect()
HttpsRedirectMiddleware.__name__ = "HttpsRedirectMiddleware"
HttpsRedirectMiddleware.__qualname__ = "HttpsRedirectMiddleware"
