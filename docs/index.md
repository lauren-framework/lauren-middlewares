# lauren-middlewares

Middlewares for the [Lauren web framework](https://github.com/lauren-framework/lauren-framework).

| Middleware | What it does |
|---|---|
| [`cors`](middlewares/cors.md) | Lets browsers on other origins call your API |
| [`rate_limit`](middlewares/rate-limit.md) | Limits requests per client, in memory or in Redis |
| [`gzip`](middlewares/gzip.md) | Compresses responses |
| [`security_headers`](middlewares/security-headers.md) | Sends HSTS, `X-Frame-Options` and other browser protections |
| [`request_id`](middlewares/request-id.md) | Gives every request an ID |
| [`trusted_hosts`](middlewares/trusted-hosts.md) | Rejects requests for hosts that are not yours |
| [`request_log`](middlewares/request-log.md) | Writes an access log |
| [`https_redirect`](middlewares/https-redirect.md) | Redirects HTTP to HTTPS |
| [`body_size_limit`](middlewares/body-size-limit.md) | Rejects request bodies that are too large |
| [`timeout`](middlewares/timeout.md) | Stops requests that take too long |

Start with [Getting started](getting-started.md).
