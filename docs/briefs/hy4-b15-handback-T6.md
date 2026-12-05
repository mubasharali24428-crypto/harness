# hy4 batch 15 hand-back — T6 (warnings audit)

## Assumptions

Snapshot `e92fd5a6`; suites run read-only with the main checkout's venvs and `-p no:cacheprovider -rw`. No pyproject/conftest edit, no patch applied. Section4 on the same pin prints zero warnings (`12 passed`).

Plan: 1. run section1/section5/section7 -> verify: printed totals. 2. group warnings -> verify: counts add up. 3. write proposed diffs -> verify: text only.

## Status / duration

DONE. 2026-11-29 09:21–09:25 PKT (~00:04).

## Files written

- `docs/briefs/evidence/mp/warnings-proposals-2026-11-29.md`

## Counts as printed

- section1: `1315 passed, 68 skipped, 1820 warnings in 128.95s`. Groups: aiosqlite datetime adapter 1805, FastAPI `on_event` ~10, `PytestUnhandledThreadExceptionWarning` ~4, Starlette 1.
- section5: `643 passed, 10 skipped, 9 xfailed, 1 warning in 62.41s` (StarletteDeprecationWarning).
- section7 vitest: `Test Files 14 passed`, `Tests 282 passed`, 1 tooling notice (Vite CJS deprecation).

Proposed diffs (text only) register an explicit sqlite datetime adapter in section1's conftest — the same shape as commit e92fd5a6 for section4 — and a scoped filter for the Starlette notice. The `on_event` and thread-exception groups need code changes, not filters.

No test draft and no negative control apply (review only).

## Least sure of

The exact split of the ~15 ungrouped section1 warnings between thread-exception and deploy deprecation groups; the grouped 1805 plus printed totals are exact, but pytest emitted a few groups without a per-file count.
