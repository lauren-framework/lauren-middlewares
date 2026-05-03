# API Reference

## CORS

```python
from lauren_middlewares import cors, CorsMiddleware

cors(
    allow_origins=["*"],
    allow_origin_regex=None,
    allow_methods=("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"),
    allow_headers=["*"],
    allow_credentials=False,
    expose_headers=(),
    max_age=600,
) -> type
```

## Rate Limiting

```python
from lauren_middlewares import rate_limit, RateLimitMiddleware, RateLimitStore, InMemoryRateLimitStore

rate_limit(
    per_second=None,
    per_minute=None,
    per_hour=None,
    capacity=None,
    key=lambda req: req.client.host,
    store=None,       # default: InMemoryRateLimitStore
    exempt=None,
) -> type
```

## GZip

```python
from lauren_middlewares import gzip, GZipMiddleware

gzip(minimum_size=500, compresslevel=9) -> type
```

## Security Headers

```python
from lauren_middlewares import security_headers, SecurityHeadersMiddleware

security_headers(
    hsts=True,
    hsts_max_age=31536000,
    hsts_include_subdomains=True,
    hsts_preload=False,
    content_type_nosniff=True,
    x_frame_options="DENY",
    referrer_policy="strict-origin-when-cross-origin",
    permissions_policy=None,
    csp=None,
) -> type
```

## Request ID

```python
from lauren_middlewares import request_id, RequestIdMiddleware

request_id(
    header_name="x-request-id",
    state_attr="request_id",
    generator=uuid.uuid4().hex,
    trust_inbound=True,
) -> type
```

## Trusted Hosts

```python
from lauren_middlewares import trusted_hosts, TrustedHostsMiddleware

trusted_hosts(allowed_hosts=["*"], www_redirect=True) -> type
```

## Request Log

```python
from lauren_middlewares import request_log, RequestLogMiddleware

request_log(logger=None, level="INFO") -> type
```

## HTTPS Redirect

```python
from lauren_middlewares import https_redirect, HttpsRedirectMiddleware

https_redirect() -> type
```

## Body Size Limit

```python
from lauren_middlewares import body_size_limit, BodySizeLimitMiddleware

body_size_limit(max_bytes=10 * 1024 * 1024) -> type  # default: 10 MB
```

## Timeout

```python
from lauren_middlewares import timeout, TimeoutMiddleware

timeout(seconds=30.0) -> type
```
