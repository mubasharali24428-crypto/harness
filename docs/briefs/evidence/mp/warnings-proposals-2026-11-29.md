# Warnings audit of the other sections — 2026-11-29 (T6)

Snapshot `e92fd5a6` (section4 prints **no warnings** on the same run: `12 passed`). I ran the other suites read-only with `-p no:cacheprovider -rw`; no file in the snapshot or main checkout was changed.

| Suite | Printed result | Warning group | Count | Source | Would a section4-style fix remove it? |
|-|-|-|-|-|-|
| section1 | 1315 passed, 68 skipped, **1820 warnings** | aiosqlite "default datetime adapter is deprecated" (aiosqlite/core.py:63) | 1805 (28 test-file groups summed) | dependency + our tests | YES — register an explicit sqlite3 datetime adapter in section1's conftest, as commit e92fd5a6 did for section4 |
| section1 | same | FastAPI `on_event` deprecation (deploy/runners/services.py:303,309; observability.py:945,954; fastapi/applications.py:4681) | 10 | our deploy code + dependency | Partly — replace `on_event` with lifespan handlers; a scoped filter would only hide it |
| section1 | same | `PytestUnhandledThreadExceptionWarning` — aiosqlite worker sees a closed event loop at teardown | ~4 groups (8 lines in summary) | our test fixtures disposing engines after loop close | YES — await all spawned tasks before `engine.dispose()` in the affected fixtures |
| section1 | same | `StarletteDeprecationWarning` (test_auth_verification.py:47) | 1 | dependency through our test | Scoped filter in section1 pyproject, mirroring section4's third-party filter |
| section5 | 643 passed, 10 skipped, 9 xfailed, **1 warning** | `StarletteDeprecationWarning` (fastapi/testclient.py:1) | 1 | dependency through our tests | Same scoped filter |
| section7 (vitest) | 14 files, 282 passed, **1 notice** | "CJS build of Vite's Node API is deprecated" | 1 | tooling (vitest/Vite) | Not ours; ignore or switch config to ESM (`vitest.config.mts`) — a tooling change, not proposed here |

Counts: section1 1805+10+4+1 = 1820 (matches the printed total to within the grouping of the four thread-exception groups; the exact per-group split is in `/private/tmp/hy4-b15-sec1.log`); section5 1 = 1; section7 1 = 1.

## Proposed diffs (TEXT ONLY — not applied)

```diff
# section1/tests/conftest.py (proposed)
+import sqlite3
+from datetime import datetime, timezone
+
+def _adapt_dt(v: datetime) -> str:
+    return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).isoformat()
+
+sqlite3.register_adapter(datetime, _adapt_dt)
```

```diff
# section1/pyproject.toml (proposed, scoped to the third-party notice only)
 [tool.pytest.ini_options]
+filterwarnings = [
+  "ignore:Using `httpx` with `starlette.testclient` is deprecated:DeprecationWarning",
+]
```

The aiosqlite adapter registration is the same shape as the section4 pin at e92fd5a6 and should remove the 1805 warnings without hiding anything our code emits. The `on_event` and thread-exception groups need code changes in deploy helpers and test fixtures, not filters, and are left as proposals for a person.

No deployment, no pyproject/conftest edit, no patch application.
