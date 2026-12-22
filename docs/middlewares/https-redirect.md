# HTTPS redirect

Redirects `http://` requests to the same URL with `https://`.

```python
from lauren_middlewares import https_redirect

https_redirect(exempt_paths=["/health"])
```

The default status, 307, keeps the method and body. `permanent=True` sends a 301, which browsers
remember.

## Behind a proxy

When a proxy handles TLS, your application sees plain HTTP. The proxy reports the real scheme in
`X-Forwarded-Proto`, but clients can send that header too. So it only counts when it comes from a
proxy you named, and **without that, clients end up in a redirect loop**.

It is best to configure Lauren's
[`ProxyConfig`](../getting-started.md#behind-a-reverse-proxy), which fixes the scheme for the whole
application. If you cannot, name the proxies here:

```python
https_redirect(trusted_proxies=["10.0.0.0/8"])
```

Combine it with [`security_headers`](security-headers.md), which sends HSTS, so that browsers use
HTTPS from the start.

All options: [`https_redirect`](../reference.md#lauren_middlewares.https_redirect).
