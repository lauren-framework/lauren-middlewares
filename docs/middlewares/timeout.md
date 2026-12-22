# Timeout

Answers `504` when a request takes too long.

```python
from lauren_middlewares import timeout

timeout(seconds=10)
```

Your handler is cancelled at the `await` where it is waiting. Release resources in `finally`, and
protect work that must not stop halfway. `request.shield()` needs `lauren` 1.14 or later:

```python
from lauren import Request, controller, post


@controller("/orders")
class OrdersController:
    @post("/")
    async def create(self, request: Request) -> dict:
        async with request.shield():
            ...  # charge the card and store the order
        return {"ok": True}
```

## Good to know

- **Sync handlers are not interrupted.** A `def` handler runs in a thread, and the `504` is sent
  only when that thread is done. For those, use Lauren's own `@get(..., timeout=10)` or
  `LaurenFactory.create(default_timeout=10)`, available from `lauren` 1.14.
- Sending a stream is not limited, only the time until it starts.

All options: [`timeout`](../reference.md#lauren_middlewares.timeout).
