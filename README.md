<p align="center">
    <em>lauren-middlewares: batteries-included ASGI middlewares for the <a href="https://lauren.dev">lauren</a> web framework.</em>
</p>
<p align="center">
<a href="https://github.com/lauren-framework/lauren-middlewares/actions/workflows/ci.yml">
    <img src="https://github.com/lauren-framework/lauren-middlewares/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI">
</a>
<a href="https://pypi.org/project/lauren-middlewares">
    <img src="https://img.shields.io/pypi/v/lauren-middlewares?color=%2334D058&label=pypi%20package" alt="Package version">
</a>
<a href="https://pypi.org/project/lauren-middlewares">
    <img src="https://img.shields.io/pypi/pyversions/lauren-middlewares.svg?color=%2334D058" alt="Supported Python versions">
</a>
<a href="https://github.com/lauren-framework/lauren-middlewares/blob/main/LICENSE">
    <img src="https://img.shields.io/github/license/lauren-framework/lauren-middlewares.svg?color=%2334D058" alt="License">
</a>
<a href="https://github.com/astral-sh/ruff">
    <img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff">
</a>
</p>

---

**Documentation**: <a href="https://lauren.dev" target="_blank">https://lauren.dev</a>

**Source Code**: <a href="https://github.com/lauren-framework/lauren-middlewares" target="_blank">https://github.com/lauren-framework/lauren-middlewares</a>

---

lauren-middlewares is a focused collection of the cross-cutting middlewares every
production ASGI service eventually needs — wired up in the idiomatic lauren
metadata-first style. Each middleware exposes a configuration **factory function**
(lowercase) and a default-configured **class** (CamelCase). Pass either to
`use_middlewares(...)` or `LaurenFactory.create(global_middlewares=[...])`.

The key features are:

* **CORS**: W3C-compliant with origin allow-lists, regex patterns, credential support,
  and `expose-headers`.
* **Rate limiting**: token-bucket per IP or custom key; pluggable Redis backend; `429 +
  Retry-After`.
* **GZip compression**: compress text/JSON above a configurable threshold; `Vary:
  Accept-Encoding` aware.
* **Security headers**: OWASP defaults — HSTS, X-Content-Type-Options, X-Frame-Options,
  Referrer-Policy, Permissions-Policy, COOP/CORP; optional CSP.
* **Request IDs**: generate or propagate `X-Request-ID`; expose via
  `request.state.request_id`.
* **Trusted hosts**: allow-list `Host` header values with subdomain wildcards and
  optional `www.` redirect.
* **Request logging**: structured access log with method, path, status, and duration.
* **HTTPS redirect**: redirect HTTP → HTTPS; honours `X-Forwarded-Proto`.
* **Body size limit**: reject `Content-Length` > N bytes with `413` before reading the
  body.
* **Timeout**: wrap the downstream chain in `asyncio.wait_for`; `504` on expiry.

## Requirements

Python **3.11**, **3.12**, and **3.13** are supported. Requires
[lauren](https://pypi.org/project/lauren) ≥ 1.0.0.

## Installation

```console
$ pip install lauren-middlewares
```

## Example

### Create it

```python
from lauren import LaurenFactory, controller, get, module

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


@controller("/api")
class ApiController:
    @get("/status")
    async def status(self) -> dict:
        return {"status": "ok"}


@module(controllers=[ApiController])
class AppModule:
    pass


app = LaurenFactory.create(
    AppModule,
    global_middlewares=[
        request_id(),
        security_headers(),
        cors(allow_origins=["https://app.example.com"]),
        request_log(),
        rate_limit(per_minute=60),
        gzip(minimum_size=1024),
        body_size_limit(max_bytes=10 * 1024 * 1024),
        timeout(seconds=30),
    ],
    docs_url="/docs",
)
```

### Run it

```console
$ uvicorn main:app --reload

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     [lauren] startup complete: 1 module, 1 controller, 1 route
```

### Check it

Every response carries the security headers:

```
X-Request-ID: 7f3a1c2b-...
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Strict-Transport-Security: max-age=31536000; includeSubDomains
Referrer-Policy: strict-origin-when-cross-origin
```

Rate-limited requests receive:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 14
```

### Per-route attachment

Use `@use_middlewares(...)` to restrict a middleware to a single controller or route:

```python
from lauren import controller, get, use_middlewares
from lauren_middlewares import rate_limit


@use_middlewares(rate_limit(per_second=2, capacity=10))
@controller("/expensive")
class ExpensiveController:
    @get("/")
    async def slow(self) -> dict:
        return {"result": "computed"}
```

## The full lineup

| Middleware | Factory | Purpose |
|---|---|---|
| **CORS** | `cors(...)` | W3C CORS with origin allow-lists, regex, credentials, expose-headers |
| **Rate Limit** | `rate_limit(...)` | Token-bucket per IP/key; pluggable Redis backend; `429 + Retry-After` |
| **GZip** | `gzip(...)` | Compress text/JSON above a threshold; `Vary: Accept-Encoding` aware |
| **Security Headers** | `security_headers(...)` | OWASP defaults: HSTS, XCTO, XFO, Referrer-Policy, Permissions-Policy, COOP/CORP, optional CSP |
| **Request ID** | `request_id(...)` | Generate or propagate `X-Request-ID`; expose via `request.state.request_id` |
| **Trusted Hosts** | `trusted_hosts(...)` | Allow-list `Host` header values; subdomain wildcards; optional `www.` redirect |
| **Request Log** | `request_log(...)` | Structured access log with method/path/status/duration |
| **HTTPS Redirect** | `https_redirect(...)` | Redirect HTTP → HTTPS; honours `X-Forwarded-Proto`; configurable status |
| **Body Size Limit** | `body_size_limit(...)` | Reject `Content-Length` > N bytes with `413` before reading body |
| **Timeout** | `timeout(...)` | Wrap downstream chain in `asyncio.wait_for`; `504` on expiry |

## Examples

### CORS — authenticated cross-origin

```python
cors(
    allow_origins=["https://app.example.com"],
    allow_credentials=True,
    allow_headers=["authorization", "content-type"],
    expose_headers=["x-request-id"],
)
```

### Rate limiting — per authenticated user

```python
rate_limit(
    per_second=10,
    capacity=50,                                       # burst
    key=lambda req: req.state.get("user_id") or "anon",
    exempt=lambda req: req.path.startswith("/health"),
)
```

### Pluggable Redis-backed rate-limit store

```python
from lauren_middlewares import RateLimitStore


class RedisRateLimitStore(RateLimitStore):
    async def consume(self, key, capacity, refill_per_second):
        # ... atomic Redis Lua / SET-NX dance ...
        ...


rate_limit(per_minute=60, store=RedisRateLimitStore(...))
```

### Security headers — strict CSP for a SPA

```python
security_headers(
    csp="default-src 'self'; script-src 'self'; object-src 'none'; "
        "frame-ancestors 'none'; base-uri 'self'",
)
```

### Request log with custom fields

```python
request_log(
    extra_extractor=lambda req, resp, dur: {
        "tenant": req.headers.get("x-tenant"),
        "user_id": req.state.get("user_id"),
    },
)
```

## Ordering matters

Middlewares are registered as a list; the **first entry wraps everything beneath it**.
Recommended production order:

```python
global_middlewares=[
    request_id(),          # 1. Stamp ID first so everything downstream sees it.
    security_headers(),    # 2. Decorate every response, including errors.
    cors(...),             # 3. Decorate / short-circuit preflights.
    request_log(...),      # 4. See the final status / duration.
    https_redirect(...),   # 5. Reject http:// before doing any work.
    trusted_hosts(...),    # 6. Reject bad Host headers fast.
    rate_limit(...),       # 7. Throttle before any handler runs.
    body_size_limit(...),  # 8. Reject oversize POSTs early.
    gzip(...),             # 9. Compress the response on the way out.
    timeout(...),          # 10. Bound handler execution.
]
```

If a middleware short-circuits (CORS preflight, rate-limit `429`, body-size `413`,
trusted-hosts `400`), middlewares **outside** it still see and decorate the response —
which is exactly what you want for request IDs and security headers.

## CORS and OPTIONS preflight

Global middlewares run **before** routing, so the `cors()` middleware intercepts every
`OPTIONS` request and returns a `204` directly — no explicit `@options(...)` handler is
needed on your controllers:

```python
from lauren import controller, post


@controller("/api")
class ApiController:
    @post("/echo")
    async def echo(self) -> dict: ...
    # No @options handler required — cors() catches the preflight first.
```

## Development

```console
$ uv tool install prek      # one-time
$ prek install              # wires up the git hook
$ nox                       # lint + tests (153 passing) + typecheck
```

## License

This project is licensed under the terms of the [MIT license](LICENSE).
