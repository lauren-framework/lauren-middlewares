# Trusted hosts

Answers `400` when the `Host` header names a host that is not yours. Otherwise an attacker can put
their own host into links your application builds, such as password resets, or into your cache.

```python
from lauren_middlewares import trusted_hosts

trusted_hosts(allowed_hosts=["example.com", "*.example.com"])
```

- `"*.example.com"` matches every subdomain, but not `example.com` itself.
- Write hosts without a port. Any port is accepted.
- `www_redirect=True` redirects `www.example.com` to `example.com`.
- With Lauren's [`ProxyConfig`](../getting-started.md#behind-a-reverse-proxy), the host your proxy
  forwards is checked.
- Health checks often use an IP address as host. Add it to the list if they get a `400`.
- WebSocket connections are not checked.

!!! warning "The default class provides no protection"
    `TrustedHostsMiddleware` cannot know your hosts. It is configured with `["*"]`, accepts all of
    them, and emits a warning. Use `trusted_hosts(allowed_hosts=[...])`.

All options: [`trusted_hosts`](../reference.md#lauren_middlewares.trusted_hosts).
