# Getting started

## Install

!!! warning "Do not install from PyPI"
    The name `lauren-middlewares` on PyPI is currently held by an unrelated party. The code
    there is not this project. Install from the repository:

```bash
pip install "lauren-middlewares @ git+https://github.com/lauren-framework/lauren-middlewares"

# with the Redis store for rate limits
pip install "lauren-middlewares[redis] @ git+https://github.com/lauren-framework/lauren-middlewares"
```

You need Python 3.11 or later and `lauren` 1.12 or later.

## Add middlewares

A lowercase name such as `cors` is a factory: call it with your options, and pass the class it
returns to Lauren.

```python
from lauren import LaurenFactory, controller, get, module
from lauren_middlewares import cors, rate_limit, request_id, security_headers


@controller("/status")
class StatusController:
    @get("/")
    async def status(self) -> dict:
        return {"status": "ok"}


@module(controllers=[StatusController])
class AppModule:
    pass


app = LaurenFactory.create(
    AppModule,
    global_middlewares=[
        request_id(),
        security_headers(),
        cors(allow_origins=["https://app.example.com"], allow_credentials=True),
        rate_limit(per_minute=100),
    ],
)
```

Global middlewares see every HTTP request, also those without a matching route. For one
controller or route, use `@use_middlewares`:

```python
from lauren import use_middlewares


@use_middlewares(rate_limit(per_second=2, capacity=10))
@controller("/reports")
class ReportsController:
    @get("/")
    async def report(self) -> dict:
        return {"rows": []}
```

Each middleware also has a class with the default options, such as `RequestIdMiddleware`.

## Choose the order

The first middleware in the list is the outermost: it sees the request first and the response
last. This order works for most applications:

```python
from lauren_middlewares import (
    body_size_limit,
    gzip,
    https_redirect,
    request_log,
    timeout,
    trusted_hosts,
)

global_middlewares = [
    request_id(),  # first, so everything after it can use the ID
    request_log(),  # sees the final status and duration, also of rejected requests
    security_headers(),  # on every response, also on errors
    trusted_hosts(allowed_hosts=["api.example.com"]),
    https_redirect(),
    cors(allow_origins=["https://app.example.com"]),  # outside rate_limit: browsers can read a 429
    rate_limit(per_minute=100),
    body_size_limit(max_bytes=1_000_000),
    gzip(),
    timeout(seconds=30),
]
```

When a middleware answers itself, for example with a `429`, those inside it do not run, and
those outside it still see the response.

## Behind a reverse proxy

Behind a proxy or load balancer, every request comes from the proxy's address over plain HTTP.
Tell Lauren which proxies to trust. It then works out the real client address, scheme and host,
and these middlewares use them:

```python
from lauren.urls import ProxyConfig

app = LaurenFactory.create(
    AppModule,
    global_middlewares=global_middlewares,
    proxy=ProxyConfig(trusted=["10.0.0.0/8"]),
)
```

Without it, all clients share one rate limit and `https_redirect` causes a redirect loop.

## Limits of a middleware

- Lauren runs middlewares for HTTP requests only, not for WebSocket connections.
- An exception that leaves a middleware is turned into a response outside all of them. That
  response has no CORS or security headers. Exceptions from handlers are not affected.
