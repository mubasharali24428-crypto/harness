# Email delivery job with scoped quiet hours — 2026-11-29 (W4)

Snapshot `9fdf62b5` (section1 imports verified inside it). Draft
`test_mp_quiet_hours_delivery_job.py` copied to the snapshot's section1/tests with the
reviewer-fixed `test_mp_quiet_hours_scoped.py` and `test_mp_notify_urgent_mute.py`.
**7 passed twice** (0.67 s, 0.69 s) in the snapshot's **section1 venv**,
`PYTHONPATH=$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src:$SNAP/section8/src`,
private basetemp, `-p no:cacheprovider`. `deliver_due` and `run_digests` are the **real**
functions; the only double is an in-memory delivery sink with `async deliver(to, subject, ...)`.
Scoped quiet rows are written by SQL exactly as in V2. No production edit; no ruling.

## Printed signatures and quiet_until call sites
- `deliver_due(factory, now: datetime.datetime, *, delivery=None, settings=None, limit: int = 100) -> dict[str, int]` — `notifications.py:953`.
- `run_digests(factory, now: datetime.datetime, *, delivery=None, settings=None) -> dict[str, int]` — `notifications.py:1032`.
- `notifications.py:993`: `until = quiet_until(now, glob["timezone"], glob["quiet_start"], glob["quiet_end"])` inside `deliver_due`.
- `notifications.py:1062`: `if gp.get("quiet_enabled") and quiet_until(` inside `run_digests`.

`deliver_due` calls `_pref_rows(db, team, user, r["workspace_id"], r["session_id"])` (:982), so
it **loads** the global, workspace and session rows when the ids are present; it then selects
`glob = next((x for x in prefs if x["scope_kind"] == "global"), None)` (:989) and reads quiet
hours **only from that global row**. `run_digests` never calls `_pref_rows`: its only preference
read is `SELECT ... WHERE scope_kind='global'` (:1048-1049). Neither job reads a scoped quiet row.

## What the job actually does (all through real fixtures/routes)
| Cell | Now | Result | Row afterwards |
|-|-|-|-|
| held row, before its due | 2030-01-02 06:59 (actually 23:31 vs due 07:00) | `{"scanned":0,"sent":0,"held":0}`, no delivery | still `pending/quiet_hours`, due 07:00 |
| held row at its due | 2030-01-02 07:00 | `scanned=1, sent=1` | `email_state=sent`, reason `delivered`, `email_attempts=1`; in-app `state=unread` unchanged |
| global quiet switched ON after emit | 23:31 | `scanned=1, sent=0, held=1` | held again: reason `quiet_hours`, due 2030-01-02 07:00 — **the job re-checks the global window at send time** |
| workspace + session quiet rows 22:00-07:00, global disabled, scope ids passed to emit | 23:31 | `sent=1, held=0` | `sent` — the scoped quiet rows are ignored |
| urgent approval inside a global window | 23:31 | `sent=1, held=0` | `sent`, emit reason was `urgent_bypass` |
| digest user, global quiet active | 23:31 | `{"users":0,"sent":0,"skipped":0}` | row stays `email_state=digest` |
| same digest user after quiet ends | 2030-01-02 08:01 | `users=1, sent=1` | `sent`, reason `digest_delivered`; global `last_digest_at` set |
| digest user with a DIFFERENT scoped quiet row, global disabled | 23:31 | `sent=1` | `sent` — `run_digests` never reads scoped rows |

The digest audit row `notification.digest_sent` is written at `notifications.py:1110` but is
**not asserted** in this draft; the evidence above is the inbox/email-state and `last_digest_at`.

## Negative controls (all in snapshot copies, restored byte-identically)
| # | file | old → new (exact) | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | notifications.py | `            glob = next((x for x in prefs if x["scope_kind"] == "global"), None)` → `            glob = next((x for x in reversed(prefs) if x["quiet_enabled"]), None)  # MUTATION-W4-1` | 1 | W4 `1 failed, 6 passed` (`test_job_uses_only_the_global_row_for_quiet`); fixed V2 still `15 passed` | the delivery job ignores scoped quiet rows — the reviewer's exact "most specific enabled row" mutation must fail a W4 test |
| 2 | notify.py | `        glob = next((r for r in rows if r["scope_kind"] == "global"), None)` → `        glob = next((r for r in reversed(rows) if r["quiet_enabled"]), None)  # MUTATION-W4-2` | 1 | fixed V2 `5 failed, 10 passed`; W4 `1 failed, 6 passed` | `emit` reads only the global row |
| 3 | notifications.py | `            if gp.get("quiet_enabled") and quiet_until(` → `            if False and quiet_until(  # MUTATION-W4-3` | 1 | `2 failed, 5 passed` | `run_digests` skips during a global window |
| 4 | notifications.py | `" AND scope_kind='global'"), {"t": team, "u": user})).mappings().first()` → `... 'workspace' ...  # MUTATION-W4-4` | 1 (Python `str.count`) | `2 failed, 5 passed` | `run_digests` reads only the global preference row |
All four restores printed `IDENTICAL` via `cmp`.
