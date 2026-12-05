# hy4 batch 17 hand-back — V2 (scoped quiet-hour rows)

## Assumptions
Snapshot 9fdf62b5; real notify.emit and real preference routes on the 0046 SQLite fixture; db_now frozen at 2030-01-01 23:30 UTC. Scoped rows written by SQL because the scoped PUT schema refuses those fields. No production edit; no ruling.
Plan: 1. print migration columns and both quiet_until functions -> verify: lines shown; 2. cases a-e + 12 time points -> verify: 15 passed twice; 3. four controls including the section1 mirror -> verify: FAIL + cmp; 4. table.

## Status / duration
DONE. 2026-11-29 ~10:37–10:43 PKT (~00:06).

## Files
- `docs/briefs/evidence/mp/test_mp_quiet_hours_scoped.py` (15 passed twice).
- `docs/briefs/evidence/mp/quiet-hours-scoped-2026-11-29.md`.

## Counts as printed
`15 passed in 0.88s` and `15 passed in 1.13s`. A workspace or session quiet row with quiet_enabled=1 is inert: emit reasons are `immediate` (or `urgent_bypass` only when a global window applies). A global window wins over a different scoped window. The two quiet_until implementations agree at all 12 sampled boundary points around 22:00-07:00.

## Negative-control evidence
notify.py and section1 notifications.py cp-backed; each target `grep -c` = 1:
1. `        if glob and glob["quiet_enabled"]:` → `        if False:  # MUTATION-V2-1` → 2 failures.
2. `        glob = next((r for r in rows if r["scope_kind"] == "global"), None)` → `... "workspace" ...` → 2 failures.
3. section1 `    inside = (s <= cur < e) if s < e else (cur >= s or cur < e)` → `    inside = True  # MUTATION-V2-3` → 4 failures.
4. section1 `    day = local.date() + timedelta(days=1 if (s > e and cur >= s) else 0)` → `... (s > e and cur < e) ...` → 5 failures.
All restores: `cmp IDENTICAL`.

## Least sure of
The pure quiet_until functions were compared side by side; the section1 email-delivery job's use of them was read, not executed.
