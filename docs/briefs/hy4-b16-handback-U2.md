# hy4 batch 16 hand-back — U2 (urgent vs mute, preferences, quiet hours)

## Assumptions
Snapshot e92fd5a6; section1 venv with section4/src on PYTHONPATH. Real notify.emit on the real 0046 fixture and real preference/mute routes; only db_now frozen at 2030-01-01 23:30 UTC. No production edit.
Plan: 1. run prior draft -> verify: 19 passed; 2. add scope precedence, mention email matrix, timezone/global-only quiet hours -> verify: 31 passed twice; 3. seven controls -> verify: FAIL + cmp; 4. table -> verify: case x file:line.

## Status / duration
DONE. 2026-11-29 ~10:02–10:07 PKT (~00:05).

## Files
- `docs/briefs/evidence/mp/test_mp_notify_urgent_mute.py` (31 passed twice).
- `docs/briefs/evidence/mp/notify-urgent-mute-2026-11-29.md` (case table with file:line).

## Counts as printed
First `19 passed, 204 warnings`; after additions `31 passed, 357 warnings in 2.97s`; second run identical. The warnings are the unpatched section1 aiosqlite adapter group (U4 patches and proves them).

Both reviewer-surviving holes are closed: an urgent approval reaches a user who muted the kind/run/session/workspace, and global in-app off suppresses even urgent events. Scope precedence is session over workspace over global; the scoped PUT schema accepts only inapp/email/events, so quiet hours are global-only (422 for timezone/quietHours on a scope). Email modes pinned for urgent approval and non-urgent mention; quiet hours use the global row's timezone (Asia/Tokyo inside/outside cases); three approvals in one 600 s window share a group_key and count=3 while an urgent one is separate.

## Negative-control evidence
notify.py cp-backed; uniqueness: all seven targets `grep -cF` = 1.
1. `if not urgent and await _muted(` -> `if await _muted(`: 4 urgent cases became suppressed (reviewer hole closed).
2. `if inapp == "off":` -> `if False:`: 4 inapp failures (reviewer hole closed).
3. `resolve(rows, kind)` -> constants: 7 email/precedence failures.
4. urgent marker in group_key -> `n`: both grouping pins failed.
5. digest condition -> `if email == "digest":`: digest-urgent failed.
6. quiet_enabled check -> False: 3 quiet failures.
7. urgent_bypass -> quiet_hours: urgent quiet-hour pin failed.
All restores: `cmp IDENTICAL`.

## Least sure of
The workspace quiet-hours conclusion is based on the scoped PUT schema refusing those fields; a direct DB write of a workspace quiet window is not tested.
