# hy4 batch 18 hand-back — W1 (wedged staging through the real route)

## Assumptions
Snapshot 9fdf62b5 (imports verified inside snap and snap2); real collab/api/staging routes and real DB; only stdlib disk calls injected via the V1 Injector, one at a time. No production edit; no ruling on whether a recovery path should exist.
Plan: 1. reach copymode#2 wedge -> verify: state tuple; 2. real route matrix -> verify: 11 passed twice; 3. four clear actions + six other points -> verify: table; 4. five controls -> verify: FAIL + cmp; 5. text-only diff in snap2 -> verify: before/after counts.

## Status / duration
DONE. 2026-11-29 ~11:10–11:27 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_wedged_staging_route.py` — **11 passed** twice (1.68 s, 1.53 s), snapshot section4 venv.
- `docs/briefs/evidence/mp/test_mp_wedged_staging_patched.py` — **1 passed** twice in snap2 only (proposed diff).
- `docs/briefs/evidence/mp/wedged-staging-route-2026-11-29.md`.

## Counts as printed
Route matrix: POST staged/approvals **raises FileNotFoundError**; GET approvals 200 (one executing row, paths a,b); GET participants 200; apply for the failed row 409 NOT_APPROVED; second run r2 200 empty; complete ok=false 200 and the staged route still raises. Only deleting manifest.json clears it; staging.stage itself raises; restart-shape client and a second complete do not. All six other injection points (unlink#4/5/6, mkdir#3, write_bytes#2, copy2#2) wedge identically.
snap2 full staging+collab files: **206 passed** before and **206 passed** after the diff. After the diff the route returns 200 with a new pending approval for `["b"]`; the old pinned file gives 10 failed, 1 passed.

## Negative-control evidence
Five controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. api.py `groups = await asyncio.to_thread(staging.pending_groups, runId, cfg[0])` → try/except FileNotFoundError → `10 failed, 1 passed` (protects: route raises).
2. staging.py `new = _read_staged(staged / "files" / p)` → `("file", b"")` → `11 failed` (protects: pending_groups raises on the missing staged file).
3. api.py approval-list return → raise 500 → `1 failed, 10 passed` (protects: GET approvals 200).
4. api.py roster return → raise 500 → `1 failed, 10 passed` (protects: GET participants 200).
5. staging.py `_load_manifest` → `return {}` → `11 failed` (protects: stale manifest is the carrier).
Exact old/new text is in the evidence doc.

## Least sure of
`service.py:2205` was read, and `staging.stage` was called directly in the wedged state (it raises); `_stage_outputs` itself was not run, so the "staging failed: ..." string it would return is inferred from its `except Exception`. The text-only diff is a proposal, not a recommendation.
