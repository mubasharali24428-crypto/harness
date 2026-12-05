# Real notification rows — 2026-11-29 (T3)

Snapshot `e92fd5a6`. Draft `test_mp_notify_rows.py` (section1 venv, real section4 emitter on the real 0046 SQLite fixture): **8 passed** twice. Only the emitter's outside world (temp DB/clock) is doubled; `notify.py` is not patched. File:line printed: `notify.py:228-258` (`emit`), `:261-279` (`_emit` team check), `:292-321` (mute, group key, dedupe insert, count increment, email state, inbox insert); `collab.py:198-213` (`_notify` self/None no-op).

| Event | inbox row | collab event | audit | UI poll / history |
|-|-|-|-|-|
| approval requested | yes, urgent, `approval:{aid}` dedupe (`collab.py:932`) | `approval.requested` (`collab.py:928-930`) | `approval.requested` (`collab.py:928-930`) | re-read on poll/wake |
| approval decided | **no** (no `_notify` call in `decide_approval`) | `approval.approved`/`rejected` (`collab.py:1156-1165`) | same | decision appears in history |
| approval expired | **no** | `approval.expired` (`collab.py:1357-1360`) | `approval.expired` | history shows it |
| handoff offered / decided | yes to recipient / proposer (`collab.py:746,809`) | `handoff.requested|accepted|rejected` | same | history |
| control requested/granted/revoked | **no** | control queue + `control.*` events (`control.py:343-354`) | `control.*` | control view poll |
| lease expired | **no** | `control.expired` (`collab.py:388-389`) | `control.expired` | roster/presence poll |
| mention | yes to each valid user (`discussion.py:232-253`) | `comment.created`/`edited` ids only | `comment.created`/`edited` | comment poll |

Row-level pins: same `approval:`/`handoff:` dedupe key twice → one row with `count=1` and a refreshed `updated_at`; two mentions of the same comment → one row; an urgent approval and a normal approval with the same source are **separate** rows because the urgent marker is part of `group_key` (`notify.py:293-294`); a kind mute suppresses the row entirely; a soft-removed seat and a stranger both get `rejected/not_in_team` (`notify.py:265-269`) while the originating approval is still created (the caller's savepoint isolates emit).

## Open questions for a person (questions only)

1. Should the requester be told in their inbox when a leader decides or lets their approval expire?
2. Should control and lease events have an inbox channel, or is the control view enough?
3. Is grouping an urgent approval with a normal one by source id ever intended?
