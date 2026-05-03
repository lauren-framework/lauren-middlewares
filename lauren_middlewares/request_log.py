"""Structured request-log (access-log) middleware.

Emits one log line per request through a user-supplied callable. The
default callable is ``print``-equivalent; in production you'll usually
pass either Lauren's structured logger or your own JSON-friendly sink.

Each emitted record is a plain ``dict`` (so it serializes cleanly via
``json.dumps`` or ``ConsoleLogger.log``). Default fields:

* ``method``, ``path``, ``status``
* ``duration_ms`` (rounded to 2 d.p.)
* ``client`` (the request's client host or "anonymous")
* ``request_id`` (read from ``request.state``; falls back to "-")
* ``route`` (templated route, e.g. ``/users/{id}``, when available)
"""

from __future__ import annotations

import time
from typing import Any, Callable, Iterable

from lauren import Request, Response, middleware


_DEFAULT_FIELDS = (
    "method",
    "path",
    "status",
    "duration_ms",
    "client",
    "request_id",
    "route",
)


def _default_emit(record: dict[str, Any]) -> None:
    # Stdlib-only fallback. Most users will pass a structured logger.
    print(record)


def request_log(
    *,
    emit: Callable[[dict[str, Any]], None] = _default_emit,
    request_id_state_attr: str = "request_id",
    fields: Iterable[str] = _DEFAULT_FIELDS,
    extra_extractor: Callable[[Request, Response, float], dict[str, Any]] | None = None,
) -> type:
    """Build a configured request-log middleware class.

    Parameters
    ----------
    emit:
        Called with the emitted record. Use ``logger.log_record`` or
        ``logger.info(json.dumps(rec))`` to integrate with your
        structured-logging pipeline.
    request_id_state_attr:
        Attribute on ``request.state`` to read the request ID from.
        Defaults to ``"request_id"`` (matches
        :func:`lauren_middlewares.request_id`'s default).
    fields:
        Whitelist of fields to include in the record. Use this to drop
        defaults you don't want.
    extra_extractor:
        Optional callable ``(request, response, duration_seconds) -> dict``
        that returns additional fields merged into the record. Useful
        for adding tenant IDs, user IDs, etc.
    """
    cfg_emit = emit
    cfg_state_attr = request_id_state_attr
    cfg_fields = set(fields)
    cfg_extra = extra_extractor

    async def dispatch(self, request: Request, call_next):
        t0 = time.monotonic()
        # If something downstream raises, we still want to log it as a 500.
        try:
            response = await call_next(request)
        except Exception:
            duration = time.monotonic() - t0
            record = _build_record(
                request, None, duration, cfg_state_attr, cfg_fields
            )
            record["status"] = 500
            record["error"] = True
            if cfg_extra:
                try:
                    record.update(cfg_extra(request, None, duration))  # type: ignore[arg-type]
                except Exception:
                    record["extra_error"] = True
            try:
                cfg_emit(record)
            except Exception:
                pass  # never let logging swallow the original exception
            raise

        duration = time.monotonic() - t0
        record = _build_record(
            request, response, duration, cfg_state_attr, cfg_fields
        )
        if cfg_extra:
            try:
                record.update(cfg_extra(request, response, duration))
            except Exception:
                record["extra_error"] = True
        try:
            cfg_emit(record)
        except Exception:
            pass
        return response

    cls = type(
        "ConfiguredRequestLogMiddleware",
        (),
        {
            "dispatch": dispatch,
            "__doc__": "Request-log middleware configured by lauren_middlewares.request_log().",
        },
    )
    return middleware()(cls)


def _build_record(
    request: Request,
    response: Response | None,
    duration_seconds: float,
    state_attr: str,
    fields: set[str],
) -> dict[str, Any]:
    rec: dict[str, Any] = {}
    if "method" in fields:
        rec["method"] = request.method
    if "path" in fields:
        rec["path"] = request.path
    if "status" in fields and response is not None:
        rec["status"] = response.status
    if "duration_ms" in fields:
        rec["duration_ms"] = round(duration_seconds * 1000, 2)
    if "client" in fields:
        client = getattr(request, "client", None)
        rec["client"] = (
            getattr(client, "host", None) if client is not None else None
        ) or "anonymous"
    if "request_id" in fields:
        rid = request.state.get(state_attr) if hasattr(request, "state") else None
        rec["request_id"] = rid or "-"
    if "route" in fields:
        try:
            rec["route"] = request.get_route_template() or "-"
        except Exception:
            rec["route"] = "-"
    return rec


# Default-configured class.
RequestLogMiddleware = request_log()
RequestLogMiddleware.__name__ = "RequestLogMiddleware"
RequestLogMiddleware.__qualname__ = "RequestLogMiddleware"
