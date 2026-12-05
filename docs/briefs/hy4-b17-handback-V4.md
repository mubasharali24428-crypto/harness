# hy4 batch 17 hand-back — V4 (staging with takeover)

## Assumptions
The ctl fixture already mounts the api and control routers on one app/DB; setup_staged redirects only the staging root. Real requests; one injected OSError. No production edit; no ruling.
Plan: 1. verify app assembly -> verify: real routes; 2. five cells -> verify: 5 passed twice; 3. five controls -> verify: FAIL + cmp; 4. table.

## Status / duration
DONE. 2026-11-29 ~10:50–10:56 PKT (~00:06).

## Files
- `docs/briefs/evidence/mp/test_mp_staging_with_takeover.py` (5 passed twice).
- `docs/briefs/evidence/mp/staging-with-takeover-2026-11-29.md`.

## Counts as printed
`5 passed in 1.34s`, second `5 passed in 1.17s`. New leader can decide and apply; old leader cannot. A staged approval's requester is `system:staging`, so after takeover only the new leader can complete the injected-failure executing row; old leader and the proposal author get 403; new leader can then retry via a new pending row. Audit order printed: `AUDIT-CELL1 ['control.acquired', 'approval.completed']`; takeover touches no approval row.

## Negative-control evidence
control.py/collab.py/staging.py cp-backed; five targets `grep -c` = 1:
1. `    return timedelta(seconds=max(0, collab._int_env(DISCONNECT_ENV, 60)))` → `+ 60)  # MUTATION-V4-1` → 5 failed.
2. `                detail["takeover"] = "holder_disconnected"` → `"mutated"` → `assert 'mutated' == 'holder_disconnected'`.
3. `                takeover = True` → `takeover = False  # MUTATION-V4-3b` → 5 failed.
4. `    if p.userId != row.requester_user_id and p.userId != await _leader_id(db, run_id):` → `    if False:  # MUTATION-V4-4` → `assert 200 == 403`.
5. `                tpath.write_bytes(val)` → `                pass  # MUTATION-V4-5` → 2 apply tests failed.
A vacuous control (disabling `_takeable`, already legal at +61 s) left all 5 green; reported and replaced by control 3. All restores: `cmp IDENTICAL`.

## Least sure of
The collaboration event half is inferred from control.py:81-84 (no agent_events table in the fixture). Takeover during an in-flight apply on another thread: **NEEDS-REVIEWER-RUN**.
