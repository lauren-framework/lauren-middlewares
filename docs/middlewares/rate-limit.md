# Rate limiting

Each client has a bucket of tokens. A request takes one, and the bucket refills at a constant
rate. When it is empty, the client gets a `429` with a `Retry-After` header.

```python
from lauren_middlewares import client_ip_key, rate_limit

rate_limit(per_minute=60)
```

`capacity` sets how many requests may come at once. This allows bursts of 50, and 10 requests per
second over time, for each signed-in user:

```python
rate_limit(
    per_second=10,
    capacity=50,
    key=lambda request: request.state.get("user_id") or client_ip_key(request),
    exempt=lambda request: request.path == "/health",
)
```

## Who is a client?

By default the client's address. An IPv6 client can use any address in its /64 network, so the
whole network shares one bucket.

Behind a reverse proxy, configure Lauren's
[`ProxyConfig`](../getting-started.md#behind-a-reverse-proxy). Otherwise everybody shares the
proxy's bucket. The middleware does not read `X-Forwarded-For` itself, because clients can write
anything into it. For the same reason, do not use a header as `key` unless you verified it.

## More than one worker

`InMemoryRateLimitStore`, the default, belongs to one process: with four workers, a client gets
four times the limit. `RedisRateLimitStore` shares the buckets. It needs the `redis` extra and
Redis 5 or later.

```python
from lauren_middlewares import RedisRateLimitStore

store = RedisRateLimitStore.from_url("redis://localhost:6379/0", socket_timeout=0.5)

rate_limit(per_minute=60, store=store, fail_open=True)
```

- Set a `socket_timeout`: every request waits for Redis.
- When Redis is down, requests fail with a `500`. With `fail_open=True` they go through
  without a limit, and a warning is logged.
- Call `await store.aclose()` when the application stops. To use your own client, pass it to
  `RedisRateLimitStore(client)`.
- Limits with a different rate or capacity never share a bucket. For two *equal* limits in one
  store, give each a `name`.

You can also write a store. Implement
[`RateLimitStore`](../reference.md#lauren_middlewares.RateLimitStore), whose one method must be
atomic.

## Memory

The in-memory store drops buckets that have been full and unused for an hour, and never holds
more than 100,000. Both numbers are options of `InMemoryRateLimitStore`.

All options: [`rate_limit`](../reference.md#lauren_middlewares.rate_limit).
