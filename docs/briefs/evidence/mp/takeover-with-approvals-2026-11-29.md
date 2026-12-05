# Takeover and approvals together — 2026-11-29 (U6)

Snapshot `e92fd5a6`. Draft `test_mp_takeover_with_approvals.py`: **10 passed** twice, zero warnings.
Uses the `ctl` fixture (real migration 0043, frozen clock, collab + control routes) and the real
request/decide/claim/complete/handoff routes. No production edit; no ruling.

Printed deciding code: `control.py:119-134` (`_grace` 60 s, `_takeable` needs `_connected is False`),
`:169-194` (`_swap_holder` demotes, promotes and calls `collab.cancel_handoffs` at `:193`),
`:374-412` (acquire: join first, takeover branch, `_record` `control.acquired` with
`takeover: holder_disconnected`), `:81-84` (`_record` = `collab._event` plus `collab._audit` in one
transaction); `collab.py:1170-1173` (`_require_executor`: requester OR current leader),
`:1112,1125-1133` (decide gate plus the leadership CAS — a redundant pair), `:1497-1566`
(`ensure_staged_approvals` reuses a live `executing` row).

## Table: scenario x result

| Scenario (lead holds, goes quiet, eng3 acquires at +61 s) | Result | File:line |
|-|-|-|
| pending approval filed by eng2 | still `pending`; old lead decide → 403 `NOT_LEADER`; eng3 decide → 200 `approved` | collab.py:1112,1125-1133 |
| approved, unclaimed | still `approved`; old lead claim → 403; eng2 (requester) claim → 200 `executing`; eng3 can also claim | collab.py:1170-1173 |
| executing, claimed by old lead | still `executing`; old lead complete → 403 `NOT_LEADER`; eng3 complete → 200 `completed` | collab.py:1170-1173 |
| executing, claimed by requester eng2 | eng2 completes after takeover → 200 (the requester half survives the lease loss); eng3 then gets 409 `NOT_EXECUTING` | collab.py:1170-1173 |
| old lead as requester, approved by eng2 after a handoff, claimed, then eng3 takes over from eng2 | old lead still completes as requester → 200 | collab.py:1170-1173; control.py:169-194 |
| pending handoff from lead to eng2 | state `cancelled`; accept → 404/409; eng3 is leader | control.py:193 |
| audit/event channel | one `control.acquired` audit row with `takeover=holder_disconnected`, no `approval.*` row for the takeover | control.py:81-84,406-408 |
| requester takes the lease themselves | self-approval still 403 `SELF_APPROVAL`; another engineer must decide | collab.py:1114-1119 |
| presence mode `off`, +899 s | 409 `LEASE_HELD`; no takeover path exists while the holder is "connected" | control.py:95-104,124-131 |
| presence mode `off`, +900 s (lease expiry) | 200, `takeover=false`, `control.expired` audited — this is the only non-admin release | control.py:120-134,374-412 |

The fixture has no `agent_events` table; the event half is pinned from `control.py:81-84`, and the
audit half from the rows in SQLite. A pending/executing **staging** approval during takeover was not
re-exercised here: batch 15 U1 pins that `ensure_staged_approvals` reuses the live `executing` row,
and the combination with a lease takeover is left as an open reviewer-run cell.

## Controls

`control.py` and `collab.py` backed up with cp. Each target `grep -c` = 1 (except
`collab.cancel_handoffs` = 2, so the `_swap_holder` context was used). Accepted controls, each seen
to FAIL and restored `cmp` IDENTICAL:

1. `_grace` +60 s (`control.py:121`): 9 of 10 tests failed.
2. `_takeable` `is True` (`control.py:131`): 9 failed.
3. `takeover` detail string → `"mutated"` (`control.py:407`): the audit-detail pin failed
   (`assert 'mutated' == 'holder_disconnected'`).
4. `cancel_handoffs` in `_swap_holder` → `pass` (`control.py:193`): handoff stayed `pending`.
5. `_require_executor` requester half removed (`collab.py:1172`): requester claim/complete became 403.

The `decide` gate at `collab.py:1112` is redundant with the leadership CAS at `:1125-1133`, matching
the reviewer's note about guards that survive mutation; it is not counted as a control.
