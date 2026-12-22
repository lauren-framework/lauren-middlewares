# AGENTS.md

Rules for changing this repository. `CLAUDE.md` points here.

## Never run the full test suite locally

**Not `nox -s tests`, `nox -s tests_minimum` or `nox -s coverage`; not bare `pytest`,
`pytest tests`, or the whole suite in pieces.** Run only the tests that cover your change:

```bash
uv sync --group dev
uv run pytest tests/unit/test_cors.py tests/integration/test_cors_integration.py
uv run nox                      # static gates: lint, typecheck, docs, build_check, prek
```

The full suite runs in GitHub Actions on `dev`:

1. Open the pull request against `dev`.
2. After the merge, `dev` runs the full suite: Python 3.11 to 3.14, a real Redis, and the oldest
   supported `lauren`.
3. When it is green, `dev` is merged into `main`, and the release is tagged there.

To test another Python or `lauren` version, let CI do it.

## Never install `lauren-middlewares` from PyPI

An unrelated party holds that name. The code there is not ours. Do not add it to an environment,
a lockfile or an example. Docs show the installation from this repository.

## Where things are

| Path | Contents |
|---|---|
| `src/lauren_middlewares/<name>.py` | One middleware: its factory and default class |
| `src/lauren_middlewares/_support.py` | Error envelope, `Vary` merging, host parsing, option helpers |
| `src/lauren_middlewares/ext/` | Integrations with optional packages |
| `tests/unit/` | Calls `dispatch` directly, with `build_request` from `tests/conftest.py` |
| `tests/integration/` | A real application with Lauren's `TestClient` |
| `tests/docs/` | Runs every python block in the README, docs and skill |
| `docs/reference.md` | Generated from the docstrings |

## Invariants

- A middleware is a factory that returns a class decorated with `@middleware()`. There is no
  module or `for_root()`: middlewares are passed to `global_middlewares=` or `@use_middlewares`.
- Options are keyword-only and checked in the factory, with `MiddlewareOptionError`. Nothing is
  left to fail on a request.
- Never read `X-Forwarded-*` or `Forwarded` to make a decision. Use `request.client`,
  `request.scheme` and `request.host`, which Lauren resolves from trusted proxies.
  `https_redirect(trusted_proxies=...)` is the one exception.
- Return a response instead of raising. An exception from a middleware skips the outer ones, so
  its response has no CORS or security headers.
- Add to `Vary` with `with_vary`, never by setting the header.
- Do not buffer streams. Do not block the event loop.
- State that grows with traffic has a bound.
- `body_size_limit` wraps `request._receive`, the only private Lauren attribute in use, because
  there is no public hook. `tests/integration/test_body_size_limit_integration.py` guards it.
- `lauren` is the only required dependency.

## Definition of done

- A fix has a test that fails without it.
- The tests for the change and `uv run nox` pass.
- A new public name is in `__all__`, `llms-full.txt` and `docs/reference.md`.
- `llms.txt` and `llms-full.txt` are copied to `src/lauren_middlewares/` (`nox -s llms_check`).
- `CHANGELOG.md` has an entry under `## [Unreleased]`.
