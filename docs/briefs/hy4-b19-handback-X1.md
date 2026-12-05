# hy4 batch 19 hand-back — X1 (applied versus lost staged files)

## Assumptions
Snapshot 9fdf62b5 (imports verified inside it); real staging/apply routes; V1 Injector and hand deletion/write of staged files only; no ruling on missing-staged-copy semantics.
Plan: 1. build A-D and print facts -> verify: 6 passed twice; 2. W1 diff in snap2 -> verify: silently-dropped cases; 3. alternative diff in snap3 -> verify: remaining wrong cases; 4. five controls -> verify: FAIL + cmp; 5. doc.

## Status / duration
DONE. 2026-11-29 ~15:40–16:05 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_staged_copy_cases.py` — **6 passed** twice (1.06 s, 0.95 s), snapshot section4 venv.
- `docs/briefs/evidence/mp/test_mp_staged_copy_cases_diff.py` — run in snap2 and snap3, `3 failed, 2 passed` twice each.
- `docs/briefs/evidence/mp/staged-copy-applied-or-lost-2026-11-29.md`.

## Counts as printed
All four cases make `pending_groups` and POST staged/approvals raise FileNotFoundError while GET approvals stays 200. Manifest entries have only `{action, kind}`; the approval view has one group digest and no per-path hash. W1 diff: A drops landed a, **B and C silently drop the lost b**, D drops the never-staged c, healthy unchanged. Alternative "target differs from baseline" diff: **identical outcomes for A-D** — it still drops landed a (baseline advanced on landing) and lost b (`stage()` restored target to baseline).

## Negative-control evidence
Five controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. staging.py add skip-missing filter → `4 failed, 2 passed` (protects: unpatched code must not silently drop case B).
2. staging.py `_load_manifest` → `return {}` → `5 failed, 1 passed`.
3. api.py staged route try/except FileNotFoundError → `4 failed, 2 passed`.
4. staging.py manifest entry add `"sha"` key → `5 failed, 1 passed` (protects: no per-path hash).
5. staging.py `shutil.copy2(target, stage_file)` → `pass` → `6 failed` (protects: healthy stage files one approval for both — the case a fix must NOT change).
Exact old/new text in the evidence doc.

## Least sure of
Case D is synthetic (hand-written manifest), not reachable through routes alone; the doc says why. The pinned file passes only while the defect exists by design. Neither diff is recommended or ruled on.
