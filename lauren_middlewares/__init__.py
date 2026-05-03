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
        cors, rate_limit, gzip, security_headers, request_id,
        trusted_hosts, request_log, https_redirect, body_size_limit, timeout,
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

from .body_size_limit import BodySizeLimitMiddleware, body_size_limit
from .cors import CorsMiddleware, cors
from .gzip import GZipMiddleware, gzip
from .https_redirect import HttpsRedirectMiddleware, https_redirect
from .rate_limit import (
    InMemoryRateLimitStore,
    RateLimitMiddleware,
    RateLimitStore,
    rate_limit,
)
from .request_id import RequestIdMiddleware, request_id
from .request_log import RequestLogMiddleware, request_log
from .security_headers import SecurityHeadersMiddleware, security_headers
from .timeout import TimeoutMiddleware, timeout
from .trusted_hosts import TrustedHostsMiddleware, trusted_hosts

try:
    from importlib.metadata import version

    __version__ = version("lauren-middlewares")
except Exception:
    __version__ = "0.1.0"

__all__ = [
    # CORS
    "CorsMiddleware",
    "cors",
    # Rate limiting
    "RateLimitMiddleware",
    "RateLimitStore",
    "InMemoryRateLimitStore",
    "rate_limit",
    # GZip compression
    "GZipMiddleware",
    "gzip",
    # Security headers
    "SecurityHeadersMiddleware",
    "security_headers",
    # Request ID
    "RequestIdMiddleware",
    "request_id",
    # Trusted hosts
    "TrustedHostsMiddleware",
    "trusted_hosts",
    # Request log
    "RequestLogMiddleware",
    "request_log",
    # HTTPS redirect
    "HttpsRedirectMiddleware",
    "https_redirect",
    # Body size limit
    "BodySizeLimitMiddleware",
    "body_size_limit",
    # Timeout
    "TimeoutMiddleware",
    "timeout",
    "__version__",
]
