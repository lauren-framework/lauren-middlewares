<p align="center">
  <img src="https://raw.githubusercontent.com/lauren-framework/lauren-assets/refs/heads/main/framework/lauren-logo-only.png" width="40%" alt="">
</p>
<div align="center">
  <h1><i>lauren-middlewares</i></h1>
</div>
<p align="center">
    <em>The middlewares a web service needs in production, for the <a href="https://github.com/lauren-framework/lauren-framework">Lauren</a> framework.</em>
</p>

---

**Documentation**: [docs/](https://github.com/lauren-framework/lauren-middlewares/tree/main/docs)

**Source Code**: <https://github.com/lauren-framework/lauren-middlewares>

---

> [!CAUTION]
> **🛑 This project has moved into [`lauren`](https://pypi.org/project/lauren/). Never install `lauren-middlewares` from PyPI.**
>
> The PyPI package named `lauren-middlewares` is not ours, and we believe it is an attempted supply-chain attack. If you
> installed it, uninstall it and rotate any secrets that environment could read.
>
> The code in this repository is built into `lauren` 1.15.0 and later: run `pip install "lauren>=1.15.0"`. Change `from lauren_middlewares import ...` to `from lauren.middlewares import ...`. `RedisRateLimitStore` is imported from there too.
> See the [guide](https://github.com/lauren-framework/lauren-framework/blob/main/docs/guides/middlewares.md). This
> repository is archived and gets no more updates.

## For AI Agents & Coding Assistants

| File | What it is |
|---|---|
| [`llms.txt`](https://github.com/lauren-framework/lauren-middlewares/blob/main/llms.txt) | Short overview |
| [`llms-full.txt`](https://github.com/lauren-framework/lauren-middlewares/blob/main/llms-full.txt) | Every public name with its signature |
| [`AGENTS.md`](https://github.com/lauren-framework/lauren-middlewares/blob/main/AGENTS.md) | Rules for changing this repository |
| [`CLAUDE.md`](https://github.com/lauren-framework/lauren-middlewares/blob/main/CLAUDE.md) | Points Claude Code to `AGENTS.md` |
| [`skills/`](https://github.com/lauren-framework/lauren-middlewares/tree/main/skills) | A skill for using the package in an application |

## Features

| Factory | What it does |
|---|---|
| `cors` | Allows origins by name or pattern, with or without credentials |
| `rate_limit` | Token bucket per client or your own key, in memory or shared in Redis |
| `gzip` | Compresses responses; leaves streams, ranges and encoded bodies alone |
| `security_headers` | HSTS, `X-Frame-Options`, `Referrer-Policy` and more; your own CSP |
| `request_id` | Creates or passes on `X-Request-ID` |
| `trusted_hosts` | Rejects requests for hosts that are not yours |
| `request_log` | One JSON line per request |
| `https_redirect` | HTTP to HTTPS, also behind a proxy you trust |
| `body_size_limit` | `413` for large bodies, also chunked ones |
| `timeout` | Cancels slow requests with a `504` |

- **Safe defaults.** Headers that a client can forge, such as `X-Forwarded-For`, only count when
  they come from a proxy you named. Dangerous combinations are errors when the application starts.
- **Small.** The only dependency is `lauren`. Redis is optional.
- **Typed.** The package ships its type information.

## Requirements

Python 3.11 to 3.14 and `lauren` 1.12 or later.

## Installation

```bash
pip install "lauren-middlewares @ git+https://github.com/lauren-framework/lauren-middlewares"

# with the Redis store for rate limits
pip install "lauren-middlewares[redis] @ git+https://github.com/lauren-framework/lauren-middlewares"
```

With uv:

```bash
uv add git+https://github.com/lauren-framework/lauren-middlewares
```

## Quick start

Save this as `main.py`:

```python
from lauren import LaurenFactory, controller, get, module
from lauren_middlewares import (
    body_size_limit,
    cors,
    gzip,
    rate_limit,
    request_id,
    request_log,
    security_headers,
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
    # The first one is the outermost: it sees the request first and the response last.
    global_middlewares=[
        request_id(),
        request_log(),
        security_headers(),
        cors(allow_origins=["https://app.example.com"]),
        rate_limit(per_minute=60),
        body_size_limit(max_bytes=1_000_000),
        gzip(),
        timeout(seconds=30),
    ],
)
```

Run it with any ASGI server:

```bash
uvicorn main:app
curl -i http://127.0.0.1:8000/api/status
```

The response has an `x-request-id`, security headers and `x-ratelimit-*` headers.

To limit one controller or route, use `@use_middlewares`:

```python
from lauren import use_middlewares


@use_middlewares(rate_limit(per_second=2, capacity=10))
@controller("/reports")
class ReportsController:
    @get("/")
    async def report(self) -> dict:
        return {"rows": []}
```

## Behind a reverse proxy

Tell Lauren which proxies to trust. Without this, all clients share one rate limit and
`https_redirect` causes a redirect loop.

```python
from lauren.urls import ProxyConfig
from lauren_middlewares import https_redirect

app = LaurenFactory.create(
    AppModule,
    global_middlewares=[https_redirect(), rate_limit(per_minute=60)],
    proxy=ProxyConfig(trusted=["10.0.0.0/8"]),
)
```

## More than one worker

The default rate-limit store belongs to one process. Share the limits through Redis:

```python
from lauren_middlewares import RedisRateLimitStore

store = RedisRateLimitStore.from_url("redis://localhost:6379/0", socket_timeout=0.5)
rate_limit(per_minute=60, store=store)
```

## Contributing

See [CONTRIBUTING.md](https://github.com/lauren-framework/lauren-middlewares/blob/main/CONTRIBUTING.md).
Run the tests for what you change, and `uv run nox` for the static checks. The full test suite runs
only in GitHub Actions. Report vulnerabilities as described in
[SECURITY.md](https://github.com/lauren-framework/lauren-middlewares/blob/main/SECURITY.md).

## License

[MIT](https://github.com/lauren-framework/lauren-middlewares/blob/main/LICENSE)
