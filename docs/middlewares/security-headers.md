# Security headers

Sends headers that turn on browser protections.

```python
from lauren_middlewares import security_headers

security_headers()
```

| Option | Header | Default |
|---|---|---|
| `hsts` | `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` |
| `content_type_options` | `X-Content-Type-Options` | `nosniff` |
| `frame_options` | `X-Frame-Options` | `DENY` |
| `referrer_policy` | `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `permissions_policy` | `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| `coop` | `Cross-Origin-Opener-Policy` | `same-origin` |
| `corp` | `Cross-Origin-Resource-Policy` | `same-origin` |
| `csp` | `Content-Security-Policy` | not sent |

Pass a string to change a header and `None` to leave it out. `extra` adds others. There is no
default for `csp`, because a good policy depends on your pages:

```python
security_headers(
    csp="default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'",
    frame_options="SAMEORIGIN",
    corp="cross-origin",  # other sites may embed your images
    extra={"X-Robots-Tag": "noindex"},
)
```

A header your handler sets itself is kept.

!!! warning
    The default HSTS value makes browsers refuse plain HTTP for your domain **and all its
    subdomains** for a year. Start with something like `hsts="max-age=300"` until you know that
    every subdomain supports HTTPS.

All options: [`security_headers`](../reference.md#lauren_middlewares.security_headers).
