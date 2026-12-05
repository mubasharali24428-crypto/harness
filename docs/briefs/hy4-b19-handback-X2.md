# hy4 batch 19 hand-back — X2 (takeover mid-apply aftermath)

## Assumptions
W6's threaded first/second pause as the start state; real routes afterwards; repo verify_chain used as-is. No production edit; no ruling.
Plan: 1. reuse W6 harness -> verify: state; 2. steps 1-5 -> verify: 2 passed twice; 3. five controls -> verify: FAIL + cmp; 4. doc.

## Status / duration
DONE. 2026-11-29 ~16:05–16:25 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_takeover_aftermath.py` — **2 passed** twice (1.03 s, 0.92 s), snapshot section4 venv.
- `docs/briefs/evidence/mp/takeover-mid-apply-aftermath-2026-11-29.md`.

## Counts as printed
First pause: GET approvals 200 one `executing/None` [a,b]; participants leader eng3; history 200; POST staged/approvals 200 with **zero** approvals, manifest `{}`, staged empty; audit has no "landed" row; lead complete 403, eng3 200, eng2 403. Second pause: one `approved` row, manifest a,b intact, staged a,b, POST reuses the approval, eng3 complete 409 NOT_EXECUTING. `verify_chain` RAISED `sqlite3.OperationalError: no such column: chain_pos` on both — ctl fixture lacks migration 0036.

## Negative-control evidence
Five controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. collab.py executor guard → `if False:` → `2 failed` (old leader completion succeeds).
2. staging.py manifest write → `pass` → `1 failed, 1 passed` (stale manifest files a second approval).
3. control.py disconnect 60 → `+ 60` → `2 failed`.
4. collab.py `"approval.claimed"` → `"approval.mutated"` (full line) → `1 failed, 1 passed`.
5. api.py approval list → raise 500 → `2 failed`.
A vacuous `takeover = True` control and a malformed partial-string edit were both reported and replaced. Exact old/new text in the evidence doc.

## Least sure of
Step 3 (a second apply on already-matching bytes) is not reachable because the route files no new approval; NEEDS-REVIEWER-RUN, not faked. Audit-chain verification needs the Postgres fixture (0036); the SQLite `ctl` fixture raised. No audit-chain corruption control was run here.
