# CORS

Cross-Origin Resource Sharing middleware implementing the W3C CORS specification.

## Factory

```python
from lauren_middlewares import cors

use_middlewares(cors(
    allow_origins=["https://example.com"],
    allow_credentials=True,
    allow_headers=["authorization", "content-type"],
    expose_headers=["x-request-id"],
    max_age=3600,
))
```

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `allow_origins` | `Iterable[str]` | `["*"]` | Allowed origins. Use `"*"` for wildcard. |
| `allow_origin_regex` | `str \| None` | `None` | Regex pattern alternative to `allow_origins`. |
| `allow_methods` | `Iterable[str]` | all standard | Allowed HTTP methods. |
| `allow_headers` | `Iterable[str]` | `["*"]` | Allowed request headers. |
| `allow_credentials` | `bool` | `False` | Allow cookies/auth headers. Incompatible with `allow_origins=["*"]`. |
| `expose_headers` | `Iterable[str]` | `()` | Headers exposed to the browser. |
| `max_age` | `int` | `600` | Preflight cache duration in seconds. |

## Default Class

```python
from lauren_middlewares import CorsMiddleware  # allow_origins=["*"]
```
