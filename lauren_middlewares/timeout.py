"""Per-request timeout middleware.

Wraps the downstream ``call_next`` in :func:`asyncio.wait_for`. If the
handler doesn't finish within the configured number of seconds the
middleware returns a 504 ``Gateway Timeout`` response with a structured
error envelope.

Caveats
-------

* **Streaming responses.** The timeout starts when the request enters
  this middleware and ends when ``call_next`` returns (i.e. when the
  handler has built the ``Response`` object). It does *not* time out
  while a streaming body is being yielded to the client — that's
  intentional, because long SSE / chunked downloads are usually
  legitimate.
* **Cancellation.** When the timeout fires, the in-flight handler
  receives a :class:`asyncio.CancelledError`. Make sure your handlers
  release locks / connections / cursors via ``finally`` blocks.
* **Subsequent middleware.** Anything *outside* this middleware in the
  onion still gets to run after the 504 — pair with request-log
  middleware if you want timeout events recorded.
"""

from __future__ import annotations

import asyncio

from lauren import Request, Response, middleware


def timeout(*, seconds: float) -> type:
    """Build a configured timeout middleware class.

    Parameters
    ----------
    seconds:
        Maximum number of seconds the handler chain may take. Must be
        positive. Fractional seconds are accepted.
    """
    if seconds <= 0:
        raise ValueError("timeout.seconds must be > 0")
    cfg_seconds = float(seconds)

    async def dispatch(self, request: Request, call_next):
        try:
            return await asyncio.wait_for(call_next(request), timeout=cfg_seconds)
        except asyncio.TimeoutError:
            return Response.json(
                {
                    "error": {
                        "code": "request_timeout",
                        "message": f"request did not complete within {cfg_seconds:g}s",
                        "detail": {"timeout_seconds": cfg_seconds},
                    }
                },
                status=504,
            )

    cls = type(
        "ConfiguredTimeoutMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Timeout middleware configured by lauren_middlewares.timeout().",
            "_timeout_config": {"seconds": cfg_seconds},
        },
    )
    return middleware()(cls)


# Default-configured class — 30 seconds.
TimeoutMiddleware = timeout(seconds=30)
TimeoutMiddleware.__name__ = "TimeoutMiddleware"
TimeoutMiddleware.__qualname__ = "TimeoutMiddleware"
