# Control takeover boundaries — 2026-11-29 (T5)

Snapshot `e92fd5a6`. Draft `test_mp_control_takeover.py` (ctl fixture, frozen clock, real 0043 tables): **12 passed** twice, zero warnings. File:line printed: `control.py:119-134` (`_grace` default 60, `_takeable`), `:105-116` (`_connected`: mode off → None, presence query `expires_at > now`), `:380-412` (acquire: join first, then takeover branch and `control.acquired` with `takeover: holder_disconnected`).

| Condition | Result | Evidence |
|-|-|-|
| 59 s since renewal, no presence | 409 LEASE_HELD | control.py:121-124,133-136 |
| 60 s since renewal, no presence | 200, takeover=true | same |
| 61 s since renewal, no presence | 200, takeover=true | same |
| 61 s, live `online` presence row | 409 LEASE_HELD | control.py:107-115 |
| 61 s, live `idle` presence row | 409 | same (state is not checked, only expiry) |
| 61 s, expired presence row | 200 | same |
| 61 s, team mode `off` | 409 — `_connected` returns None, and `_takeable` requires `is False` | control.py:100-104,133 |
| 61 s, team mode `limited`, no presence row | 200 | same |
| 61 s, team mode `full`, no presence row | 200 | same |
| takeover audit | `control.acquired` detail has `takeover = holder_disconnected` | control.py:405-408 |
| viewer tries takeover | 403 ROLE_DENIED | api.py:1129-1130 writer gate |
| non-participant engineer | 200 and auto-joined by `collab.join` | control.py:380 |

A takeover while the holder has a pending/executing approval was NOT re-exercised here; the
existing batch 13 pins cover the approval-state side, and the reviewer listed it as an open cell.
Five code mutations were each uniqueness-checked and confirmed to fail: `_grace +60`, presence
query inverted, `_connected is True`, takeover branch disabled, audit detail removed; all
restores cmp IDENTICAL.

## Open questions for a person (questions only)

1. Should presence mode `off` disable takeover, or is a working holder with no rows intended to be takeable after 60 s?
2. Should a takeover void or reassign the outgoing holder's pending and executing approvals?
3. Is 60 seconds the right grace for a client whose heartbeat is 30 seconds?
