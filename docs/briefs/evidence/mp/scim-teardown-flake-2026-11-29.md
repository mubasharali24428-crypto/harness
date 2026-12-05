# Intermittent aiosqlite teardown warning — 2026-11-29 (V6)

Snapshot `9fdf62b5`. Measurement task: no new permanent test and no negative control applies. The control is the same loop on an unpatched snapshot; a patched SECOND snapshot (`/private/tmp/hy4-b17/snap2`) was used for the proposal. No main-checkout file edited.

## Ordering printed with --collect-only -q
`tests/test_runs_index_tuning.py`, `tests/test_s1_r05_audit_route.py`, `tests/test_scim_envelope.py`, **`tests/test_scim_tokens.py`**, `tests/test_scim_users.py` (scim_tokens is file 93 in the collected order).

## Loop (printed verbatim)
`for i in $(seq 1 30); do PYTHONPATH=... $PY -m pytest tests/test_scim_tokens.py -q -p no:cacheprovider -W error::pytest.PytestUnhandledThreadExceptionWarning --basetemp=$(mktemp -d ...); done` then the same 10 times with the three preceding files added.

| Snapshot | Loop A: scim alone (N=30) | Loop B: three preceding files + scim (N=10) | Rate |
|-|-|-|-|
| unpatched `/private/tmp/hy4-b17/snap` | `pass=30 fail=0` | `pass=10 fail=0` | **0/40** |
| patched `/private/tmp/hy4-b17/snap2` | `pass=30 fail=0` | `pass=10 fail=0` | **0/40** |

The warning did **not** reproduce in any of the 40 unpatched runs, matching the reviewer's three full-suite runs. A first failing output therefore does not exist; 0/40 is the measured rate, not a failed task. The four `PytestUnhandledThreadExceptionWarning` groups seen in batch 16 remain an observation from that one run, not a reproducible rate.

## Fixture shape and proposal (text only, NOT applied to the main checkout)

`test_scim_tokens.py:32-38`: `factory` creates `create_async_engine("sqlite+aiosqlite://")`, creates tables, yields `async_sessionmaker(engine, expire_on_commit=False)`, then `await engine.dispose()`; `client` at `:41-51` depends on `factory` and wraps an `AsyncClient`. The session-scoped `event_loop` at `tests/conftest.py:11-15` closes the loop after the loop pytest-asyncio finalizes dependent fixtures (client first, then factory).

`grep -rlF 'create_async_engine("sqlite+aiosqlite://")' section1/tests` → **55 files**; of those, **4** have both a `client(factory)` fixture and `await engine.dispose()`: `test_audit_emission.py`, `test_scim_tokens.py`, `test_scim_users.py`, `test_sso_oidc.py`.

Minimal proposed diff (applied in snap2 only, both loops rerun there with 0/40 failures):

```diff
--- a/section1/tests/test_scim_tokens.py
+++ b/section1/tests/test_scim_tokens.py
@@
+import asyncio
 import hashlib
 import secrets
@@
     yield async_sessionmaker(engine, expire_on_commit=False)
+    await asyncio.sleep(0)  # let aiosqlite workers drain before the loop is torn down
     await engine.dispose()
```

Because the flake did not reproduce, the patch cannot be shown to fix anything; it is a text-only proposal, and the same 0/40 rate after it is the honest result. A larger redesign (function-scoped loop or explicit connection close) was rejected as disproportionate to an unobserved event.
