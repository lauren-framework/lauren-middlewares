"""Request-ID propagation middleware.

* A well-formed ID in the incoming request is kept, so it follows a request across
  services. Anything else is replaced: the value ends up in logs and in the response.
* Without one, a fresh UUIDv4 hex is generated.
* The ID is stored on ``request.state`` and added to the response.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from typing import Any

from lauren import CallNext, Request, Response, middleware

from ._support import MiddlewareOptionError, reject_async

# Covers UUIDs, ULIDs, W3C trace IDs, base64 and "Root=1-...;Parent=..." forms, and
# leaves out whitespace, quotes and markup.
_INBOUND_ID = re.compile(r"[A-Za-z0-9._:;,=+/@~|-]{1,200}")


def _default_id() -> str:
    return uuid.uuid4().hex


def request_id(
    *,
    header_name: str = "x-request-id",
    state_attr: str = "request_id",
    generator: Callable[[], str] = _default_id,
    trust_inbound: bool = True,
) -> type[Any]:
    """Build a configured request-ID middleware class.

    Parameters
    ----------
    header_name:
        Header read from the request and written on the response.
    state_attr:
        Attribute set on ``request.state``.
    generator:
        Returns a fresh ID.
    trust_inbound:
        ``False`` always creates a new ID, for a service at the edge that should be
        the source of truth. ``True`` keeps an inbound ID of at most 200 characters
        from ``A-Z a-z 0-9 . _ : ; , = + / @ ~ | -``.
    """
    if not header_name:
        raise MiddlewareOptionError("request_id.header_name must not be empty")
    reject_async("request_id.generator", generator)
    header = header_name.lower()
    trust = bool(trust_inbound)

    async def dispatch(self: Any, request: Request, call_next: CallNext) -> Response:
        inbound = request.headers.get(header) if trust else None
        rid = inbound if inbound and _INBOUND_ID.fullmatch(inbound) else generator()
        request.state.set(state_attr, rid)

        response = await call_next(request)
        # A handler may have chosen its own.
        if response.headers.get(header):
            return response
        return response.with_header(header, rid)

    cls = type(
        "ConfiguredRequestIdMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Request-ID middleware configured by lauren_middlewares.request_id().",
            "_request_id_config": {
                "header_name": header,
                "state_attr": state_attr,
                "trust_inbound": trust,
            },
        },
    )
    return middleware()(cls)


# Default-configured class.
RequestIdMiddleware = request_id()
RequestIdMiddleware.__name__ = "RequestIdMiddleware"
RequestIdMiddleware.__qualname__ = "RequestIdMiddleware"
