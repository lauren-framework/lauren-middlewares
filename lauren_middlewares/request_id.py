"""Request-ID propagation middleware.

* If the incoming request has the configured ID header, that value is
  used (so request IDs propagate across hops in a service mesh).
* Otherwise a fresh UUIDv4 hex is generated.
* The chosen ID is stored on ``request.state`` (under the configured
  attribute name, default ``request_id``) so handlers, guards,
  extractors, and downstream middleware can read it.
* The same ID is added to the outgoing response under the same header
  name so callers can correlate.

Pair with the framework's structured logger to emit the request ID on
every log line — the result is grep-able correlation across all your
services.
"""

from __future__ import annotations

import uuid
from typing import Callable

from lauren import Request, Response, middleware


def _default_id() -> str:
    return uuid.uuid4().hex


def request_id(
    *,
    header_name: str = "x-request-id",
    state_attr: str = "request_id",
    generator: Callable[[], str] = _default_id,
    trust_inbound: bool = True,
) -> type:
    """Build a configured request-ID middleware class.

    Parameters
    ----------
    header_name:
        HTTP header read from the incoming request and written on the
        outgoing response. Default ``X-Request-ID``.
    state_attr:
        Attribute name to set on ``request.state``. Default
        ``request_id``.
    generator:
        Callable returning a fresh ID. Default is a 32-char UUIDv4 hex.
    trust_inbound:
        When ``True`` (default) and the inbound request carries the
        header, propagate that value. When ``False``, always mint a new
        ID — useful for edge nodes that should be the source of truth.
    """
    cfg_header = header_name.lower()
    cfg_state_attr = state_attr
    cfg_generator = generator
    cfg_trust = bool(trust_inbound)

    async def dispatch(self, request: Request, call_next):
        if cfg_trust:
            rid = request.headers.get(cfg_header) or cfg_generator()
        else:
            rid = cfg_generator()

        request.state.set(cfg_state_attr, rid)

        response = await call_next(request)
        # Only set if the handler hasn't already done so.
        if not response.headers.get(cfg_header):
            response = response.with_header(cfg_header, rid)
        return response

    cls = type(
        "ConfiguredRequestIdMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Request-ID middleware configured by lauren_middlewares.request_id().",
            "_request_id_config": {
                "header_name": cfg_header,
                "state_attr": cfg_state_attr,
                "trust_inbound": cfg_trust,
            },
        },
    )
    return middleware()(cls)


# Default-configured class.
RequestIdMiddleware = request_id()
RequestIdMiddleware.__name__ = "RequestIdMiddleware"
RequestIdMiddleware.__qualname__ = "RequestIdMiddleware"
