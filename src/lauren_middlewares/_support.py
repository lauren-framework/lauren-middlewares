"""Helpers shared by the middleware modules (private)."""

from __future__ import annotations

import inspect
import re
from collections.abc import Iterable
from typing import Any
from urllib.parse import urlsplit

from lauren import Request, Response
from lauren.exceptions import MiddlewareConfigError


class MiddlewareOptionError(MiddlewareConfigError, ValueError):
    """A middleware factory received an invalid option.

    It is Lauren's :class:`~lauren.exceptions.MiddlewareConfigError`, so it reads like
    every other startup failure, and also a :class:`ValueError`, which is what a bad
    argument raises elsewhere in Python.
    """


def as_tuple(value: str | Iterable[str]) -> tuple[str, ...]:
    """Return the strings as a tuple; a bare string is one entry, not its characters."""
    return (value,) if isinstance(value, str) else tuple(value)


def reject_async(option: str, hook: Any) -> None:
    """Fail at configuration time when a hook that is never awaited is a coroutine function."""
    if inspect.iscoroutinefunction(hook) or inspect.iscoroutinefunction(type(hook).__call__):
        raise MiddlewareOptionError(f"{option} must be a regular function, not an async one")


def error_response(
    status: int, code: str, message: str, detail: dict[str, Any] | None = None
) -> Response:
    """Build the ``{"error": {...}}`` envelope the middlewares short-circuit with."""
    error: dict[str, Any] = {"code": code, "message": message}
    if detail is not None:
        error["detail"] = detail
    return Response.json({"error": error}, status=status)


def with_vary(response: Response, *names: str) -> Response:
    """Add names to ``Vary``, keeping every existing value (also from repeated headers)."""
    current = [
        part.strip()
        for value in response.headers.getall("vary")
        for part in value.split(",")
        if part.strip()
    ]
    seen = {part.lower() for part in current}
    missing = [name for name in names if name.lower() not in seen]
    if "*" in seen or not missing:
        return response
    return response.with_header("vary", ", ".join([*current, *missing]))


# A DNS name, an IPv4 address or a bracketed IPv6 literal, with an optional port. Anything
# else in a Host header (spaces, "@", "/", ...) is an attack or a broken client.
_AUTHORITY = re.compile(
    r"(?P<host>\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9_][A-Za-z0-9_.-]*)(?::(?P<port>[0-9]{1,5}))?"
)


def client_authority(request: Request) -> tuple[str, int | None] | None:
    """The ``(host, port)`` the client addressed, or ``None`` for a malformed ``Host``.

    This is ``request.host``: a proxy trusted through ``ProxyConfig`` may have supplied
    it. When Lauren refuses the ``Host`` header it falls back to the server's own
    address, which says nothing about the client, so the header value is used instead.
    The port is ``None`` when it is the default one.
    """
    match = _AUTHORITY.fullmatch((request.headers.get("host") or "").strip())
    if match is None:
        return None
    named = match["host"].lower().rstrip(".")
    host = request.host.lower().rstrip(".")
    server = (request.server.host or "").lower()
    if host != named and host in (server, f"[{server}]"):
        return named, int(match["port"]) if match["port"] else None
    return host, urlsplit(request.full_url).port


def path_and_query(request: Request) -> str:
    """The public, percent-encoded path (with ``root_path``) and query of the request."""
    parts = urlsplit(request.full_url)
    path = parts.path if parts.path.startswith("/") else "/"
    return f"{path}?{parts.query}" if parts.query else path
