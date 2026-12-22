"""lauren-middlewares — batteries-included middlewares for the Lauren framework.

Every middleware in this package is exposed as a **factory function** that
returns a freshly-decorated middleware *class*. Lauren's
``use_middlewares(...)`` and ``LaurenFactory.create(global_middlewares=[...])``
both accept classes (the framework instantiates them through DI), so the
factory pattern lets users configure middleware while still handing the
framework a class:

.. code-block:: python

    from lauren import LaurenFactory
    from lauren_middlewares import (
        cors,
        rate_limit,
        gzip,
        security_headers,
        request_id,
        trusted_hosts,
        request_log,
        https_redirect,
        body_size_limit,
        timeout,
    )

    app = LaurenFactory.create(
        AppModule,
        global_middlewares=[
            request_id(),
            security_headers(),
            cors(allow_origins=["https://example.com"]),
            rate_limit(per_minute=60),
            gzip(minimum_size=1024),
        ],
    )

Each middleware is also exposed as a ready-to-use class
(``CorsMiddleware``, ``RateLimitMiddleware``, etc.) for cases where you
want the defaults without configuration — equivalent to calling the
factory with no arguments.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from ._support import MiddlewareOptionError
from .body_size_limit import BodySizeLimitMiddleware, body_size_limit
from .cors import CorsMiddleware, cors
from .ext.redis_rate_limit import RedisRateLimitStore
from .gzip import GZipMiddleware, gzip
from .https_redirect import LOOPBACK_PROXIES, HttpsRedirectMiddleware, https_redirect
from .rate_limit import (
    InMemoryRateLimitStore,
    RateLimitMiddleware,
    RateLimitStore,
    client_ip_key,
    rate_limit,
)
from .request_id import RequestIdMiddleware, request_id
from .request_log import RequestLogMiddleware, json_emit, request_log
from .security_headers import SecurityHeadersMiddleware, security_headers
from .timeout import TimeoutMiddleware, timeout
from .trusted_hosts import TrustedHostsMiddleware, trusted_hosts

try:
    __version__ = version("lauren-middlewares")
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = "0.0.0+unknown"

__all__ = [
    "LOOPBACK_PROXIES",
    "BodySizeLimitMiddleware",
    "CorsMiddleware",
    "GZipMiddleware",
    "HttpsRedirectMiddleware",
    "InMemoryRateLimitStore",
    "MiddlewareOptionError",
    "RateLimitMiddleware",
    "RateLimitStore",
    "RedisRateLimitStore",
    "RequestIdMiddleware",
    "RequestLogMiddleware",
    "SecurityHeadersMiddleware",
    "TimeoutMiddleware",
    "TrustedHostsMiddleware",
    "__version__",
    "body_size_limit",
    "client_ip_key",
    "cors",
    "gzip",
    "https_redirect",
    "json_emit",
    "rate_limit",
    "request_id",
    "request_log",
    "security_headers",
    "timeout",
    "trusted_hosts",
]
