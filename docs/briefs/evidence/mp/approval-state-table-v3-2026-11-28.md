# Approval state machine v3 — 2026-11-28 (batch 13 R2)

Snapshot `0c5a064b`. v2 is kept unchanged; this file copies v2's 88 rows and replaces the 8
`participant leave` UNTESTED cells with the real-route tests from
`test_mp_approval_leave_lapse.py` (13 passed twice). All 8 states are reached through real
calls (request, decide, redirect, claim, complete, expiry sweep), never by writing the
state column. The fixture mounts `participation.router` next to the collab/control routers
and adds the `session_runs` table and `projects.workspace_id` column it needs.

UNTESTED cells remaining: **0** for `participant leave`. Two additional areas pinned:
- leader leaves: `LEADER_MUST_HAND_OFF` while the lease is live; the open handoff stays pending
  (`test_leader_leave_is_refused_and_open_handoffs_survive_pin`).
- lease lapse with a pending/approved/executing approval: the approval row is unchanged; the
  old leader is demoted; a new leader may decide, except that the requester cannot approve
  their own request (`SELF_APPROVAL`) until another leader takes over
  (`test_lease_lapse_*`, `test_after_lease_lapse_another_engineer_can_claim_leadership_and_decide`).

# Approval state machine (v2 base copied below) — 2026-11-28

Snapshot `0c5a064b`. v1 (`approval-state-table-2026-11-28.md`) is kept unchanged. What changed:

1. **The state set now comes from the schema.** `high_impact_state_chk` (`section1/migrations/0035_run_collaboration.sql:78-80`) allows exactly
   8 stored states: pending, approved, rejected, invalidated, expired, executing, completed, **failed**. v1 listed `amended*` (not stored: amend
   returns the row to `pending` with a new digest) and missed `failed`, which `complete_approval(ok=False)` writes (`collab.py:1210`).
   v2 = 8 stored states x 11 events = **88 cells = 88 rows**. The v1 `amended*` rows are not repeated; their facts are covered by the pending
   and approved rows plus the b9 digest tests.
2. **A v1 cell was wrong.** v1 said `expired x decide` = `409 EXPIRED`. That code is only returned for a lapsed PENDING row (`collab.py:1136-1151`
   flips it to `expired` and audits `approval.expired`). A row already stored as `expired` answers `409 NOT_PENDING / authz.denied`
   (test `test_decide_on_an_expired_row_is_not_pending`).
3. **States are reached through real calls** (decide, claim, complete, redirect, `expire_stale_approvals`), not by writing the column.
4. `V2` in a cell means `test_mp_approval_state_v2.py` (84 tests, `84 passed` twice). `apply` on a non-approved row calls `claim_approval` first
   (`api.py:1393`), so it shares the claim refusal; the apply route itself needs a staging root and answers `409 NO_STAGING` otherwise, so
   no direct apply test was written.

UNTESTED cells left: **8** (all `participant leave`: the leave route lives in `participation.py:157-185`, which touches only `run_participants`
and `run_handoffs`, so no effect on approvals is expected from the code, but it is not mounted in the collab fixture). Live-PG-only cells are
unchanged from v1 (see `live-pg-reviewer-runbook-2026-11-28.md`).

Questions for a person (not answered here): an `executing` row is never moved by the expiry sweep or by scope change (both tested), so if the
process dies between claim and complete the row stays `executing` until the requester or leader calls complete; is that intended?

| State | Event | Next state or refusal / audit / test id |
|-|-|-|
| pending | request | creates pending / approval.requested / test_approvals_carry_plain_sentence_and_grid_beside_technical |
| pending | amend | pending, new digest / approval.amended / test_amend_after_approval_voids_old_digest_for_claim (b9 draft) |
| pending | decide approve | approved / approval.approved / test_approval_flow_blocks_until_leader_approves_exact_digest |
| pending | decide deny | rejected / approval.rejected / test_collab_viewed_detail.py:80 (deny with signal) |
| pending | claim | 409 NOT_APPROVED / authz.denied / test_approval_flow_blocks_until_leader_approves_exact_digest |
| pending | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[pending-ok|not_ok] |
| pending | apply | 409 NOT_APPROVED / authz.denied / test_collab_denial_audit[apply_pending] |
| pending | expire sweep | expired / approval.expired / test_unanswered_approval_expires_stops_blocking_and_leaves_evidence |
| pending | _invalidate | invalidated / approval.invalidated / test_scope_change_invalidates_open_and_approved_requests |
| pending | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[pending] |
| pending | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| approved | request | n.a. — state not reachable for this event |
| approved | amend | pending + approval.invalidated / both rows / test_amending_an_approved_proposal_voids_the_approval |
| approved | decide approve | 409 NOT_PENDING / authz.denied / test_collab_denial_audit[decision_replay] |
| approved | decide deny | 409 NOT_PENDING / authz.denied / UNTESTED |
| approved | claim | executing / approval.claimed / test_approval_flow_blocks_until_leader_approves_exact_digest |
| approved | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[approved-ok|not_ok] |
| approved | apply | executing then completed / approval.claimed + approval.completed / test_p_d6_flag_on_critical_tier_claim_never_auto_executes (apply path) |
| approved | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[approved] |
| approved | _invalidate | invalidated / approval.invalidated / test_scope_change_invalidates_open_and_approved_requests |
| approved | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[approved] |
| approved | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| rejected | request | n.a. — state not reachable for this event |
| rejected | amend | 409 NOT_AMENDABLE / none / V2 test_amend_is_refused_outside_pending_and_approved[rejected] |
| rejected | decide approve | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[rejected-approve] |
| rejected | decide deny | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[rejected-deny] |
| rejected | claim | 409 NOT_APPROVED / authz.denied / V2 test_claim_is_refused_outside_approved_and_changes_nothing[rejected] |
| rejected | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[rejected-ok|not_ok] |
| rejected | apply | 409 NOT_APPROVED (apply calls claim first, api.py:1393) / authz.denied / V2 claim test above; apply route itself needs staging (NO_STAGING otherwise) |
| rejected | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[rejected] |
| rejected | _invalidate | unchanged / none / V2 test_scope_change_only_invalidates_pending_and_approved[rejected] |
| rejected | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[rejected] |
| rejected | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| expired | request | n.a. — state not reachable for this event |
| expired | amend | 409 NOT_AMENDABLE / none / V2 test_amend_is_refused_outside_pending_and_approved[expired] |
| expired | decide approve | 409 NOT_PENDING (stored `expired`; EXPIRED is only for a lapsed PENDING row) / authz.denied / V2 test_decide_on_an_expired_row_is_not_pending[approve] |
| expired | decide deny | 409 NOT_PENDING (stored `expired`; EXPIRED is only for a lapsed PENDING row) / authz.denied / V2 test_decide_on_an_expired_row_is_not_pending[deny] |
| expired | claim | 409 NOT_APPROVED / authz.denied / V2 test_claim_is_refused_outside_approved_and_changes_nothing[expired] |
| expired | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[expired-ok|not_ok] |
| expired | apply | 409 NOT_APPROVED (apply calls claim first, api.py:1393) / authz.denied / V2 claim test above; apply route itself needs staging (NO_STAGING otherwise) |
| expired | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[expired] |
| expired | _invalidate | unchanged / none / V2 test_scope_change_only_invalidates_pending_and_approved[expired] |
| expired | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[expired] |
| expired | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| invalidated | request | n.a. — state not reachable for this event |
| invalidated | amend | 409 NOT_AMENDABLE / none / V2 test_amend_is_refused_outside_pending_and_approved[invalidated] |
| invalidated | decide approve | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[invalidated-approve] |
| invalidated | decide deny | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[invalidated-deny] |
| invalidated | claim | 409 NOT_APPROVED / authz.denied / V2 test_claim_is_refused_outside_approved_and_changes_nothing[invalidated] |
| invalidated | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[invalidated-ok|not_ok] |
| invalidated | apply | 409 NOT_APPROVED (apply calls claim first, api.py:1393) / authz.denied / V2 claim test above; apply route itself needs staging (NO_STAGING otherwise) |
| invalidated | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[invalidated] |
| invalidated | _invalidate | unchanged / none / V2 test_scope_change_only_invalidates_pending_and_approved[invalidated] |
| invalidated | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[invalidated] |
| invalidated | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| executing | request | n.a. — state not reachable for this event |
| executing | amend | 409 NOT_AMENDABLE / none / V2 test_amend_is_refused_outside_pending_and_approved[executing] |
| executing | decide approve | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[executing-approve] |
| executing | decide deny | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[executing-deny] |
| executing | claim | 409 NOT_APPROVED / authz.denied / V2 test_claim_is_refused_outside_approved_and_changes_nothing[executing] |
| executing | complete | completed (ok) or failed (not ok) / approval.completed / V2 test_complete_with_ok_false_stores_failed_and_the_outcome + test_approval_lifecycle_records_before_after_and_emits_events |
| executing | apply | 409 NOT_APPROVED (apply calls claim first, api.py:1393) / authz.denied / V2 claim test above; apply route itself needs staging (NO_STAGING otherwise) |
| executing | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[executing] |
| executing | _invalidate | unchanged / none / V2 test_scope_change_only_invalidates_pending_and_approved[executing] |
| executing | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[executing] |
| executing | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| completed | request | n.a. — state not reachable for this event |
| completed | amend | 409 NOT_AMENDABLE / none / V2 test_amend_is_refused_outside_pending_and_approved[completed] |
| completed | decide approve | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[completed-approve] |
| completed | decide deny | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[completed-deny] |
| completed | claim | 409 NOT_APPROVED / authz.denied / V2 test_claim_is_refused_outside_approved_and_changes_nothing[completed] |
| completed | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[completed-ok|not_ok] |
| completed | apply | 409 NOT_APPROVED (apply calls claim first, api.py:1393) / authz.denied / V2 claim test above; apply route itself needs staging (NO_STAGING otherwise) |
| completed | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[completed] |
| completed | _invalidate | unchanged / none / V2 test_scope_change_only_invalidates_pending_and_approved[completed] |
| completed | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[completed] |
| completed | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
| failed | request | n.a. — state not reachable for this event |
| failed | amend | 409 NOT_AMENDABLE / none / V2 test_amend_is_refused_outside_pending_and_approved[failed] |
| failed | decide approve | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[failed-approve] |
| failed | decide deny | 409 NOT_PENDING / authz.denied / V2 test_decide_is_refused_outside_pending_and_changes_nothing[failed-deny] |
| failed | claim | 409 NOT_APPROVED / authz.denied / V2 test_claim_is_refused_outside_approved_and_changes_nothing[failed] |
| failed | complete | 409 NOT_EXECUTING / authz.denied / V2 test_complete_is_refused_outside_executing[failed-ok|not_ok] |
| failed | apply | 409 NOT_APPROVED (apply calls claim first, api.py:1393) / authz.denied / V2 claim test above; apply route itself needs staging (NO_STAGING otherwise) |
| failed | expire sweep | unchanged (sweep is pending-only) / none / V2 test_expire_sweep_only_moves_pending_rows[failed] |
| failed | _invalidate | unchanged / none / V2 test_scope_change_only_invalidates_pending_and_approved[failed] |
| failed | leader change | unchanged / none / V2 test_a_leader_handoff_never_changes_an_approval_state[failed] |
| failed | participant leave | unchanged / none / V3 test_requester_leave_does_not_change_any_approval_state_pin |
