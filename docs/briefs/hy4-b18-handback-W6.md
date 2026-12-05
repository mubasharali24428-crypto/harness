# hy4 batch 18 hand-back — W6 (takeover during an in-flight apply)

## Assumptions
Snapshot 9fdf62b5 (section4 imports verified inside it); real apply/control routes and real DB; a Path.write_bytes wrapper blocks the worker thread on a threading.Event and the clock is moved 61 s. No production edit; no ruling on whether the apply should be atomic or the lease authoritative.
Plan: 1. share one app/DB across two threads -> verify: fresh TestClient with same routers/overrides; 2. two pause points -> verify: 2 passed twice; 3. five controls -> verify: FAIL + cmp; 4. table.

## Status / duration
DONE. 2026-11-29 ~12:10–12:26 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_apply_during_takeover.py` — **2 passed** twice (0.79 s, 0.83 s), snapshot section4 venv.
- `docs/briefs/evidence/mp/apply-during-takeover-2026-11-29.md`.

## Counts as printed
First pause (first write_bytes, claim already old leader): apply request **403 NOT_LEADER**, a/b both landed new bytes, approval `executing/None`, audit `requested, approved, claimed, control.acquired` with **no approval.completed**; old leader complete 403, new leader complete 200 → `failed`. Second pause (before claim): apply 403, bytes unchanged, approval `approved`, audit `requested, approved, control.acquired`; old complete 403, new complete 409 NOT_EXECUTING. No SQLite lock error.

## Negative-control evidence
Five controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. collab.py `_require_executor` guard → `if False:` → `2 failed` (this is the required control: post-takeover completion succeeds for the old leader when the guard is off).
2. control.py `takeover = True` → `False` → `1 failed, 1 passed`.
3. control.py disconnect timeout 60 → `+ 60` → `2 failed`.
4. staging.py `tpath.write_bytes(val)` → `pass` → `1 failed` after the wrapper's 15 s wait expired (pause point never reached); reported honestly.
5. collab.py `"approval.claimed"` → `"approval.mutated"` → `1 failed, 1 passed`.
Exact old/new text in the evidence doc. After all restores: 2 passed.

## Least sure of
No live Postgres and no real multi-process client; the two TestClients share one Python process and one file-backed SQLite engine, so this pins the in-process threaded behaviour only. The fake clock is advanced by the main thread while the worker is paused, not by wall time.
