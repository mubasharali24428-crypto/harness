# hy4 batch 17 hand-back — V6 (intermittent teardown warning)

## Assumptions
Measurement only; no new permanent test and no negative control applies (the control is the same loop on the unpatched snapshot). No main-checkout edit; the fixture patch was applied in a second snapshot only.
Plan: 1. print collect ordering -> verify: preceding three files; 2. 30+10 loops with -W error -> verify: rate; 3. patch snap2 and rerun -> verify: rate; 4. grep fixture shapes -> verify: count; 5. doc.

## Status / duration
DONE. 2026-11-29 ~11:01–11:06 PKT (~00:05).

## Files
- `docs/briefs/evidence/mp/scim-teardown-flake-2026-11-29.md` (loops, diff, counts).

## Counts as printed
Ordering: test_runs_index_tuning.py, test_s1_r05_audit_route.py, test_scim_envelope.py, **test_scim_tokens.py**. Unpatched snapshot: Loop A `pass=30 fail=0 (N=30)`, Loop B `pass=10 fail=0 (N=10)` → **0/40**. Patched snap2: same `30/30` and `10/10` → **0/40**. The warning did not reproduce, so no first failing output exists. Grep over section1/tests: 55 files use `create_async_engine("sqlite+aiosqlite://")`; 4 have both a `client(factory)` fixture and `await engine.dispose()`: test_audit_emission.py, test_scim_tokens.py, test_scim_users.py, test_sso_oidc.py.
Proposed diff (text only): add `import asyncio` and `await asyncio.sleep(0)  # let aiosqlite workers drain before the loop is torn down` before `await engine.dispose()` in test_scim_tokens.py:32-38.

## Negative-control evidence
None applicable (measurement task). Control loop on the unpatched snapshot printed 0/40; the same loop on snap2 printed 0/40; no cmp needed because no main-checkout file changed.

## Least sure of
A warning seen once in batch 16 cannot be assigned a nonzero rate from these runs; the patch is not proven to fix anything.
