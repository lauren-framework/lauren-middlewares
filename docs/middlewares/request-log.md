# Request log

Writes one line of JSON per request to the `lauren.access` logger.

```python
import logging

from lauren_middlewares import json_emit, request_log

logging.basicConfig(level=logging.INFO, format="%(message)s")

request_log()
```

```json
{"method": "GET", "path": "/users/7", "status": 200, "duration_ms": 3.1, "client": "203.0.113.7", "request_id": "5f0c...", "route": "/users/{id}"}
```

Python hides `INFO` messages until you configure logging, as `basicConfig` does here. To silence
the access log, raise the level of the `lauren.access` logger.

Add your own fields, or send the records somewhere else:

```python
records = []

request_log(
    emit=records.append,  # any function that takes a dict
    extra_extractor=lambda request, response, seconds: {
        "tenant": request.headers.get("x-tenant"),
    },
)

request_log(emit=json_emit(logger_name="myapp.access", level=logging.DEBUG))
```

## Good to know

- The query string is not logged, because it can contain secrets.
- For a streamed response, `duration_ms` is the time until the first byte.
- A request that ends with an exception has `"error": true`, and a cancelled one has the status
  `499` and `"cancelled": true`. `extra_extractor` then gets `None` as the response.
- `emit` runs on the event loop. If it could be slow, use a
  [`QueueHandler`](https://docs.python.org/3/library/logging.handlers.html#queuehandler).

All options: [`request_log`](../reference.md#lauren_middlewares.request_log).
