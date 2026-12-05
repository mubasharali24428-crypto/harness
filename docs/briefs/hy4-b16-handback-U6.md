# hy4 batch 16 hand-back — U6 (takeover with approvals)

## Assumptions
Snapshot e92fd5a6; ctl fixture, real request/decide/claim/complete/handoff routes, no presence rows so takeover starts at +60 s. No production edit; no ruling.
Plan: 1. run prior 8-test draft -> verify: passes; 2. add requester-completion and late-race cells -> verify: 10 passed twice; 3. five controls -> verify: FAIL + cmp; 4. table -> verify: file:line.

## Status / duration
DONE. 2026-11-29 ~10:21–10:24 PKT (~00:03).

## Files
- `docs/briefs/evidence/mp/test_mp_takeover_with_approvals.py` (10 passed twice).
- `docs/briefs/evidence/mp/takeover-with-approvals-2026-11-29.md` (scenario table).

## Counts as printed
`8 passed` for the prior draft; `10 passed in 3.39s` after additions; second run `10 passed in 2.61s`, zero warnings.

Pinned: pending approval survives with only the new leader able to decide; approved-unclaimed can be claimed by requester or new leader, not the old leader; executing row can be completed only by requester or new leader; the old leader who is the requester keeps that right after a later takeover; pending handoff is cancelled by the takeover (control.py:193); one control.acquired audit row with takeover=holder_disconnected and no approval row (control.py:81-84,406-408); self-approval still 403 when the requester takes the lease; with presence off no takeover at +899 s (409 LEASE_HELD) and the lease frees only at +900 s (200, takeover=false, control.expired).

## Negative-control evidence
control.py/collab.py cp-backed. uniqueness: grace=1, connected-is-False=1, takeover detail=1, cancel_handoffs context=1, require_executor=1.
1. `_grace` +60 -> 9 of 10 FAIL.
2. `_takeable` is True -> 9 FAIL.
3. takeover detail string -> mutated -> `assert 'mutated' == 'holder_disconnected'`.
4. cancel_handoffs in _swap_holder -> pass -> handoff stayed pending.
5. `_require_executor` requester half removed -> requester claim/complete 403.
A first attempt at control 3 (disabling `if takeover:`) failed the same test but with an unrelated SQLite error; it was replaced by the string mutation, which gives a clean assertion. All restores: `cmp IDENTICAL`. The decide gate at collab.py:1112 is redundant with the CAS at :1125-1133 (reviewer's note) and was not counted.

## Least sure of
No agent_events table exists in the ctl fixture, so the event half is pinned from control.py:81-84 rather than an event row; staging approvals combined with a lease takeover remain a reviewer-run cell.
