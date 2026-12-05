# hy4 batch 11 hand-back — P1 (flag-bypass impact map)

## Assumptions

Snapshot `0c5a064b` (`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`); import path under `/private/tmp/hy4-b11/snap`. Allowlist `team-a,other-team` excludes team B. Pins assert exact status and row deltas; each docstring states "pins current behaviour, not a ruling". No ruling, no fix.

Plan: 1. enumerate routes -> verify: 13 + 14 routes. 2. draft pins -> verify: pass count. 3. four negative controls -> verify: failing lines + cmp. 4. table -> verify: every route has a row.

## Status / duration

DONE. 2026-11-28 22:13–22:22 PKT (~00:09).

## Files written

- `docs/briefs/evidence/mp/test_mp_flag_bypass_pins.py`
- `docs/briefs/evidence/mp/flag-bypass-impact-2026-11-28.md`

## Counts as printed

`40 passed, 53 warnings in 2.00s` (first run), `40 passed, 53 warnings in 2.41s` (post-restore), and `40 passed` in the second combined Python run (`67 passed, 622 warnings in 4.24s` across all five new Python drafts).

## Result table summary (full table in the impact doc)

- 13 participation/presence routes on team-B run r3: all 200; rows written include AL+1 (observe, leave, prefs_put, mute, settings_put), RP−1 (leave), PP+1 (prefs_put, mute), PR+1 (heartbeat), TPS+1 (settings_put). No approval, handoff or lease row created; `participation/leave` cancels a pending handoff.
- 14 notify routes: 200 for 9, 422 VALIDATION_ERROR for 2 scope-preference routes, 404 NOT_FOUND for mute/unmute/unsubscribe. NPref+1 on prefs_put; no other rows.
- Cross-team (team-B member on team-A run r1): all 11 run-scoped routes 404 NOT_FOUND. Coverage cited in the doc: `test_foreign_team_gets_404_on_every_participation_route`, `test_foreign_team_gets_the_same_404_as_unknown_run`, plus the new `test_presence_family_cross_team_stays_404_pin[...]` pins. The two `/presence-settings` routes are team-scoped, not run-scoped.

## Negative-control evidence

Backups via `cp … .mine` in the snapshot; mutations/reverts via the edit tool; restores proved with cmp.

1. `participation.py` leave DELETE predicate inverted: `FAILED ...test_presence_family_on_own_team_with_excluding_allowlist_pin[leave]` with `assert 409 == 200`; cmp `P1 NC1 cmp: IDENTICAL`.
2. `participation.py` `_set_prefs` audit disabled: `FAILED ...[mute]` and `...[prefs_put]` with `{'audit_log': 0} != {'audit_log': 1}`; cmp `P1 NC2 cmp: IDENTICAL`.
3. `presence.py` heartbeat INSERT retargeted to a missing table: `FAILED ...[heartbeat]` with `sqlite3.OperationalError: no such table: presence_records_x`; cmp `P1 NC3 cmp: IDENTICAL`.
4. `presence.py` settings INSERT retargeted: `FAILED ...[settings_put]` with `no such table: team_presence_settings_x`; cmp `P1 NC4 cmp: IDENTICAL`.

## Least sure of

The notify read/dismiss/snooze row deltas are 0 in the minimal fixture (seeded string timestamps), so the doc reports the observed 200/no-row result rather than claiming those handlers never write.
