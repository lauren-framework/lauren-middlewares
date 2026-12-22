# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

This will be the first release from this repository. The `lauren-middlewares` 0.1.0 on PyPI
was uploaded by an unrelated party and is different code. "Changed" and "Fixed" below compare
with the first commit of this repository.

### Added

- Ten middlewares, each as a factory and a default-configured class: `cors`, `rate_limit`,
  `gzip`, `security_headers`, `request_id`, `trusted_hosts`, `request_log`, `https_redirect`,
  `body_size_limit` and `timeout`.
- `RedisRateLimitStore`, which shares rate limits between workers (`redis` extra).
- `rate_limit(name=...)` separates limits in one store; `rate_limit(fail_open=True)` lets
  requests through when the store is down; `key` and `exempt` may be async.
- `client_ip_key`, the default rate-limit key, for use as a fallback in your own.
- `https_redirect(trusted_proxies=...)` and `LOOPBACK_PROXIES`.
- `json_emit`, which writes access-log records as JSON to a logger and level you choose.
- `InMemoryRateLimitStore(ttl_seconds=..., eviction_interval_seconds=..., max_entries=...)`.
- `MiddlewareOptionError`, raised for invalid options. It is both Lauren's
  `MiddlewareConfigError` and a `ValueError`.
- `cors(allow_methods="*")` works. A single string is accepted wherever a list of strings is.

### Changed

- Requires `lauren>=1.12.0`, the first release with `ProxyConfig` and `request.scheme`.
- `https_redirect` ignores `X-Forwarded-Proto` unless the sender is a trusted proxy, through
  Lauren's `ProxyConfig` or `trusted_proxies=`. **Behind a TLS-terminating proxy you must
  configure one of them**, or clients are redirected in a loop; a warning is logged. The last
  value of the header counts, not the first.
- `rate_limit` no longer reads `X-Forwarded-For`. Without a client address (Unix sockets),
  use `ProxyConfig(trusted=["unix"])`. IPv6 clients share a limit per /64 network.
- `request_log` writes JSON to the `lauren.access` logger at `INFO` instead of printing.
- `trusted_hosts(allowed_hosts=["*"])` and `TrustedHostsMiddleware` emit a `UserWarning`. A
  pattern with a scheme, port or path, which could never match, is an error.
- `trusted_hosts` checks the forwarded host when the proxy is trusted.
- `request_id` replaces an inbound ID that is longer than 200 characters or contains
  characters outside `A-Z a-z 0-9 . _ : ; , = + / @ ~ | -`.
- `gzip` makes a strong `ETag` weak and removes `Accept-Ranges` when it compresses, and leaves
  responses with `Cache-Control: no-transform` or a digest header alone.
- `security_headers` rejects values that cannot be sent when the application starts.

### Fixed

- `gzip` compressed for clients that refuse it (`gzip;q=0`), compressed `206` responses, and
  sent no `Vary` with the uncompressed copy. Large bodies no longer block the event loop.
- `cors` sent no `Vary: Origin` when the origin was missing or not allowed, so a cache could
  serve that copy to an allowed origin. Repeated `Vary` headers were reduced to the first.
- `https_redirect` and `trusted_hosts(www_redirect=True)` dropped the query string and the
  `root_path`, and did not encode the path.
- `timeout` answered `504` when the application raised its own `TimeoutError`, and lost
  context variables on Python 3.11.
- `rate_limit` rounded `Retry-After` down, so clients retried too early. An async `exempt`
  turned the limit off.
- `request_log` logged every exception as `500`, also those Lauren renders with another
  status, and logged nothing for cancelled requests.

### Security

- `cors(allow_origin_regex=..., allow_credentials=True)` allowed **every** origin with
  credentials, because `allow_origins` still defaulted to `*`. The pattern now decides alone.
- `body_size_limit` did not limit bodies without a `Content-Length`. The bytes are now counted
  as they are read. Malformed values such as `-1` are rejected.
- Clients could skip `https_redirect` and choose their `rate_limit` bucket with forwarding
  headers (see "Changed").
- `InMemoryRateLimitStore` grew by one entry per client forever. Its size is now bounded.

[Unreleased]: https://github.com/lauren-framework/lauren-middlewares/commits/main
