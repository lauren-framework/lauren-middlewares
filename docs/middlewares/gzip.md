# GZip

Compresses text, JSON, JavaScript, XML and SVG responses of 500 bytes or more, for clients that
accept it.

```python
from lauren_middlewares import gzip

gzip(minimum_size=1024, compresslevel=5)
```

## Good to know

- **Streams are not compressed**: `Response.stream`, server-sent events and `Response.file`. Let
  your proxy or CDN do that.
- **ETags become weak.** `If-None-Match` still works. `If-Match` needs a strong tag, so send
  `Cache-Control: no-transform` on resources where clients use it. Such responses are not
  compressed.
- **Secrets.** When a response contains both a secret and text an attacker chose, its compressed
  size can reveal the secret (the BREACH attack). Keep them apart, or send `no-transform`.

All options: [`gzip`](../reference.md#lauren_middlewares.gzip).
