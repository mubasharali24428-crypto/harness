# Tested warnings patches for section1 and section5 — 2026-11-29 (U4)

Snapshot `e92fd5a6`, clean copy at `/private/tmp/hy4-b16/u4snap`. **Nothing applied to the main
checkout.** MRO printed with the section1 venv:
`(StarletteDeprecationWarning, UserWarning, Warning, Exception, BaseException, object)` — so the
batch 15 filter ending in `:DeprecationWarning` matched nothing. The patches below copy section4's
exact adapter (`v.isoformat(" ")` for datetime, `v.isoformat()` for date) and its category-less
filter, and were applied in the snapshot before the "after" runs.

## Real full-suite counts (clean snapshot, same test set before and after)

| Suite | Before | After | Change |
|-|-|-|-|
| section1 | `1302 passed, 68 skipped, 1780 warnings in 126.79s` | `1302 passed, 68 skipped, 24 warnings in 125.24s` | pass/skip identical; aiosqlite adapter group (1769 file-grouped warnings), Starlette notice and the aiosqlite source line gone |
| section5 | `643 passed, 10 skipped, 9 xfailed, 1 warning in 62.31s` | `643 passed, 10 skipped, 9 xfailed in 64.09s` | pass/skip/xfail identical; the single Starlette notice gone |

What remains in section1 (24 warnings, all printed):
- **on_event deprecation (15)** — `deploy/runners/services.py:303` (`@app.on_event("startup")`),
  `:309` (`shutdown`), `deploy/runners/observability.py:945` (startup), `:954` (shutdown),
  `fastapi/applications.py:4681` (`return self.router.on_event(...)`); file group
  `tests/test_deploy_observability.py: 10 warnings`.
- **thread-exception group (4 source groups)** —
  `_pytest/threadexception.py:58: PytestUnhandledThreadExceptionWarning: Exception in thread ...
  (_connection_worker_thread)`, each followed by `RuntimeError: Event loop is closed` from
  `aiosqlite/core.py` via `future.get_loop().call_soon_threadsafe(...)`. The nearest test line for
  all of them is `tests/test_scim_tokens.py::test_admin_mints_a_scim_token_shown_once`.

Fixtures and teardown order (from the fixture definitions, not a trace): the session-scoped
`event_loop` fixture at `tests/conftest.py:11-15` yields a loop then closes it; the function-scoped
`client` at `tests/test_scim_tokens.py:41-51` wraps an `AsyncClient`, and `factory` at `:32-38`
creates the engine and, after the yield, calls `await engine.dispose()` at `:38`. pytest-asyncio
finalizes the dependent `client` first, then `factory`; aiosqlite's worker thread then tries to
schedule onto a loop that is already closed. A real fix belongs in those fixtures, not in a filter.

## Negative probe

A snapshot-only test `warnings.warn("U4-PROBE-USERWARNING", UserWarning)` still printed
`tests/test_u4_probe.py:6: UserWarning: U4-PROBE-USERWARNING` (`1 passed, 1 warning`) **after** the
filters were installed; the probe file was then removed before the after-run. The filters suppress
only the named third-party message.

## Diffs (TEXT ONLY — not applied to the main checkout)

```diff
--- a/section1/tests/conftest.py
+++ b/section1/tests/conftest.py
@@ -1,7 +1,14 @@
 import asyncio
+import sqlite3
+from datetime import date, datetime
 from pathlib import Path
 
 import pytest
+
+# Same conversion as section4/tests/conftest.py at e92fd5a6: isoformat with a space
+# separator, exactly what the deprecated default adapter stored. Test-only.
+sqlite3.register_adapter(datetime, lambda v: v.isoformat(" "))
+sqlite3.register_adapter(date, lambda v: v.isoformat())
 from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
```

```diff
--- a/section1/pyproject.toml
+++ b/section1/pyproject.toml
@@ -35,6 +35,11 @@
 pythonpath = [".", "src", "../contracts/src", "../section8/src"]
+# One third-party notice (fastapi.testclient -> starlette) about httpx; StarletteDeprecationWarning
+# is a UserWarning, so no category is named here (same filter as section4/pyproject.toml at e92fd5a6).
+filterwarnings = [
+    "ignore:Using `httpx` with `starlette.testclient` is deprecated",
+]
 
 [tool.ruff]
```

```diff
--- a/section5/pyproject.toml
+++ b/section5/pyproject.toml
@@ -38,6 +38,10 @@
 pythonpath = ["src", "tests", "../contracts/src"]
+# Same third-party-only filter as section4/pyproject.toml at e92fd5a6; no category.
+filterwarnings = [
+    "ignore:Using `httpx` with `starlette.testclient` is deprecated",
+]
 
 [tool.ruff]
```

The batch 15 proposal was wrong twice: its adapter used `isoformat()` with `T` and forced `+00:00`
on naive values (changing stored text), and its filter named a category the warning does not have.
Both are corrected here and proved by the runs above.
