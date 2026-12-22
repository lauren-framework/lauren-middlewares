# Request ID

Gives every request an ID, so you can find everything that belongs to it in your logs.

```python
from lauren import Request, controller, get
from lauren_middlewares import request_id

request_id()


@controller("/whoami")
class WhoAmI:
    @get("/")
    async def whoami(self, request: Request) -> dict:
        return {"request_id": request.state.request_id}
```

The ID is also in the `X-Request-ID` response header. If the request already has that header, its
ID is kept, so one ID can follow a request through several services. An ID that is longer than 200
characters or has unusual characters, such as spaces or quotes, is replaced.

At the edge, where clients could send misleading IDs, always create a new one:

```python
request_id(trust_inbound=False)
```

All options: [`request_id`](../reference.md#lauren_middlewares.request_id).
