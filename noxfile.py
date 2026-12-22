"""Nox sessions: the only place where the command line of a check is written down.

Hooks and workflows call these sessions. Each one installs the committed ``uv.lock``
unchanged.

The full test suite runs in GitHub Actions, never on a developer machine. ``tests``,
``tests_minimum`` and ``coverage`` exist for CI and are not in the default gate. Locally,
run the test files that cover your change: ``uv run pytest tests/unit/test_cors.py``.
"""

from __future__ import annotations

import pathlib
import shutil
import tomllib

import nox

PRIMARY_PYTHON = "3.12"
# Keep in step with `requires-python` in pyproject.toml and the matrix in tests.yml.
SUPPORTED_PYTHONS = ["3.11", "3.12", "3.13", "3.14"]

nox.options.default_venv_backend = "uv"
nox.options.reuse_venv = "yes"
nox.options.sessions = ["lint", "typecheck", "docs", "build_check", "prek"]

COVERAGE_ARGS = [
    "--cov=lauren_middlewares",
    "--cov-branch",
    # Also in [tool.coverage.report], so that `coverage report` enforces the same floor.
    "--cov-fail-under=95",
    "--cov-report=term-missing:skip-covered",
    "--cov-report=xml",
]


def _sync(session: nox.Session) -> None:
    session.run_install("uv", "sync", "--frozen", "--group", "dev", external=True)


def _build(session: nox.Session) -> None:
    shutil.rmtree("dist", ignore_errors=True)
    session.run("uv", "build", external=True)


@nox.session(python=PRIMARY_PYTHON)
def lint(session: nox.Session) -> None:
    """Check lint rules, formatting and that llms-full.txt matches the public API."""
    _sync(session)
    session.run("ruff", "check", *session.posargs)
    session.run("ruff", "format", "--check")
    session.run("python", "scripts/check_llms_full.py")


@nox.session(python=PRIMARY_PYTHON)
def format(session: nox.Session) -> None:
    """Format the code and apply safe lint fixes."""
    _sync(session)
    session.run("ruff", "check", "--fix")
    session.run("ruff", "format", *session.posargs)


@nox.session(python=PRIMARY_PYTHON)
def format_check(session: nox.Session) -> None:
    """Fail, without writing, when a file is not formatted."""
    _sync(session)
    session.run("ruff", "format", "--check", *session.posargs)


@nox.session(python=PRIMARY_PYTHON)
def typecheck(session: nox.Session) -> None:
    """Type-check the package, the scripts and the tests."""
    _sync(session)
    session.run("ty", "check", *session.posargs)


@nox.session(python=SUPPORTED_PYTHONS)
def tests(session: nox.Session) -> None:
    """CI only: the full suite with the coverage floor, on every supported Python."""
    _sync(session)
    session.run("pytest", *COVERAGE_ARGS, *session.posargs)


@nox.session(python="3.11")
def tests_minimum(session: nox.Session) -> None:
    """CI only: the full suite against the oldest lauren that pyproject.toml allows."""
    _sync(session)
    project = tomllib.loads(pathlib.Path("pyproject.toml").read_text(encoding="utf-8"))
    (floor,) = (
        requirement.removeprefix("lauren>=")
        for requirement in project["project"]["dependencies"]
        if requirement.startswith("lauren>=")
    )
    session.run_install("uv", "pip", "install", f"lauren=={floor}", external=True)
    session.run("pytest", *session.posargs)


@nox.session(python=SUPPORTED_PYTHONS)
def tests_unit(session: nox.Session) -> None:
    """Unit tests only. Pass the files that cover your change after ``--``."""
    _sync(session)
    session.run("pytest", *(session.posargs or ["tests/unit"]))


@nox.session(python=SUPPORTED_PYTHONS)
def tests_integration(session: nox.Session) -> None:
    """Integration tests only. Pass the files that cover your change after ``--``."""
    _sync(session)
    session.run("pytest", *(session.posargs or ["tests/integration"]))


@nox.session(python=PRIMARY_PYTHON)
def coverage(session: nox.Session) -> None:
    """CI only: the full suite with an additional HTML coverage report."""
    _sync(session)
    session.run("pytest", *COVERAGE_ARGS, "--cov-report=html", *session.posargs)


@nox.session(python=PRIMARY_PYTHON)
def benchmark(session: nox.Session) -> None:
    """Measure the time each middleware adds to a request."""
    _sync(session)
    session.run(
        "pytest", "tests/benchmarks", "-m", "benchmark", "--benchmark-sort=mean", *session.posargs
    )


@nox.session(python=PRIMARY_PYTHON)
def docs(session: nox.Session) -> None:
    """Run every example in the docs, then build the site with warnings as errors."""
    _sync(session)
    session.run("pytest", "tests/docs")
    session.run("mkdocs", "build", "--strict", *session.posargs)


@nox.session(python=PRIMARY_PYTHON)
def docs_serve(session: nox.Session) -> None:
    """Serve the docs with live reload."""
    _sync(session)
    session.run("mkdocs", "serve", *session.posargs)


@nox.session(python=PRIMARY_PYTHON)
def llms_check(session: nox.Session) -> None:
    """Check that llms-full.txt documents the public API with its real signatures."""
    _sync(session)
    session.run("python", "scripts/check_llms_full.py", *session.posargs)


@nox.session(python=PRIMARY_PYTHON)
def build(session: nox.Session) -> None:
    """Build the wheel and the sdist into an empty dist/."""
    _build(session)


@nox.session(python=PRIMARY_PYTHON)
def build_check(session: nox.Session) -> None:
    """Build both archives and check their metadata and contents."""
    _sync(session)
    _build(session)
    archives = [str(p) for p in pathlib.Path("dist").iterdir() if p.suffix in (".whl", ".gz")]
    session.run("twine", "check", "--strict", *archives)
    session.run("python", "scripts/check_dist.py")


@nox.session(python=PRIMARY_PYTHON)
def prek(session: nox.Session) -> None:
    """Run every commit hook over the whole tree."""
    _sync(session)
    session.run("prek", "run", "--all-files", "--show-diff-on-failure", *session.posargs)


@nox.session(python=False)
def clean(session: nox.Session) -> None:
    """Delete build output, reports and tool caches."""
    for name in ("build", "dist", "htmlcov", "site", ".pytest_cache", ".ruff_cache"):
        shutil.rmtree(name, ignore_errors=True)
    for name in (".coverage", "coverage.xml"):
        pathlib.Path(name).unlink(missing_ok=True)
