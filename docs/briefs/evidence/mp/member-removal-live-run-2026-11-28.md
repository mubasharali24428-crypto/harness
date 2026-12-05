# A member is soft-removed while a run is live — 2026-11-28 (batch 12 Q3)

Snapshot `0c5a064b`. Draft tests: `test_mp_member_removal_live_run.py` (12 tests, `12 passed` twice, 4 negative controls). They use the real
`memberships.soft_remove_seats` (`section1/src/harness_identity/memberships.py:37-52`) on the control-lease fixture (`test_control.py` `ctl`,
real migration 0043, frozen clock). The principal is overridden for the people who stay, so the tests say nothing about the removed
person's own token; that is covered by the existing section1 tests cited in row 9. **Pins current behaviour. No ruling, no fix.**

What removal does: `team_members.user_id` becomes NULL, `removed_at` is set, the old id is kept in `removed_user_id`
(`memberships.py:46-51`, `section1/migrations/0082_team_member_soft_remove.sql:6-11`). It does not touch `run_participants`,
`control_leases`, `run_handoffs`, `high_impact_approvals` or `presence_records` (test `test_soft_remove_nulls_the_seat_and_nothing_else`).

| # | Scenario (after the removal) | Response | Rows changed | Audit row | Evidence |
|-|-|-|-|-|-|
| 1 | Removed user is the leader; another participant reads the roster | 200, `leader` is still the removed user | none | none | `collab.py:506-534`; test `..._still_listed_as_leader_until_the_lease_lapses` |
| 2 | Another participant claims leadership while the lease is live | 409 `LEADER_EXISTS` | none | `authz.denied` | `collab.py:537-613`; same test |
| 3 | Another participant sends a `scope_change` redirect / plain guidance | 403 `NOT_LEADER` / 200 | guidance row only | `authz.denied` for the 403 | same test |
| 4 | A pending approval needs a decision from someone else, 899 s after removal | 403 `NOT_LEADER` | none | `authz.denied` | `collab.py:1101-1170`; test `..._blocks_decisions_for_the_whole_lease_ttl_...` |
| 5 | The lease lapses (default 900 s; env `HARNESS_CONTROL_LEASE_SECONDS`, clamped 30..3600, `collab.py:308-309`); anyone reads the roster | 200, `leader` null; then a claim by another participant is 200 and they can decide | lease deleted, old leader demoted to participant, pending handoffs cancelled | `control.expired` (system actor) | `collab.py:360-390`; same test. Only `POST .../control/renew` extends a lease (`control.py:1081`, `:420`), and the removed person cannot call it. |
| 6 | The removed leader had a pending handoff offered | handoff `cancelled` when the lease lapses | `run_handoffs.state` | `control.expired` | test `..._pending_handoff_is_cancelled_when_the_lease_lapses` |
| 7 | A pending handoff is addressed TO the removed person | A second handoff by the leader is 409 `HANDOFF_PENDING`; the leader cannot reject it (403, only the recipient decides) | none until the leader's lease lapses (then `cancelled`) | `authz.denied` | `collab.py:702-752`, `755-817`; test `..._blocks_new_handoffs_until_the_lease_lapses` |
| 8 | A NEW handoff to the removed person | 422 `BAD_RECIPIENT` (the `team_members` lookup by user id finds nothing) | none | `authz.denied` | `collab.py:710-720`; test `..._cannot_be_started_after_removal_...` |
| 9 | A pending approval whose requester was removed | still `pending`; the leader can approve, claim and complete it; `requester_user_id` keeps the old id | normal lifecycle rows | normal | test `..._pending_approval_of_a_removed_requester_...` |
| 10 | The removed person's roster row | stays on the roster with the old role and counts toward the participant cap | none | none | tests `..._stays_on_the_roster_...`, `..._counts_against_capacity`; `participation.py:45-63` |
| 11 | The removed person's presence rows | not deleted by removal (only account erasure deletes them, `erasure.py:35`) | none | none | test `..._presence_rows_are_not_deleted_by_removal` |
| 12 | The same user id is seated again (new `team_members` row) | API access works again; the old `run_participants` role comes back; a removed leader inside the TTL is leader again with no claim | none | none | tests `..._seated_again_...` (2) |

Their own sessions and sockets (not re-tested here, existing tests run in `section1`): the removal route deletes the person's auth sessions
(`section1/tests/test_member_soft_remove.py:31-66`, `5 passed` when run in the pinned snapshot); `get_principal` answers 401 when no
`team_members` row matches the session (`section1/src/harness_identity/auth.py:119-130`); an open collab socket is re-checked every
15 s and closed (`eventbus.py:937-957`, `section1/tests/test_realtime.py:302`).

## Questions for a person (questions only)
1. Should a removed leader's lease be released at removal instead of waiting up to 15 minutes (rows 1-5)?
2. Should a handoff offered to a removed person be cancelled at removal, since the leader cannot withdraw it (row 7)?
3. Should re-seating inside the lease window hand leadership back without a claim and without an audit row (row 12)?
4. Should removed people keep counting toward the participant cap (row 10)?
5. Is it intended that a removed person's roster row still shows their user id and old role (rows 1, 10)?
