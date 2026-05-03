# Getting Started

## Installation

```bash
uv add lauren-middlewares
```

## Usage

All middleware is exposed as a **factory function** returning a configured middleware class. Pass the result to `global_middlewares` or `use_middlewares`:

```python
from lauren import LaurenFactory, module
from lauren_middlewares import cors, rate_limit, request_id, security_headers

@module(controllers=[...])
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

## Default-Configured Classes

Each middleware also ships a ready-to-use class with default config:

```python
from lauren_middlewares import (
    CorsMiddleware,        # allow_origins=["*"]
    RateLimitMiddleware,   # per_minute=60
    GZipMiddleware,        # minimum_size=500
    SecurityHeadersMiddleware,
    RequestIdMiddleware,
)
```

Use these when you want the defaults without any customization:

```python
app = LaurenFactory.create(
    AppModule,
    global_middlewares=[RequestIdMiddleware, SecurityHeadersMiddleware],
)
```
