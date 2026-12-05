# Notification recipients — 2026-11-29 (S4)

Snapshot `0c5a064b`. File:line printed before writing: `collab.py:198-213` (`_notify`:
self/None is a no-op, then `notify.emit`), `:746` (handoff offered), `:809` (handoff decided),
`:932` (approval requested); `notify.py:228-258` (`emit` validation/savepoint), `:261-279`
(`_emit`: team-membership check then scope/preference lookup); `discussion.py:232-258`
(`_notify_mentions`). Draft `test_mp_notify_recipients.py`: 7 passed twice.

| Event | Recipient rule | kind | dedupe_key | urgent | Muted / quiet / removed / self / pilot off |
|-|-|-|-|-|-|
| handoff offered | `to_user_id` (`collab.py:746`) | handoff | `handoff:{hid}:offered` | default | self no-op at `:205`; recipient removed → `not_in_team` (`notify.py:265-269`); muted/quiet handled in `_emit`/prefs (not re-run here); collab gate applies to the route, not the emit |
| handoff accepted/rejected | `h.from_user_id` (`:809`) | handoff | `handoff:{hid}:{new}` | default | as above; actor is the recipient, so self no-op does not fire |
| approval requested | `_leader_id` (`collab.py:932`) | approval | `approval:{aid}` | **True** | self no-op if requester is leader; leader removed → `not_in_team`; pilot off blocks the route before any emit |
| approval decided | **nobody** — no `_notify` call in `decide_approval` (only 3 call sites exist: `:746,:809,:932`) | — | — | — | pinned by the draft; this is an observation, not a ruling |
| approval expired | nobody — `expire_stale_approvals` writes event+audit only (`collab.py:1348-1362`) | — | — | — | — |
| control requested / granted / revoked | no `notify.emit` call in `control.py`; control uses its own queue and events | — | — | — | — |
| mention | each valid mentioned user from `_valid_mentions` (`discussion.py:396-413`), excluding the author | mention | `mention:{cid}:{u}` | default | non-members silently dropped; session scope not pilot-gated (S1 pin) |
| lease expired | nobody — writes `control.expired` event+audit via system actor (`collab.py:388-389`) | — | — | — | — |

Kinds that notify nobody today: approval decided, approval expired, control requested/granted/revoked,
lease expired. Recipients computed from `run_participants` with no team-membership check at the call
site: the handoff/approval recipients (`collab.py:746,809,932`); the team check happens later inside
`notify._emit` (`notify.py:265-269`), which rejects with `not_in_team`.

Row count = **8 events × 7 rule columns**, one row per event. Real row-level deduplication was not
re-exercised here (the section1 0046 fixture in `test_notification_rules.py:158` already pins the
bounded dedup LRU); the draft pins dedupe-key determinism and the one-notification-per-offer rule.
