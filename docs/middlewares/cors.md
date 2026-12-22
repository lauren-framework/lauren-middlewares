# CORS

Browsers block scripts on one origin from reading responses of another. `cors` lists the
origins that may.

```python
from lauren_middlewares import cors

cors(
    allow_origins=["https://app.example.com"],
    allow_credentials=True,  # cookies and Authorization
    allow_headers=["authorization", "content-type"],
    expose_headers=["x-request-id"],
)
```

For many subdomains, use a pattern. It must match the whole origin:

```python
cors(allow_origin_regex=r"https://[a-z0-9-]+\.example\.com")
```

`cors()` without options allows every origin, without credentials. Use it for public APIs only.

## Good to know

- `allow_credentials=True` with `allow_origins=["*"]` is an error: any website could then act as
  your user.
- `allow_headers=["*"]` does not cover `Authorization`. Browsers want that one by name.
- Preflight requests are answered with a `204` and never reach your handlers, so you do not need
  `@options` routes.
- CORS decides who may *read* a response. A simple cross-origin `POST` still runs, so it does not
  replace CSRF protection.
- Responses get `Vary: Origin` when they depend on the origin, so caches keep them apart.

All options: [`cors`](../reference.md#lauren_middlewares.cors).
