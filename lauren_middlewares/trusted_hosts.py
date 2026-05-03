"""Trusted-Hosts middleware.

Reject requests whose ``Host`` header isn't in an allow-list. This
defends against HTTP Host header attacks (cache poisoning, password-reset
poisoning, routing to the wrong virtual host) and is **strongly recommended**
for any service exposed beyond a managed load balancer that already enforces
the same check.

Patterns
--------

The allow-list accepts:

* exact hosts: ``"example.com"`` (matches with or without ``:PORT``);
* leading-wildcard subdomains: ``"*.example.com"`` (matches
  ``"app.example.com"`` and ``"deep.app.example.com"``, but **not**
  ``"example.com"`` — add it explicitly if you want both);
* the bare wildcard: ``"*"`` matches anything (effectively disables
  the check; included only so users can wire the middleware in early
  and tighten the list later).

The check is **case-insensitive** and the optional ``:PORT`` suffix in
the ``Host`` header is stripped before matching.
"""

from __future__ import annotations

from typing import Iterable

from lauren import Request, Response, middleware


def _split_host_port(host_header: str) -> str:
    # Strip ":port"; leave IPv6 brackets alone.
    if host_header.startswith("["):
        # IPv6 — find the closing bracket.
        end = host_header.find("]")
        if end == -1:
            return host_header.lower()
        return host_header[: end + 1].lower()
    if ":" in host_header:
        return host_header.split(":", 1)[0].lower()
    return host_header.lower()


def _matches(host: str, pattern: str) -> bool:
    pattern = pattern.lower()
    if pattern == "*":
        return True
    if pattern.startswith("*."):
        suffix = pattern[1:]  # ".example.com"
        return host.endswith(suffix) and host != suffix.lstrip(".")
    return host == pattern


def trusted_hosts(
    *,
    allowed_hosts: Iterable[str],
    www_redirect: bool = False,
) -> type:
    """Build a configured trusted-hosts middleware class.

    Parameters
    ----------
    allowed_hosts:
        Iterable of host patterns (see module docstring).
    www_redirect:
        When True and the requested host matches an allowed pattern
        with a ``www.`` prefix stripped, issue a 301 redirect to the
        canonical (non-``www``) URL. Default False.
    """
    cfg_allowed = tuple(allowed_hosts)
    if not cfg_allowed:
        raise ValueError("trusted_hosts requires at least one allowed host pattern")
    cfg_www_redirect = bool(www_redirect)

    async def dispatch(self, request: Request, call_next):
        host_header = request.headers.get("host", "")
        if not host_header:
            return Response.json(
                {
                    "error": {
                        "code": "missing_host_header",
                        "message": "Host header is required",
                    }
                },
                status=400,
            )

        host = _split_host_port(host_header)

        if cfg_www_redirect and host.startswith("www."):
            stripped = host[4:]
            if any(_matches(stripped, pat) for pat in cfg_allowed):
                # Build a redirect to the canonical host.
                # Keep the rest of the URL intact (path + query).
                new_url = (
                    f"//{stripped}{request.path}"
                    if not request.url.startswith("http")
                    else request.url.replace(f"//{host}", f"//{stripped}", 1)
                )
                return Response.redirect(new_url, status=301)

        if not any(_matches(host, pat) for pat in cfg_allowed):
            return Response.json(
                {
                    "error": {
                        "code": "untrusted_host",
                        "message": "Host is not in the allow-list",
                        "detail": {"host": host},
                    }
                },
                status=400,
            )

        return await call_next(request)

    cls = type(
        "ConfiguredTrustedHostsMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Trusted-hosts middleware configured by lauren_middlewares.trusted_hosts().",
            "_trusted_hosts_config": {
                "allowed_hosts": cfg_allowed,
                "www_redirect": cfg_www_redirect,
            },
        },
    )
    return middleware()(cls)


# Default-configured class — wildcards everything (no protection).
# Included for symmetry with the other modules; users SHOULD configure
# explicit hosts in production.
TrustedHostsMiddleware = trusted_hosts(allowed_hosts=["*"])
TrustedHostsMiddleware.__name__ = "TrustedHostsMiddleware"
TrustedHostsMiddleware.__qualname__ = "TrustedHostsMiddleware"
