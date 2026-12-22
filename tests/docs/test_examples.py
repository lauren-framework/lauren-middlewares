"""Every python block in the documentation runs, and every relative link resolves."""

from __future__ import annotations

import pathlib
import re
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGES = sorted(
    [
        ROOT / "README.md",
        ROOT / "llms.txt",
        *(ROOT / "docs").rglob("*.md"),
        *(ROOT / "skills").rglob("*.md"),
    ]
)
BLOCK = re.compile(r"^```python\n(.*?)^```", flags=re.DOTALL | re.MULTILINE)
LINK = re.compile(r"\]\((?!https?:|#|mailto:)([^)#]+)")


def _id(path: pathlib.Path) -> str:
    return path.relative_to(ROOT).as_posix()


@pytest.mark.parametrize("page", [p for p in PAGES if BLOCK.search(p.read_text())], ids=_id)
def test_python_blocks_run(page, monkeypatch):
    """Blocks of one page run in order and share their names, as a reader would use them."""
    module = types.ModuleType("documented_app")
    monkeypatch.setitem(sys.modules, module.__name__, module)
    for source in BLOCK.findall(page.read_text(encoding="utf-8")):
        exec(compile(source, _id(page), "exec"), module.__dict__)


@pytest.mark.parametrize("page", PAGES, ids=_id)
def test_relative_links_resolve(page):
    for target in LINK.findall(page.read_text(encoding="utf-8")):
        assert (page.parent / target).exists(), target
