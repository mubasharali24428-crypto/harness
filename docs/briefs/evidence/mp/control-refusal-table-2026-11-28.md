# Control and intent refusal table — 2026-11-28 (R1)

Snapshot `0c5a064b`. Routes enumerated with `app.openapi()["paths"]` after including
`api.router` and `control.router` (not `app.routes`); printed list: 12 routes (GET control,
request, acquire, renew, release, transfer, revoke, decide, GET intent, PUT intent,
conflicts, resolve). Source lines printed before citing: `control.py:996-997` (guards),
`:1057-1059` (`_mutating` with pilot gate), `:1062-1147` (all route handlers),
`test_control.py:869-901` (existing refusal tests). Pins in
`test_mp_control_refusals.py` (16 passed twice).

| Route | Refusal | HTTP/code | audited? | Existing test or NONE |
|-|-|-|-|-|
| GET /control | cross-team / unknown run | 404 NOT_FOUND | yes | test_every_control_route_is_pinned_and_foreign_or_unknown_runs_are_404 |
| GET /control | viewer read | 200 (allowed) | n.a. | test_viewers_cannot_use_write_routes_and_the_pilot_gate_applies |
| GET /control | pilot off | 404 PILOT_NOT_ENABLED | no | same test; NEW pin test_pilot_off_refusal_on_every_control_route_pin[view] |
| GET /control | expired lease | 200 (view still works) | n.a. | test_lease_expiry_vacates_the_leader_and_leader_paths_respect_it; NEW test_expired_holder_view_and_renew_refusal_pin |
| POST /control/request | cross-team / unknown | 404 NOT_FOUND | yes | test_every_control_route_... |
| POST /control/request | viewer write | 403 ROLE_DENIED | yes | test_viewers_cannot_use_write_routes... |
| POST /control/request | pilot off | 404 PILOT_NOT_ENABLED | no | NEW pin [...request] |
| POST /control/request | non-participant | NONE | NONE | NONE |
| POST /control/acquire | cross-team / unknown | 404 NOT_FOUND | yes | test_every_control_route_... |
| POST /control/acquire | viewer write | 403 ROLE_DENIED | yes | test_viewers_cannot_use_write_routes...; test_request_when_free_points_at_acquire_and_viewers_cannot_hold |
| POST /control/acquire | lease held | 409 LEASE_HELD | yes (authz.denied) | test_second_acquire_is_refused_and_request_queues_fifo_idempotently; NEW test_second_acquire_leaves_one_denial_audit_row_pin |
| POST /control/acquire | pilot off | 404 PILOT_NOT_ENABLED | no | NEW pin [...acquire] |
| POST /control/acquire | non-participant | 200 (allowed) | n.a. | NEW test_non_participant_can_acquire_and_then_decide_pin |
| POST /control/renew | non-holder | 403 NOT_LEADER | yes | test_renew_extends_only_for_the_live_holder; NEW test_non_holder_renew_and_release_leave_one_denial_audit_row_pin |
| POST /control/renew | expired lease | 403 NOT_LEADER | yes | NEW test_expired_holder_view_and_renew_refusal_pin |
| POST /control/renew | cross-team / viewer / pilot off | 404 / 403 / 404 | yes / yes / no | existing three tests; NEW pin [...renew] |
| POST /control/release | non-holder | 403 NOT_LEADER | yes | NEW test_non_holder_renew_and_release_leave_one_denial_audit_row_pin |
| POST /control/release | cross-team / viewer / pilot off | 404 / 403 / 404 | yes / yes / no | existing three tests; NEW pin [...release] |
| POST /control/transfer | cross-team / viewer / pilot off | 404 / 403 / 404 | yes / yes / no | existing three tests; NEW pin [...transfer] |
| POST /control/transfer | non-holder | 409 / 403 | yes | test_transfer_is_immediate_and_atomic |
| POST /control/revoke | non-admin | 403 ROLE_DENIED | yes | test_revoke_is_admin_only_needs_a_reason_and_frees_control |
| POST /control/revoke | cross-team / viewer / pilot off | 404 / 403 / 404 | yes / yes / no | existing three tests; NEW pin [...revoke] |
| POST /control/decide | non-holder | 403 NOT_LEADER | yes | test_holder_grants_declines_and_requester_cancels; NEW pin [...decide] |
| POST /control/decide | cross-team / viewer / pilot off | 404 / 403 / 404 | yes / yes / no | existing three tests; NEW pin [...decide] |
| GET /intent | cross-team / viewer-read / pilot off | 404 / 200 / 404 | yes / n.a. / no | existing; NEW pin [...intent_get] |
| PUT /intent | stale version | 409 STALE_INTENT_VERSION | yes | test_intent_versions_apply_in_order_and_stale_edits_are_rejected |
| PUT /intent | viewer / pilot off / cross-team | 403 / 404 / 404 | yes / no / yes | existing; NEW pin [...intent_put] |
| GET /intent/conflicts | cross-team / pilot off | 404 / 404 | yes / no | existing; NEW pin [...conflicts] |
| POST /intent/conflicts/{id}/resolve | non-holder / non-admin | 403 ROLE_DENIED | yes | test_only_holder_or_admin_resolves_and_foreign_conflicts_are_404 |
| POST /intent/conflicts/{id}/resolve | stale version, foreign conflict | 409 / 404 | yes | test_conflicting_stale_edit_creates_a_conflict...; test_only_holder_or_admin_resolves... |
| POST /intent/conflicts/{id}/resolve | pilot off / cross-team / viewer | 404 / 404 / 403 | no / yes / yes | existing; NEW pin [...resolve] |

Route count = **12**; table rows = **32**. The one NONE cell (non-participant on
POST /control/request) is listed rather than guessed; the route is pilot-gated and writer-role
gated, and I found no participant-membership check for it.
