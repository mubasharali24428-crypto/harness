# Workspace and session quiet-hour rows — 2026-11-29 (V2)

Snapshot `9fdf62b5`. Draft `test_mp_quiet_hours_scoped.py`: **15 passed** twice. Real `notify.emit` on the real section1 0046 fixture, real global preference route; scoped rows written directly with SQL after printing the columns. db_now frozen at `2030-01-01 23:30 UTC`. No production edit; no ruling.

Printed columns (migration 0046 `notification_preferences`): id, team_id, user_id, scope_kind, scope_id, inapp, email, events, timezone, quiet_enabled, quiet_start, quiet_end, digest_period, digest_hour, last_digest_at, version, created_at, updated_at; unique (team_id, user_id, scope_kind, scope_id). The scoped PUT schema (notifications.py:683-699) accepts only inapp/email/events, so timezone/quietHours cannot be written through it — SQL is the only route available here.

| Case | Result | Deciding code |
|-|-|-|
| workspace row quiet_enabled=1 (22:00-07:00), global quiet disabled | `pending/immediate`, due now — the scoped row is ignored | notify.py:335-338 |
| session row quiet_enabled=1, global disabled | same — ignored | same |
| urgent approval with global quiet disabled and a scoped row | `pending/immediate` (urgent_bypass only appears when a global window actually applies) | notify.py:340-342 |
| global window 22:00-07:00 (inside now), workspace row 10:00-11:00 | `pending/quiet_hours`, due 2030-01-02 07:00 — global wins | notify.py:337-342 |
| global window 12:00-13:00 (outside now), workspace row 22:00-07:00 | `pending/immediate`, due now — the scoped row is ignored | same |
| urgent approval with a global window inside now | `pending/urgent_bypass`, due now | notify.py:342 |
| 12 time points around a midnight-wrapping 22:00-07:00 window | section4 `quiet_until` and section1 mirror agree at every point; 00/06 → 07:00 same day, 07/12/21 → None, 22/23 → 07:00 next day | notify.py:111-129; notifications.py:136-150 |
| section1 day-advance rule (`s > e and cur >= s`) vs section4 (`s >= e and cur >= s`) | equal for all sampled points; `s == e` returns None earlier in both | same |

The two implementations are identical in outcome despite the cosmetic `>` vs `>=` difference. The reason scoped rows are inert is exactly `notify.py:337`: `glob = next((r for r in rows if r["scope_kind"] == "global"), None)`, and the same global-only read appears in the section1 delivery mirror at `notifications.py:992`.

## Controls
notify.py and notifications.py cp-backed; every target `grep -c` = 1; each accepted control seen to FAIL; restores `cmp IDENTICAL`:
1. `if glob and glob["quiet_enabled"]:` → `if False:` → 2 global-window tests failed.
2. `glob = next(... scope_kind == "global" ...)` → `"workspace"` → 2 tests failed (glob became None for scope-less emits).
3. section1 mirror `inside = (s <= cur < e) ...` → `inside = True` → 4 comparison tests failed.
4. section1 mirror day-advance `(s > e and cur >= s)` → `(s > e and cur < e)` → 5 comparison tests failed.

## Open question only
Should workspace/session quiet hours exist at all? No ruling here.
