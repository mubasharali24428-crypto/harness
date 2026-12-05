"""Durability guard: any test file that creates an async engine must dispose it.

Read-only AST scan of the test files next to this one. No production code.
"""
import ast
from pathlib import Path


def _creates_engine(tree):
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "create_async_engine"
        for n in ast.walk(tree)
    )


def _mentions_dispose(tree, text):
    if "dispose" in text:
        return True
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "dispose"
        for n in ast.walk(tree)
    )


def test_every_async_engine_is_disposed():
    bad = []
    for path in sorted(Path(__file__).parent.glob("test_*.py")):
        text = path.read_text()
        tree = ast.parse(text)
        if _creates_engine(tree) and not _mentions_dispose(tree, text):
            bad.append(path.name)
    assert not bad, "create_async_engine without dispose: " + ", ".join(bad)
