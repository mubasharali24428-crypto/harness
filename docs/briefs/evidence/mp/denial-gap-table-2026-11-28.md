# Denial-gap table — 2026-11-28 (M1)

Snapshot: `0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`.
Routes enumerated with `app.openapi()["paths"]` (api.router + participation + presence +
discussion + section1 notifications routers, FastAPI-nested, not `app.routes`).
Printed result: **45** HTTP operations across **37** path patterns (`ROUTE_COUNT 45`).
The 2026-10-18 `collab-denial-audit-matrix.md` covers collab routes only; every row below is
outside it.

`audited?`: `yes` = exactly one `authz.denied` (or named refusal) row intended; `no` = refusal
is raised without an audit write; `n.a.` = no audit row is expected for this refusal shape
(e.g. a 409 state refusal already recorded as an event, or a team-scoped route with no run guard).
DRAFT ids are in `docs/briefs/evidence/mp/test_mp_denial_gaps.py` and were copied into the
snapshot's `section4/tests/unit/` to run (11 passed, 3 xfailed).

## Participation (8 operations)

| Route | Refusal | HTTP/code | audited? | Test id |
|-|-|-|-|-|
| POST /runs/{runId}/participation/observe | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route (status only); DRAFT test_participation_cross_team_404_has_exactly_one_audit[observe] |
| POST /runs/{runId}/participation/observe | not on roster | 409 NOT_PARTICIPANT | n.a. | test_viewer_cannot_participate_and_non_member_cannot_switch |
| POST /runs/{runId}/participation/observe | leader may not observe | 409 LEADER_MUST_HAND_OFF | n.a. | test_leader_cannot_leave_or_observe |
| POST /runs/{runId}/participation/observe | lost role race | 409 ROLE_CHANGED | no | **NONE** (DRAFT test_observe_role_changed_race_audit_gap, xfail strict) |
| POST /runs/{runId}/participation/participate | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...participate] |
| POST /runs/{runId}/participation/participate | not on roster | 409 NOT_PARTICIPANT | n.a. | test_viewer_cannot_participate_and_non_member_cannot_switch |
| POST /runs/{runId}/participation/participate | viewer/guest | 403 ROLE_DENIED | yes | test_viewer_cannot_participate_and_non_member_cannot_switch |
| POST /runs/{runId}/participation/participate | lost role race | 409 ROLE_CHANGED | no | **NONE** (DRAFT test_participate_role_changed_race_audit_gap, xfail strict) |
| POST /runs/{runId}/participation/leave | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...leave] |
| POST /runs/{runId}/participation/leave | leader may not leave | 409 LEADER_MUST_HAND_OFF | n.a. | test_leader_cannot_leave_or_observe |
| POST /runs/{runId}/participation/rejoin | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...rejoin] |
| POST /runs/{runId}/participation/rejoin | full run | 409 SESSION_FULL | yes (participant.capacity_refused) | test_full_run_refuses_new_members_with_stable_code_and_audit |
| GET /runs/{runId}/participation/prefs | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...prefs_get] |
| PUT /runs/{runId}/participation/prefs | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...prefs_put] |
| PUT /runs/{runId}/participation/prefs | not on roster | 409 NOT_PARTICIPANT | n.a. | test_prefs_need_roster_membership_and_survive_leave |
| PUT /runs/{runId}/participation/prefs | bad enum / extra | 422 VALIDATION | n.a. | test_put_prefs_partial_update_and_validation |
| POST /runs/{runId}/participation/mute | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...mute] |
| POST /runs/{runId}/participation/mute | not on roster | 409 NOT_PARTICIPANT | n.a. | test_prefs_need_roster_membership_and_survive_leave |
| POST /runs/{runId}/participation/unmute | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_404_on_every_participation_route; DRAFT [...unmute] |
| POST /runs/{runId}/participation/unmute | not on roster | 409 NOT_PARTICIPANT | n.a. | test_prefs_need_roster_membership_and_survive_leave |

## Presence (5 operations)

| Route | Refusal | HTTP/code | audited? | Test id |
|-|-|-|-|-|
| GET /runs/{runId}/presence | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_the_same_404_as_unknown_run; DRAFT test_presence_cross_team_404_has_exactly_one_audit[presence] |
| POST /runs/{runId}/presence/heartbeat | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_the_same_404_as_unknown_run; DRAFT [...heartbeat] |
| POST /runs/{runId}/presence/heartbeat | not on roster | 409 NOT_PARTICIPANT | no | test_heartbeat_needs_roster_membership (status only); DRAFT test_heartbeat_non_participant_audit_gap (xfail strict) |
| POST /runs/{runId}/presence/heartbeat | presence off | 409 PRESENCE_DISABLED | n.a. | test_off_mode_refuses_heartbeats_reports_nothing_and_deletes_stored_rows |
| POST /runs/{runId}/presence/heartbeat | >10 devices | 429 TOO_MANY_DEVICES | n.a. | test_device_cap_counts_only_live_devices |
| POST /runs/{runId}/presence/leave | cross-team run | 404 NOT_FOUND | yes | test_foreign_team_gets_the_same_404_as_unknown_run; DRAFT [...presence_leave] |
| GET /presence-settings | cross-team | n.a. (team-scoped, own team's settings) | n.a. | test_defaults_when_no_row |
| PUT /presence-settings | non-admin | 403 ROLE_DENIED | no | test_only_admins_change_settings_and_change_is_audited_with_before_after |

## Discussion comments — run and session (18 operations, same guards)

| Route | Refusal | HTTP/code | audited? | Test id |
|-|-|-|-|-|
| GET/POST /{scope}/{scopeId}/comments (run+session) | cross-team / unknown scope | 404 NOT_FOUND | yes (role) / n.a. (scope) | test_foreign_and_unknown_scopes_answer_the_same_404_on_every_route |
| GET/POST /{scope}/{scopeId}/comments (run+session) | role may not read/comment | 403 ROLE_DENIED | yes | test_role_gates_come_before_ownership_and_leave_an_audit_row |
| GET/POST /sessions/{scopeId}/comments | private session, non-member | 404 NOT_FOUND | n.a. | test_a_private_session_is_a_404_for_non_members_like_an_unknown_session |
| GET/POST /runs/{scopeId}/comments (run only) | pilot not enabled | 404 PILOT_NOT_ENABLED | n.a. | test_pilot_allowlist_hides_run_discussion_from_other_teams |
| GET /{scope}/{scopeId}/comments/export | cross-team / redacted by role | 404 / 200-redacted | n.a. | test_export_is_own_scope_own_team_and_redacted_by_role |
| PATCH /{scope}/{scopeId}/comments/{commentId} | cross-team row under same id | 404 COMMENT_NOT_FOUND | n.a. | test_another_teams_row_under_the_same_scope_id_is_invisible_and_untouchable |
| PATCH /.../{commentId} | edit window closed / stale version | 409 STALE_VERSION | n.a. | test_edit_window_revisions_and_stale_versions |
| DELETE /.../{commentId} | cross-team / tombstone rules | 404 COMMENT_NOT_FOUND | n.a. | test_another_teams_row_under_the_same_scope_id_is_invisible_and_untouchable |
| GET /.../{commentId}/history | cross-team / deleted scope | 404 NOT_FOUND | n.a. | test_foreign_and_unknown_scopes_answer_the_same_404_on_every_route |
| POST /.../{commentId}/reactions | role, closed set | 403 ROLE_DENIED / 422 | yes / n.a. | test_role_gates_come_before_ownership...; test_reactions_are_a_closed_set_idempotent_and_counted |
| POST /runs/{scopeId}/comments/{commentId}/promote | not joined to run | 403 NOT_PARTICIPANT | yes | test_promote_requires_joining_the_run_first |
| POST /runs/{scopeId}/comments/{commentId}/promote | non-steerer / hidden / deleted | 403 ROLE_DENIED / 409 | yes / n.a. | test_promote_refuses_hidden_and_deleted_comments_and_non_steerers |
| POST /.../{commentId}/moderate | non-admin | 403 ROLE_DENIED | yes | test_role_gates_come_before_ownership...; test_moderation_needs_a_reason_and_stays_in_the_admins_team |
| GET /discussions/search | scopes caller may not see | 200 empty / 404 | n.a. | test_search_covers_only_scopes_the_caller_may_see |
| GET /discussion-settings | non-admin | 403 ROLE_DENIED | yes | test_settings_are_team_scoped_admin_written_validated_and_audited |
| PUT /discussion-settings | non-admin | 403 ROLE_DENIED | yes | test_settings_are_team_scoped_admin_written_validated_and_audited |

## Notifications — section1 /api/v1/notifications (14 operations)

| Route | Refusal | HTTP/code | audited? | Test id |
|-|-|-|-|-|
| GET /api/v1/notifications | another user's inbox | 404 / filtered | n.a. | test_inbox_is_private_to_the_user_and_the_team |
| GET /api/v1/notifications/unread-count | another user's count | 200 own only | n.a. | test_inbox_is_private_to_the_user_and_the_team |
| POST /api/v1/notifications/read-all | another user's rows | 200 own only | n.a. | test_read_all_only_touches_my_live_items |
| POST /api/v1/notifications/{nid}/read | snoozed/dismissed state | 200 state machine | n.a. | test_read_dismiss_snooze_state_machine |
| POST /api/v1/notifications/{nid}/dismiss | state machine | 200 | n.a. | test_read_dismiss_snooze_state_machine |
| POST /api/v1/notifications/{nid}/snooze | invalid snooze / clock | 422 / 200 | n.a. | test_snooze_validation_and_return_with_fake_clock |
| GET /api/v1/notifications/link/{nid} | access lost | 404 NOT_FOUND | n.a. | test_link_returns_the_run_path_then_404_after_access_is_lost |
| GET /api/v1/notifications/preferences | defaults | 200 | n.a. | test_defaults_are_quiet_email_off_and_documented_kinds |
| PUT /api/v1/notifications/preferences | bad values / unknown fields | 422 | yes | test_bad_preference_values_are_stable_422; test_unknown_fields_are_refused_not_ignored |
| GET /api/v1/notifications/preferences/scopes/{scope_kind}/{scope_id} | scope not visible / bad kind | 404 / 422 | n.a. | test_scope_preferences_need_a_visible_scope_and_a_known_kind |
| PUT /api/v1/notifications/preferences/scopes/{scope_kind}/{scope_id} | scope not visible / bad kind | 404 / 422 | yes | test_scope_preferences_need_a_visible_scope_and_a_known_kind |
| POST /api/v1/notifications/mute | scope not visible / bad request | 404 / 422 | yes | test_cannot_mute_a_scope_you_cannot_see; test_bad_mute_requests_are_422 |
| DELETE /api/v1/notifications/mute/{mute_id} | foreign mute / missing | 404 | yes | test_mute_is_idempotent_ends_instead_of_deleting_and_is_audited |
| POST /api/v1/notifications/unsubscribe | unknown/used token | 404 | n.a. | test_unsubscribe_unknown_or_expired_token_is_404 |

## Hand-back sentence

**2 routes have a refusal path with no test at all** (participation `observe` and `participate`,
both the `ROLE_CHANGED` 409 race); **participation has the most**. A further 11 audit-precision
gaps (status tested, audit row not) are covered by the draft: 8 cross-team 404s that now require
exactly one `authz.denied`, plus 3 strict xfails for refusals that write no audit row.
