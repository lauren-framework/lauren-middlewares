# Body size limit

Answers `413` when a request body is too large.

```python
from lauren_middlewares import body_size_limit

body_size_limit(max_bytes=5_000_000)
```

A `Content-Length` above the limit is rejected at once. Otherwise the bytes are counted while your
handler reads them, so chunked uploads are limited too, and streaming handlers keep streaming.

## Good to know

- Lauren has its own limit, `max_body_size`, which is 1 MiB by default. The smaller of the two
  wins, so raise that one too if you allow larger bodies.
- `POST`, `PUT` and `PATCH` are checked. Change that with `methods_with_body`.
- A handler that reads a stream has already seen the first bytes when the limit is reached. Do not
  keep a partial result.

All options: [`body_size_limit`](../reference.md#lauren_middlewares.body_size_limit).
