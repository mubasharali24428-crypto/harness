# Urgent versus mute, preferences and quiet hours on the real emitter — 2026-11-29 (U2)

Snapshot `e92fd5a6`. Draft `test_mp_notify_urgent_mute.py` (**31 passed** twice, zero warnings of our
own; 357 aiosqlite adapter warnings from the unpatched section1 pin, see U4). Uses the real
`notify.emit` on the real section1 0046 fixture (`make_env`), real mute/preference routes, real
workspace/session/run rows. The only double is `notify.db_now` frozen at `2030-01-01 23:30 UTC`
(inside 22:00–07:00 UTC). No ruling.

Printed deciding code: `notify.py:287-292` (in-app off before the mute exception),
`:181-193` (`_muted` scopes), `:81-92` (`resolve`: global→workspace→session, per-event beats scope
default), `:294-302` (`group_key` and unread grouping), `:328-345` (email modes, quiet hours,
dueAt), `:111-129` (`quiet_until`, wall clock in the user's zone).

| Case | Row result | Deciding code |
|-|-|-|
| urgent `approval`, muted `kind` | `created`, urgent=1 | notify.py:289-292 |
| urgent `approval`, muted `run` | `created`, urgent=1 | same |
| urgent `approval`, muted `session` | `created`, urgent=1 | same |
| urgent `approval`, muted `workspace` | `created`, urgent=1 | same |
| non-urgent same four mutes | `suppressed`, reason `muted`, 0 rows | notify.py:290-292 |
| mute of a different run | `created` | notify.py:181-193 (`scope_id` must match) |
| global in-app `off`, urgent and non-urgent | `suppressed`, reason `inapp_off` — the in-app check precedes the urgent exemption | notify.py:287-292 |
| per-event `events.approval.inapp=off` | approval suppressed, `mention` still `created` | notify.py:89-90 |
| global off + workspace on | `created` (workspace wins) | notify.py:280-288 |
| global off + workspace on + session off | `inapp_off` (session wins) | same |
| global on + workspace off + session on | `created` | same |
| global on + workspace off | `inapp_off` | same |
| email `off`, approval urgent or mention | `email_state=none`, reason `not_opted_in`, due None | notify.py:329,334-345 |
| email `urgent`, non-urgent mention | `none` / `urgent_only` | notify.py:332-333 |
| email `urgent`, urgent approval | `pending` / `immediate`, due = now | notify.py:334-339 |
| email `immediate`, mention | `pending` / `immediate`, due = now | same |
| email `digest`, mention | `digest` / `digest`, due None | notify.py:330-331 |
| email `digest`, urgent approval | `pending` / `immediate` (urgent skips digest) | notify.py:330-334 |
| quiet 22:00–07:00 UTC, now 23:30, mention | `pending` / `quiet_hours`, due `2030-01-02 07:00+00:00` | notify.py:111-129,335-342 |
| same window, urgent approval | `pending` / `urgent_bypass`, due `2030-01-01 23:30+00:00` | notify.py:342 |
| quiet hours + in-app | in-app `delivered` regardless of quiet hours | notify.py:343-345 |
| timezone `Asia/Tokyo`, window 22:00–07:00, now 23:30 UTC (08:30 JST) | outside → `immediate`, due now | notify.py:121-129 |
| timezone `Asia/Tokyo`, window 07:00–09:00 | inside → `quiet_hours`, due `2030-01-02 00:00+00:00` | same |
| quiet settings on a workspace scope | refused by the scoped PUT schema (422 `extra_forbidden` for `timezone`/`quietHours`); the emitter reads only the global row | notifications.py:683-699; notify.py:335-338 |
| three unkeyed approvals in one 600 s window | one row, `status` created/grouped/grouped, `count=3`, same `group_key` | notify.py:294-320 |
| urgent approval in the same window | separate row/new `group_key`, `count=1` | notify.py:294-295 |
| read group row | not reused; a new `created` row | notify.py:298-302 (`state='unread'`) |

## Controls

`notify.py` backed up with cp. Each target was `grep -cF` = 1 before mutation, each accepted control
was seen to FAIL, and the restore was proved `cmp` IDENTICAL:

1. `if not urgent and await _muted(` → `if await _muted(`: the four urgent cases became
   `suppressed` — this is the reviewer's surviving hole, now closed.
2. `if inapp == "off":` → `if False:`: 4 failures including global off and scope precedence —
   the reviewer's second surviving hole, now closed.
3. `inapp, email = resolve(rows, kind)` → constants: 7 failures across email modes and precedence.
4. urgent marker in `group_key` → always `n`: both grouping pins failed.
5. `if email == "digest" and not urgent:` → `if email == "digest":`: digest-urgent failed.
6. `if glob and glob["quiet_enabled"]:` → `if False:`: 3 quiet-hour failures.
7. `urgent_bypass` branch → `quiet_hours` for all: urgent quiet-hour failure.
