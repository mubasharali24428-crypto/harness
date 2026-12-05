# Leader-lease state-transition table — 2026-11-28 (M3)

Snapshot `0c5a064b`. Sources read: `collab.py` `claim_leader` (537), `expire_lease_if_due`
(360), `sweep_expired_leases` (393), `redirect` (615), `request_handoff` (702),
`decide_handoff` (755), `cancel_handoffs` (350), `lease_ttl` (308), `set_lease` (333),
`_require_leader` (475); `participation.py` `leave` (157); `control.py` release (211).

Legend: `tested` = named existing SQLite test; `live-PG-only` = named test in a
`*_live_pg.py` file that skips without `HARNESS_TEST_PG` (skipped here, NEEDS-REVIEWER-RUN);
`UNTESTED` = no test found; `DRAFT` = covered by
`docs/briefs/evidence/mp/test_mp_lease_gaps.py` (7 passed in the snapshot).

| # | State | Event | Expected next state | Audit / event row | Mark | Test id |
|-|-|-|-|-|-|-|
| 1 | no leader, no lease | claim_leader (engineer) | leader + LIVE lease (ttl 900) | leader.assigned | tested | test_single_leader_and_roster |
| 2 | no leader, no lease | expire_lease_if_due | unchanged, returns None | none | DRAFT | test_expire_lease_if_due_on_leaderless_run_is_a_noop |
| 3 | no leader, no lease | sweep_expired_leases | unchanged, returns 0 | none | UNTESTED | NONE |
| 4 | no leader, no lease | request_handoff | unchanged | authz.denied | tested | test_handoff_nonleader (test_collab_denial_audit.py) |
| 5 | no leader, no lease | redirect scope_change | unchanged | authz.denied | tested | test_scope_change_needs_reason_and_leader |
| 6 | no leader, no lease | redirect guidance | no queue, direct event | redirect.recorded | tested | test_holder_guidance_and_leaderless_guidance_stay_direct |
| 7 | LIVE lease | claim_leader by holder | unchanged, 409 LEADER_EXISTS | none | tested | test_single_leader_and_roster |
| 8 | LIVE lease | claim_leader by other engineer | unchanged, 409 LEADER_EXISTS | none | tested | test_collab_denial_audit.py:leader_exists |
| 9 | LIVE lease | claim_leader by admin | LIVE lease, new holder | leader.takeover | tested | test_claim_handoff_and_takeover_paths_create_and_move_the_lease |
| 10 | LIVE lease | expire_lease_if_due before ttl | unchanged, returns None | none | tested | test_lease_expiry_vacates_the_leader_and_leader_paths_respect_it (at 899 s) |
| 11 | LIVE lease | expire_lease_if_due at/after ttl | no lease, holder demoted | control.expired | DRAFT + tested | test_expire_lease_if_due_demotes_drops_handoff_and_audits_once; test_lease_expiry_vacates... |
| 12 | LIVE lease | redirect scope_change | LIVE, approvals invalidated | redirect.scope_changed | tested | test_lease_expiry_vacates... (at 899 s) |
| 13 | LIVE lease | request_handoff | LIVE + PENDING handoff | handoff.requested | tested | test_handoff_ownership_transfers_only_on_accept |
| 14 | LIVE lease | leader uses participation/leave | unchanged, 409 LEADER_MUST_HAND_OFF | none | tested | test_leader_cannot_leave_or_observe |
| 15 | LIVE lease | control.release | no lease, no leader | control.released | tested | test_release_frees_control_and_the_queue_head_goes_first |
| 16 | LIVE lease | renewal past original expiry | LIVE, version+1 | control.renewed | tested | test_renew_extends_only_for_the_live_holder |
| 17 | LIVE lease | explicit/acquire ttl 5 or 99999 | unchanged, 422 | none | tested | test_ttl_is_bounded |
| 18 | LIVE lease | lease_ttl env 0 / negative | LIVE, floor 30 s | none | DRAFT | test_lease_ttl_env_zero_or_negative_floors_at_30s |
| 19 | LIVE lease | lease_ttl explicit 0 / explicit value | env default / clamped | none | DRAFT | test_lease_ttl_explicit_zero_falls_back_to_env; test_lease_ttl_explicit_value_is_clamped |
| 20 | EXPIRED lease (row present) | expire_lease_if_due | no lease, demote, cancel pending handoff | control.expired | DRAFT + tested | test_expire_lease_if_due_demotes...; test_expiry_cancels_a_pending_handoff |
| 21 | EXPIRED lease (row present) | sweep_expired_leases | no lease, returns 1 | control.expired | DRAFT | test_sweep_expired_leases_releases_only_due_runs |
| 22 | EXPIRED lease (row present) | redirect scope_change / decision / handoff | unchanged, 403 NOT_LEADER | authz.denied | tested | test_lease_expiry_vacates_the_leader_and_leader_paths_respect_it |
| 23 | EXPIRED lease (row present) | claim_approval by expired holder | unchanged, refusal | authz.denied | tested | test_an_expired_holder_cannot_claim_or_decide_approvals |
| 24 | PENDING handoff | decide_handoff(accept) | LIVE lease, new holder | handoff.accepted | tested | test_claim_handoff_and_takeover_paths_create_and_move_the_lease |
| 25 | PENDING handoff | decide_handoff(reject) | LIVE lease, old holder | handoff.rejected | tested | test_handoff_ownership_transfers_only_on_accept |
| 26 | PENDING handoff | expire_lease_if_due | no lease, handoff cancelled | control.expired | tested | test_expiry_cancels_a_pending_handoff |
| 27 | PENDING handoff | second request_handoff | unchanged, 409 HANDOFF_PENDING | none | tested | test_handoff_ownership_transfers_only_on_accept |
| 28 | PENDING handoff | claim_leader by admin | LIVE lease, handoff rejected | leader.takeover | UNTESTED | NONE |
| 29 | PENDING handoff | decide_handoff vs another decision | 409 HANDOFF_DECIDED, one winner | handoff.* once | live-PG-only | test_handoff_decided_when_another_decision_commits_first |
| 30 | PENDING handoff | proposer demoted during accept | 409 LEADER_CHANGED, no new holder | none | live-PG-only | test_leader_changed_when_the_proposer_is_demoted_during_accept |
| 31 | LIVE lease | many leaders claim at once | exactly one lease/holder | leader.assigned once | live-PG-only | test_many_leaders_racing_yield_exactly_one |
| 32 | LIVE lease | concurrent approve + reject | one decision wins | approval.* once | live-PG-only | test_concurrent_approve_and_reject_have_one_winner |
| 33 | any | restart with pending approval + guidance cursor | state survives | audit chain intact | live-PG-only | test_pending_approval_and_guidance_cursor_survive_restart |
| 34 | any | audit hash chain under concurrency | one valid chain | audit.* | live-PG-only | test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency |
| 35 | any | retention purge on real Postgres | rows purged | retention.* | live-PG-only | test_retention_purge_runs_on_real_postgres |
| 36 | LIVE lease | leader leaves roster | blocked, 409 LEADER_MUST_HAND_OFF | none | tested | test_leader_cannot_leave_or_observe |
| 37 | LIVE lease | non-leader leaves | lease unchanged | participant.left | tested | test_leave_deletes_row_presence_and_pending_handoff_then_rejoin_restores |
| 38 | LIVE lease | leader's team removed | no lease-specific handler in collab.py; run becomes 404 via ownership guard | none | UNTESTED | NONE (section1 team-removal path; NEEDS-REVIEWER-RUN) |

## Hand-back sentence

**7 cells are live-PG-only** (all skip here without `HARNESS_TEST_PG`; they need a reviewer run on
Postgres): `test_handoff_decided_when_another_decision_commits_first`,
`test_leader_changed_when_the_proposer_is_demoted_during_accept`,
`test_many_leaders_racing_yield_exactly_one`, `test_concurrent_approve_and_reject_have_one_winner`,
`test_pending_approval_and_guidance_cursor_survive_restart`,
`test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency`,
`test_retention_purge_runs_on_real_postgres`.
Three UNTESTED cells remain: sweep on a leaderless run (#3), admin takeover while a handoff is
pending (#28), and leader's team removed (#38, outside this section).
