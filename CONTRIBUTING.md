# Contributing

You need [uv](https://docs.astral.sh/uv/) and Git. uv installs Python.

```bash
git clone https://github.com/lauren-framework/lauren-middlewares
cd lauren-middlewares
git switch dev
uv sync --group dev
uv run prek install
```

## Make a change

1. Branch from `dev`.
2. Make the change, with a test that fails without it.
3. Run the tests that cover it, for example `uv run pytest tests/unit/test_gzip.py`.
4. Run `uv run nox` for the static gates.
5. Add an entry to `CHANGELOG.md` under `## [Unreleased]`.
6. Open a pull request against `dev`.

**Do not run the full test suite on your machine.** It runs in GitHub Actions for pull requests
and on `dev`, which must be green before it is merged into `main`.

[AGENTS.md](AGENTS.md) lists the invariants of the code.

## Sessions

`uv run nox` runs the default sessions, and `uv run nox -s <session>` a single one.

| Session | What it does | When |
|---|---|---|
| `lint` | Lint rules, formatting, `llms-full.txt` | default |
| `typecheck` | `ty` | default |
| `docs` | Runs the examples and builds the site | default |
| `build_check` | Builds the archives and checks their contents | default |
| `prek` | All commit hooks | default |
| `format` | Formats the code |  |
| `format_check` | Checks the formatting without writing |  |
| `llms_check` | Checks `llms-full.txt` against the code |  |
| `build` | Builds the archives |  |
| `docs_serve` | Serves the docs with live reload |  |
| `benchmark` | Measures the cost of each middleware |  |
| `clean` | Deletes build output and caches |  |
| `tests_unit` | The unit test files you name after `--` |  |
| `tests_integration` | The integration test files you name after `--` |  |
| `tests` | Full suite with the coverage floor | CI only |
| `tests_minimum` | Full suite on the oldest supported `lauren` | CI only |
| `coverage` | Full suite with an HTML report | CI only |

Branch coverage must be at least 95%. Do not lower it.

`uv.lock` is committed. After you change a dependency, run `uv lock` and commit both files.

## Release

Maintainers only. The version comes from the git tag.

1. On `dev`, rename `## [Unreleased]` in `CHANGELOG.md` to the version and date, and add an empty
   `## [Unreleased]` above it.
2. When the checks on `dev` are green, merge `dev` into `main`.
3. Tag the merge commit `vX.Y.Z` and push the tag. The `release` workflow repeats all checks,
   publishes to PyPI and creates the GitHub Release.

This needs a GitHub environment named `pypi`, and a trusted publisher on PyPI for this repository,
the workflow `release.yml` and that environment. PyPI only accepts it when the project controls the
name `lauren-middlewares`, which an unrelated party currently holds.
