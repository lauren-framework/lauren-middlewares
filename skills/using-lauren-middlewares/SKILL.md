---
name: using-lauren-middlewares
description: Adds CORS, rate limiting, compression, security headers, request IDs, trusted hosts, access logs, HTTPS redirects, body limits and timeouts to a Lauren application with lauren-middlewares. Use when asked to configure or debug any of these in a Lauren app, to put a Lauren app behind a reverse proxy, or to share rate limits between workers.
---

# Using lauren-middlewares

Install from the repository. **Never `pip install lauren-middlewares`**: an unrelated party holds
that name on PyPI.

```bash
pip install "lauren-middlewares @ git+https://github.com/lauren-framework/lauren-middlewares"
```

## Start from this

```python
from lauren import LaurenFactory, module
from lauren.urls import ProxyConfig
from lauren_middlewares import (
    body_size_limit,
    cors,
    gzip,
    https_redirect,
    rate_limit,
    request_id,
    request_log,
    security_headers,
    timeout,
    trusted_hosts,
)


@module()
class AppModule: ...


app = LaurenFactory.create(
    AppModule,
    global_middlewares=[
        request_id(),
        request_log(),
        security_headers(hsts="max-age=300"),
        trusted_hosts(allowed_hosts=["api.example.com"]),
        https_redirect(exempt_paths=["/health"]),
        cors(allow_origins=["https://app.example.com"], allow_credentials=True),
        rate_limit(per_minute=100),
        body_size_limit(max_bytes=1_000_000),
        gzip(),
        timeout(seconds=30),
    ],
    proxy=ProxyConfig(trusted=["10.0.0.0/8"]),
)
```

The first middleware is the outermost. Leave out what the application does not need.

## Check these

- **Is there a reverse proxy or load balancer?** Then `proxy=ProxyConfig(trusted=[...])` is
  required, with its real addresses. If there is none, remove it.
- **Is there more than one worker?** Then use
  `rate_limit(..., store=RedisRateLimitStore.from_url(url, socket_timeout=0.5))`.
- **Do health checks use an IP address as host?** Add it to `allowed_hosts`.
- **Does every subdomain support HTTPS?** Only then use the default `hsts`.
- **Are uploads larger than 1 MiB?** Raise Lauren's `max_body_size` as well as `max_bytes`.
- **Are there sync handlers?** `timeout` cannot interrupt them. Use `default_timeout=` of
  `LaurenFactory.create` (lauren 1.14+).

## When something is wrong

| Symptom | Cause |
|---|---|
| Endless redirects | TLS ends at a proxy that is not in `ProxyConfig(trusted=...)` |
| All clients get `429` together | The same |
| Four workers allow four times the limit | In-memory store |
| No access log | Logging is not configured to show `INFO` for `lauren.access` |
| The browser reports a CORS error for a `401` or `500` | A middleware outside `cors` answered or raised |
| `Authorization` is refused in a preflight | Name it in `allow_headers`; `*` does not cover it |
| `412` for `If-Match` | `gzip` made the `ETag` weak; send `Cache-Control: no-transform` |
| `UserWarning` about host validation | `trusted_hosts(allowed_hosts=["*"])` or `TrustedHostsMiddleware` |

`llms-full.txt` in this repository, also shipped in the package, lists every option.
