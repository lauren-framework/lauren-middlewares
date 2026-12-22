"""Check that llms-full.txt documents the public API with its real signatures.

For every name in ``lauren_middlewares.__all__`` there must be a ``## `name` `` heading,
and every function must be shown with exactly the parameters and defaults it has. The
copies shipped inside the package must equal the files at the repository root.
"""

from __future__ import annotations

import ast
import inspect
import pathlib
import re
import sys

import lauren_middlewares

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "lauren_middlewares"


def _documented_signatures(text: str) -> dict[str, dict[str, str]]:
    """``{function: {parameter: default}}`` from the ``def`` lines in python blocks."""
    found: dict[str, dict[str, str]] = {}
    for block in re.findall(r"```python\n(.*?)```", text, flags=re.DOTALL):
        for node in ast.walk(ast.parse(block)):
            if isinstance(node, ast.FunctionDef):
                args = node.args
                found[node.name] = {
                    arg.arg: "" if default is None else ast.unparse(default)
                    for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True)
                } | {arg.arg: "" for arg in args.args}
    return found


def _real_signature(function: object) -> dict[str, str]:
    """The parameters of a public function and the source text of their defaults."""
    parameters = inspect.signature(function).parameters.values()  # ty: ignore[invalid-argument-type]
    return {
        p.name: ""
        if p.default is p.empty
        else getattr(p.default, "__name__", None)
        or ast.unparse(ast.parse(repr(p.default), mode="eval"))
        for p in parameters
    }


def problems() -> list[str]:
    """Return everything that is out of step."""
    text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    found = [
        f"src/lauren_middlewares/{name} differs from {name}: copy it again"
        for name in ("llms.txt", "llms-full.txt")
        if (PACKAGE / name).read_bytes() != (ROOT / name).read_bytes()
    ]
    signatures = _documented_signatures(text)
    for name in lauren_middlewares.__all__:
        if not re.search(rf"^#+ .*`{re.escape(name)}`", text, flags=re.MULTILINE):
            found.append(f"llms-full.txt has no heading for `{name}`")
        value = getattr(lauren_middlewares, name)
        if inspect.isfunction(value):
            real = _real_signature(value)
            if signatures.get(name) != real:
                found.append(f"llms-full.txt documents {name}{signatures.get(name)}, it is {real}")
    return found


def main() -> int:
    """Print the problems and return the exit status."""
    found = problems()
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        print(f"llms-full.txt documents all {len(lauren_middlewares.__all__)} public names")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
