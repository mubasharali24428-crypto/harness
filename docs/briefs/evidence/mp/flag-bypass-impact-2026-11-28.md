# Flag-bypass impact map — 2026-11-28 (P1)

Snapshot `0c5a064b`. **Map only, no ruling.** An allowlist `team-a,other-team` excludes team B; every row below was observed with that flag set, calling as team-B member `evil` on team-B run `r3` (participation/presence) or with a team-B principal (notify). Pytest ids come from `test_mp_flag_bypass_pins.py` (draft in `docs/briefs/evidence/mp/`), which pins these observations with exact status and row-delta assertions.

Rows written columns are deltas measured before/after each call: RP = run_participants, PR = presence_records, PP = participant_prefs, TPS = team_presence_settings, NI = notification_inbox, NPref = notification_preferences, NMute = notification_mutes, AL = audit_log.

## Participation + presence (13 routes, team-B run r3)

| Route (pytest id suffix) | Status | Rows written | Collab-only state created? |
|-|-|-|-|
| observe | 200 | AL +1 | none |
| participate | 200 | none | none |
| leave | 200 | RP −1, AL +1 | no creation; cancels this user's pending handoff (participation.py:179-184) |
| rejoin | 200 | none (already on roster) | none |
| prefs_get | 200 | none | none |
| prefs_put | 200 | PP +1, AL +1 | none |
| mute | 200 | PP +1, AL +1 | none |
| unmute | 200 | none (already unmuted) | none |
| presence_get | 200 | none | none |
| heartbeat | 200 | PR +1 | none |
| presence_leave | 200 | none (no live row at that point) | none |
| settings_get | 200 | none | none |
| settings_put | 200 | TPS +1, AL +1 | none (mode=off also deletes stored presence rows, presence.py:447-450) |

## Notify (14 routes, team-B principal)

| Route (pytest id suffix) | Status | Rows written |
|-|-|-|
| inbox | 200 | none |
| unread_count | 200 | none |
| read_all | 200 | none in this fixture (the seeded row's state did not change with its string timestamps) |
| read | 200 | none in this fixture |
| dismiss | 200 | none in this fixture |
| snooze | 200 | none in this fixture |
| link | 200 | none |
| prefs_get | 200 | none |
| prefs_put | 200 | NPref +1 |
| scope_get | 422 VALIDATION_ERROR | none |
| scope_put | 422 VALIDATION_ERROR | none |
| mute | 404 NOT_FOUND (scope r1 belongs to team A) | none |
| unmute | 404 NOT_FOUND (unknown mute) | none |
| unsubscribe | 404 NOT_FOUND (unknown token) | none |

## Cross-team calls (team-B member on team-A run r1)

All 11 run-scoped participation/presence routes answer `404 NOT_FOUND` with no audit row from the handler; the two `/presence-settings` routes are team-scoped, so a run id is irrelevant and they were not treated as cross-team cases. Existing denial coverage: `test_foreign_team_gets_404_on_every_participation_route` (`test_participation.py:28`), `test_foreign_team_gets_the_same_404_as_unknown_run` (`test_presence.py:17`), and the draft pins `test_presence_family_cross_team_stays_404_pin[...]` for every route. Notify has no run id in its path; its cross-team isolation is covered by `test_inbox_is_private_to_the_user_and_the_team`, `test_scope_preferences_need_a_visible_scope_and_a_known_kind` and `test_cannot_mute_a_scope_you_cannot_see` (section1 tests).

## Reach summary (no verdict)

- No route in these three families returns `PILOT_NOT_ENABLED`; no collab-only approval, handoff or control-lease row is created by them.
- The only cross-family effect observed is `participation/leave` cancelling a pending handoff (a collab table) and `presence-settings PUT mode=off` deleting presence rows.
- Whether this is intended is one of the open questions in P6; this sheet does not answer it.


## Second table (batch 12 Q1): notify routes with real rows, three roles

Fixture `nenv2` in `test_mp_flag_failopen_pins.py`: team-B user `evil` with three inbox rows (real timestamps), run `r3` of a team-B project,
allowlist `team-a` (excludes team B). Same result for ENGINEER, VIEWER and ADMIN. Audit rows are not asserted (the fixture's `audit_log`
is a stub). The earlier 422 for `scope_get`/`scope_put` came from using scope kind `run`, which those routes do not accept
(`notifications.py:671-672`: only workspace or session); they were never exercised and stay NOT MAPPED here (needs the workspaces schema).

| Route | Status | Observed change (caller's own rows) |
|-|-|-|
| read `n1` | 200 | n1 unread -> read |
| dismiss `n2` | 200 | n2 unread -> dismissed |
| snooze `n3` (60 min) | 200 | n3 unread -> snoozed |
| read_all | 200 | n1, n2, n3 unread -> read |
| prefs_put | 200 | notification_preferences +1 |
| mute run `r3` | 201 | notification_mutes +1 |
| mute kind `approval` | 201 | notification_mutes +1 |

Caller role matters for `presence-settings PUT` only: the first table's `settings_put` row was an ADMIN (`presence.py:421-422` returns 403 for others).
