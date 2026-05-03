# Changelog

All notable changes to **lauren-middlewares** are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

## [0.1.0] — 2026-01-15

### Added
- `cors()` — W3C CORS with wildcard, regex-based, and per-credential origin control.
- `rate_limit()` — token-bucket rate limiting with pluggable `RateLimitStore` protocol.
- `gzip()` — response compression with configurable minimum size and level.
- `security_headers()` — opinionated security header set (HSTS, CSP, X-Frame-Options, etc.).
- `request_id()` — inbound ID propagation / fresh UUIDv4 generation.
- `trusted_hosts()` — host header validation against an allowlist.
- `request_log()` — per-request structured log line middleware.
- `https_redirect()` — HTTP → HTTPS permanent redirect.
- `body_size_limit()` — 413 response for oversized request bodies.
- `timeout()` — per-request timeout with 504 response on expiry.
- `InMemoryRateLimitStore` — process-local rate-limit store.
- Ready-to-use default classes: `CorsMiddleware`, `RateLimitMiddleware`, `GZipMiddleware`, etc.
- `noxfile.py` — automated sessions for lint, tests, typecheck, benchmark, build, release, docs.
- `CHANGELOG.md`, `LICENSE`, `mkdocs.yml`, GitHub Actions CI/CD workflows.

[Unreleased]: https://github.com/your-org/lauren-middlewares/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/your-org/lauren-middlewares/releases/tag/v0.1.0
