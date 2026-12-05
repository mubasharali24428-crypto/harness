# Approval state machine — 2026-11-28 (P2)

Snapshot `0c5a064b`. Built from `collab.py` request_approval (888), amend_approval (1046),
decide_approval (1101), claim_approval (1176), complete_approval (1207), expire_stale_approvals
(1337), `_invalidate` (819) and the apply route (api.py:1378). Cell = next state or refusal code /
audit row / existing test id, or UNTESTED. `amended*` is not a stored state: amend returns the row
to `pending` with a new digest, and the list view marks `amendedAfterApproval`.

Cell count = **88** (8 states x 11 events); the table below has **88** data rows.

Live-PG-only cells for the reviewer (skip here without `HARNESS_TEST_PG`, see
`docs/briefs/evidence/mp/live-pg-reviewer-runbook-2026-11-28.md`):
`test_concurrent_approve_and_reject_have_one_winner` (decide approve vs decide deny, one winner),
`test_pending_approval_and_guidance_cursor_survive_restart` (pending state across restart),
`test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency` (approval audit chain).
These cover the `decide approve` / `decide deny` race cells that SQLite cannot interleave.

| State | Event | Next state or refusal / audit / test id |
|-|-|-|
| pending | request | creates pending / approval.requested / test_approvals_carry_plain_sentence_and_grid_beside_technical |
| pending | amend | pending, new digest / approval.amended / test_amend_after_approval_voids_old_digest_for_claim (b9 draft) |
| pending | decide approve | approved / approval.approved / test_approval_flow_blocks_until_leader_approves_exact_digest |
| pending | decide deny | rejected / approval.rejected / test_collab_viewed_detail.py:80 (deny with signal) |
| pending | claim | 409 NOT_APPROVED / authz.denied / test_approval_flow_blocks_until_leader_approves_exact_digest |
| pending | complete | 409 NOT_EXECUTING / authz.denied / test_collab_denial_audit[complete_pending] |
| pending | apply | 409 NOT_APPROVED / authz.denied / test_collab_denial_audit[apply_pending] |
| pending | expire sweep | expired / approval.expired / test_unanswered_approval_expires_stops_blocking_and_leaves_evidence |
| pending | _invalidate | invalidated / approval.invalidated / test_scope_change_invalidates_open_and_approved_requests |
| pending | leader change | still pending; new leader decides / authz.denied for old leader / test_a_leader_demoted_mid_request_cannot_decide |
| pending | participant leave | unchanged / none / NEW test_requester_leaving_does_not_change_the_approval |
| approved | request | n.a. — state not reachable for this event |
| approved | amend | pending + approval.invalidated / both rows / test_amending_an_approved_proposal_voids_the_approval |
| approved | decide approve | 409 NOT_PENDING / authz.denied / test_collab_denial_audit[decision_replay] |
| approved | decide deny | 409 NOT_PENDING / authz.denied / UNTESTED |
| approved | claim | executing / approval.claimed / test_approval_flow_blocks_until_leader_approves_exact_digest |
| approved | complete | 409 NOT_EXECUTING / authz.denied / UNTESTED |
| approved | apply | executing then completed / approval.claimed + approval.completed / test_p_d6_flag_on_critical_tier_claim_never_auto_executes (apply path) |
| approved | expire sweep | unchanged (sweep is pending-only) / none / NEW test_expire_sweep_leaves_an_approved_row_untouched |
| approved | _invalidate | invalidated / approval.invalidated / test_scope_change_invalidates_open_and_approved_requests |
| approved | leader change | still approved; requester can claim / none / NEW test_leader_change_after_approval_does_not_invalidate_the_digest |
| approved | participant leave | unchanged / none / UNTESTED |
| rejected | request | n.a. — state not reachable for this event |
| rejected | amend | 409 NOT_AMENDABLE / none / NEW test_amend_after_rejection_is_refused |
| rejected | decide approve | 409 NOT_PENDING / authz.denied / UNTESTED |
| rejected | decide deny | 409 NOT_PENDING / authz.denied / UNTESTED |
| rejected | claim | 409 NOT_APPROVED / authz.denied / UNTESTED |
| rejected | complete | 409 NOT_EXECUTING / authz.denied / UNTESTED |
| rejected | apply | 409 NOT_APPROVED / authz.denied / UNTESTED |
| rejected | expire sweep | unchanged / none / UNTESTED |
| rejected | _invalidate | unchanged (only pending/approved) / none / UNTESTED |
| rejected | leader change | unchanged / none / UNTESTED |
| rejected | participant leave | unchanged / none / UNTESTED |
| expired | request | n.a. — state not reachable for this event |
| expired | amend | 409 NOT_AMENDABLE / none / test_collab_denial_audit[amend_terminal] (terminal state variant) |
| expired | decide approve | 409 EXPIRED / approval.expired / test_collab_denial_audit[decision_expired] |
| expired | decide deny | 409 EXPIRED / approval.expired / UNTESTED |
| expired | claim | 409 NOT_APPROVED / authz.denied / test_collab_denial_audit[claim_expired] |
| expired | complete | 409 NOT_EXECUTING / authz.denied / UNTESTED |
| expired | apply | 409 NOT_APPROVED / authz.denied / UNTESTED |
| expired | expire sweep | unchanged / none / UNTESTED |
| expired | _invalidate | unchanged / none / UNTESTED |
| expired | leader change | unchanged / none / UNTESTED |
| expired | participant leave | unchanged / none / UNTESTED |
| executing | request | n.a. — state not reachable for this event |
| executing | amend | 409 NOT_AMENDABLE / none / test_collab_denial_audit[amend_terminal] |
| executing | decide approve | 409 NOT_PENDING / authz.denied / UNTESTED |
| executing | decide deny | 409 NOT_PENDING / authz.denied / UNTESTED |
| executing | claim | 409 NOT_APPROVED / authz.denied / NEW test_second_claim_is_refused_with_not_approved |
| executing | complete | completed or failed / approval.completed / test_approval_lifecycle_records_before_after_and_emits_events |
| executing | apply | 409 NOT_APPROVED / authz.denied / UNTESTED |
| executing | expire sweep | unchanged / none / UNTESTED |
| executing | _invalidate | unchanged / none / NEW test_invalidate_leaves_an_executing_row_untouched |
| executing | leader change | executor check allows requester or current leader / none / UNTESTED |
| executing | participant leave | unchanged / none / UNTESTED |
| completed | request | n.a. — state not reachable for this event |
| completed | amend | 409 NOT_AMENDABLE / none / test_collab_denial_audit[amend_terminal] |
| completed | decide approve | 409 NOT_PENDING / authz.denied / UNTESTED |
| completed | decide deny | 409 NOT_PENDING / authz.denied / UNTESTED |
| completed | claim | 409 NOT_APPROVED / authz.denied / UNTESTED |
| completed | complete | 409 NOT_EXECUTING / authz.denied / NEW test_complete_after_completed_is_not_executing |
| completed | apply | 409 NOT_APPROVED / authz.denied / UNTESTED |
| completed | expire sweep | unchanged / none / UNTESTED |
| completed | _invalidate | unchanged / none / UNTESTED |
| completed | leader change | unchanged / none / UNTESTED |
| completed | participant leave | unchanged / none / UNTESTED |
| invalidated | request | n.a. — state not reachable for this event |
| invalidated | amend | 409 NOT_AMENDABLE / none / UNTESTED |
| invalidated | decide approve | 409 NOT_PENDING / authz.denied / NEW test_decide_on_invalidated_approval_is_not_pending |
| invalidated | decide deny | 409 NOT_PENDING / authz.denied / UNTESTED |
| invalidated | claim | 409 NOT_APPROVED / authz.denied / UNTESTED |
| invalidated | complete | 409 NOT_EXECUTING / authz.denied / UNTESTED |
| invalidated | apply | 409 NOT_APPROVED / authz.denied / UNTESTED |
| invalidated | expire sweep | unchanged / none / UNTESTED |
| invalidated | _invalidate | unchanged / none / UNTESTED |
| invalidated | leader change | unchanged / none / UNTESTED |
| invalidated | participant leave | unchanged / none / UNTESTED |
| amended* | request | n.a. — state not reachable for this event |
| amended* | amend | pending with new digest (repeat amend allowed) / approval.amended / test_listing_flags_a_proposal_changed_after_it_was_approved |
| amended* | decide approve | approved against the NEW digest only / approval.approved / test_amend_after_approval_voids_old_digest_for_claim (b9 draft) |
| amended* | decide deny | rejected / approval.rejected / UNTESTED |
| amended* | claim | 409 NOT_APPROVED with old digest, 200 only after a fresh decision / authz.denied / test_amend_after_approval_voids_old_digest_for_claim (b9 draft) |
| amended* | complete | 409 NOT_EXECUTING / authz.denied / UNTESTED |
| amended* | apply | 409 NOT_APPROVED with old digest / authz.denied / test_amend_after_approval_voids_old_digest_for_apply (b9 draft) |
| amended* | expire sweep | expired if newly set TTL lapses / approval.expired / UNTESTED |
| amended* | _invalidate | invalidated / approval.invalidated / UNTESTED |
| amended* | leader change | unchanged / none / UNTESTED |
| amended* | participant leave | unchanged / none / UNTESTED |
