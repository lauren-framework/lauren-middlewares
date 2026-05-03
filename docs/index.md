# Lauren Middlewares

Batteries-included middlewares for the [Lauren web framework](https://github.com/your-org/lauren) — CORS, rate limiting, GZip, security headers, request IDs, and more.

## Features

- **CORS** — W3C-compliant with wildcard, regex, and per-credential origin support
- **Rate Limiting** — token-bucket with pluggable `RateLimitStore` (in-memory or Redis)
- **GZip** — response compression with configurable minimum size
- **Security Headers** — HSTS, CSP, X-Frame-Options, Referrer-Policy and more
- **Request ID** — inbound propagation or fresh UUIDv4, stored on `request.state`
- **Trusted Hosts** — host header validation
- **Request Log** — per-request structured log lines
- **HTTPS Redirect** — permanent HTTP → HTTPS redirect
- **Body Size Limit** — 413 response for oversized request bodies
- **Timeout** — per-request deadline with 504 on expiry

## Quick Start

```python
from lauren import LaurenFactory, module
from lauren_middlewares import (
    cors, rate_limit, gzip, security_headers, request_id,
)

@module(controllers=[...], providers=[...])
class AppModule:
    pass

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
```

## Installation

```bash
uv add lauren-middlewares
```
