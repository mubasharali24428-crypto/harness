# B-09 threat-model INPUT sheet — 2026-11-28 (M6)

Snapshot `0c5a064b`. **Input only**: this is evidence for a person to model, not a verdict,
sign-off or risk acceptance. File:line references point at lines opened in the snapshot.

Path key for short filenames used below (all at `/private/tmp/hy4-b9/snap/`):
`api.py`, `collab.py`, `participation.py`, `presence.py`, `discussion.py`, `notify.py`,
`delivery.py`, `ratelimit_hooks.py`, `scheduler_proposal.py` →
`section4/src/harness_orchestrator/<name>`; `services.py` → `deploy/runners/services.py`;
`notifications.py`, `auth.py` → `section1/src/harness_identity/<name>`;
`0001_initial.sql`, `0082_team_member_soft_remove.sql` → `section1/migrations/<name>`.

## Table A — per-route inputs

Guards: `CollabReader = Depends(_authz_dep("read", audit=True))` and
`CollabWriter = Depends(_authz_dep("write", audit=True))` (`api.py:1129-1130`); the guard
audits refusals as `authz.denied` (`api.py:336-343, 381-400`). Rate limits are installed at
`deploy/runners/services.py:462-467` from the registry at `delivery.py:206-217`; a path absent
from that registry has no per-IP budget in this service.

### collab family (api.router, `api.py:1235-1385`)

| Route | Asset | Principal / role | Audit | Rate limit | Test id |
|-|-|-|-|-|-|
| GET /runs/{runId}/participants | roster, leader, pending handoff | team member, any role (`api.py:1129,1243`) | authz.denied on refusal | none (`delivery.py:206-217`) | test_foreign_team_gets_404_everywhere |
| POST /runs/{runId}/join | run_participants row | team member, any role (`api.py:1243`) | authz.denied; join events | none | test_single_leader_and_roster |
| POST /runs/{runId}/leader | roster + control_leases | engineer/admin (`api.py:1129,1249`, `collab.py:541-542`) | authz.denied, leader.assigned / leader.takeover (`collab.py:583-605`) | 60/min (`delivery.py:216`) | test_single_leader_and_roster |
| POST /runs/{runId}/redirect | run_collab_events, approvals, control intent | engineer/admin (`api.py:1255-1256`) | redirect.recorded / redirect.scope_changed (`collab.py:674-680`) | 120/min (`delivery.py:208`) | test_guidance_is_recorded_with_actor_and_idempotent |
| GET /runs/{runId}/collab-history | event page | team member, any role (`api.py:1271`) | authz.denied | none (polled GET, `delivery.py:203-205`) | test_foreign_team_gets_404_everywhere |
| POST /runs/{runId}/handoff | run_handoffs | engineer/admin, leader (`collab.py:702-721`) | handoff.requested (`collab.py:744-745`) | 60/min (`delivery.py:209`) | test_handoff_ownership_transfers_only_on_accept |
| POST /runs/{runId}/handoff/{handoffId} | run_handoffs + roster + lease | handoff recipient (`collab.py:771-772`) | handoff.accepted / handoff.rejected (`collab.py:807-808`) | 60/min (`delivery.py:210`) | test_handoff_ownership_transfers_only_on_accept |
| POST /runs/{runId}/approvals | high_impact_approvals | participant, not observer (`collab.py:904-906`) | approval.requested (`collab.py:928-930`) | none (shares polled GET path, `delivery.py:203-205`) | test_approvals_carry_plain_sentence_and_grid_beside_technical |
| GET /runs/{runId}/approvals | approval list | team member, any role (`api.py:1303`) | authz.denied | none | test_foreign_approval_reads_are_not_an_oracle |
| PUT /runs/{runId}/approvals/{approvalId} | approval row, digest | requester only (`collab.py:1060-1062`) | approval.amended / approval.invalidated (`collab.py:1083-1095`) | 60/min (`delivery.py:211`) | test_collab_denial_audit.py:amend_nonrequester |
| POST /runs/{runId}/approvals/{approvalId}/decision | approval state, decidedBy | current leader (`collab.py:1112,1121-1129`) | approval.approved/rejected, self_denied, expired (`collab.py:1116,1149,1156`) | 60/min (`delivery.py:212`) | test_approval_flow_blocks_until_leader_approves_exact_digest |
| POST /runs/{runId}/approvals/{approvalId}/claim | approval state → executing | requester or leader (`collab.py:1170-1173`) | approval.claimed (`collab.py:1198-1201`) | 60/min (`delivery.py:213`) | test_amend_after_approval_voids_old_digest_for_claim (draft) |
| POST /runs/{runId}/approvals/{approvalId}/complete | approval outcome | requester or leader (`collab.py:1170-1173`) | approval.completed (`collab.py:1224-1227`) | 60/min (`delivery.py:214`) | test_collab_denial_audit.py:complete_pending |
| POST /runs/{runId}/staged/approvals | approvals from staged files | writer (`api.py:1364-1365`) | approval events via ensure_staged | none | test_collab_denial_audit.py:staged |
| POST /runs/{runId}/approvals/{approvalId}/apply | approved digest → workspace files | requester or leader (`api.py:1378-1382`) | approval.claimed/completed (`collab.py:1198,1224`) | 60/min (`delivery.py:215`) | test_amend_after_approval_voids_old_digest_for_apply (draft) |
| GET /runs/{runId}/scheduler-proposals | latest proposal row | team member, admin-only UI call (`scheduler_proposal.py:35,110-117`) | no audit write in handler | none | NEEDS-REVIEWER-RUN (no collab test id) |

### participation family (`participation.py:104-310`)

All eight routes sit behind `RunGuard = _authz_dep("read", audit=True)` (`presence.py:44`), so
principal = team member with read permission; the 409/422 state refusals are raised in the
handler without an extra audit write (`participation.py:110,164,200,255`). No route appears in
`delivery.py:206-217`.

| Route | Asset | Principal / role | Audit | Rate limit | Test id |
|-|-|-|-|-|-|
| POST .../participation/observe | roster role | team member; not leader (`participation.py:104-127`) | authz.denied only | none | test_observe_then_participate_round_trip... |
| POST .../participation/participate | roster role | team member; viewer 403 (`participation.py:139-140`) | authz.denied; participant.joined on change (`participation.py:151`) | none | test_viewer_cannot_participate_and_non_member_cannot_switch |
| POST .../participation/leave | roster, presence row, pending handoff | team member; leader blocked (`participation.py:163-164`) | participant.left (`participation.py:185-186`) | none | test_leader_cannot_leave_or_observe |
| POST .../participation/rejoin | roster row, capacity | team member; cap (`participation.py:194-202`) | participant.rejoined / participant.capacity_refused (`participation.py:72,212`) | none | test_full_run_refuses_new_members_with_stable_code_and_audit |
| GET .../participation/prefs | participant_prefs (own) | team member (`participation.py:286-289`) | authz.denied only | none | test_prefs_default_then_mute_unmute... |
| PUT .../participation/prefs | participant_prefs | roster member (`participation.py:254-255`) | presence.settings_changed / participant.muted (`participation.py:276-280`) | none | test_put_prefs_partial_update_and_validation |
| POST .../participation/mute | participant_prefs.muted | roster member (`participation.py:301-304`) | participant.muted | none | test_prefs_need_roster_membership_and_survive_leave |
| POST .../participation/unmute | participant_prefs.muted | roster member (`participation.py:307-310`) | participant.unmuted | none | test_prefs_need_roster_membership_and_survive_leave |

### presence family (`presence.py:242-457`)

| Route | Asset | Principal / role | Audit | Rate limit | Test id |
|-|-|-|-|-|-|
| GET /runs/{runId}/presence | merged roster presence, prefs | team member with read (`presence.py:44,242-243`) | authz.denied only | none | test_foreign_team_gets_the_same_404_as_unknown_run |
| POST /runs/{runId}/presence/heartbeat | presence_records | roster member (`presence.py:323-330`) | authz.denied; 429 is a device cap, not a limiter (`presence.py:345-360`) | none in `delivery.py:206-217` | test_device_cap_counts_only_live_devices |
| POST /runs/{runId}/presence/leave | expires_at of own devices | team member (`presence.py:384-402`) | authz.denied only | none | test_presence_leave_expires_devices_now |
| GET /presence-settings | team_presence_settings | any principal (`presence.py:409-412`) | none | none | test_defaults_when_no_row |
| PUT /presence-settings | team_presence_settings + presence rows | team admin (`presence.py:421-422`) | presence.settings_changed (`presence.py:451-455`) | none | test_only_admins_change_settings_and_change_is_audited_with_before_after |

### discussion family (`discussion.py:1131-1214`)

| Route | Asset | Principal / role | Audit | Rate limit | Test id |
|-|-|-|-|-|-|
| GET/POST /runs/{scopeId}/comments (2 ops) | comments for run scope | read / comment role (`discussion.py:1133-1147`) | authz.denied (`discussion.py:121-134`), comment.created (via `_call`) | none | test_foreign_and_unknown_scopes_answer_the_same_404_on_every_route |
| GET/POST /sessions/{scopeId}/comments (2 ops) | comments for session scope | session member/admin (`discussion.py:137-161`) | authz.denied | none | test_a_private_session_is_a_404_for_non_members_like_an_unknown_session |
| GET /{scope}/{scopeId}/comments/export (2 ops) | redacted comment export | export role (`discussion.py:1136`) | authz.denied | none | test_export_is_own_scope_own_team_and_redacted_by_role |
| PATCH /{scope}/{scopeId}/comments/{commentId} (2 ops) | comment body + revisions | author/comment role (`discussion.py:1157-1159`) | authz.denied, comment.edited | none | test_edit_window_revisions_and_stale_versions |
| DELETE /{scope}/{scopeId}/comments/{commentId} (2 ops) | tombstone | comment role (`discussion.py:1161-1163`) | authz.denied, comment.deleted | none | test_another_teams_row_under_the_same_scope_id_is_invisible_and_untouchable |
| GET /{scope}/{scopeId}/comments/{commentId}/history (2 ops) | revisions | read role (`discussion.py:1165-1167`) | authz.denied | none | test_history_lists_every_revision_with_author_and_time |
| POST /{scope}/{scopeId}/comments/{commentId}/reactions (2 ops) | reactions | comment role (`discussion.py:1169-1172`) | authz.denied | none | test_reactions_are_a_closed_set_idempotent_and_counted |
| POST /runs/{scopeId}/comments/{commentId}/promote | guidance event | steer role + joined (`discussion.py:1174-1176`) | authz.denied (`test_promote_requires_joining_the_run_first` asserts it) | none | test_promote_requires_joining_the_run_first |
| POST /sessions/{scopeId}/comments/{commentId}/promote | guidance into session's runs | steer role | authz.denied | none | test_session_comments_promote_only_into_the_sessions_own_runs |
| POST /{scope}/{scopeId}/comments/{commentId}/moderate (2 ops) | comment state | admin role (`discussion.py:1178-1181`) | authz.denied, comment.moderated | none | test_moderation_needs_a_reason_and_stays_in_the_admins_team |
| GET /discussions/search | indexed comments | any principal (`discussion.py:1188-1196`) | none | none | test_search_covers_only_scopes_the_caller_may_see |
| GET/PUT /discussion-settings (2 ops) | team discussion settings | GET any, PUT admin (`discussion.py:1199-1213`) | authz.denied on 403 (`discussion.py:1210-1212`) | none | test_settings_are_team_scoped_admin_written_validated_and_audited |

### notify family (section1 `harness_identity/notifications.py`, prefix `/api/v1/notifications`)

All 14 operations are team/user-scoped; no entry in `delivery.py:206-217` and no limiter call in
`notifications.py`. Preference/mute writes audit (`test_put_preferences_validates_audits_and_is_idempotent`,
`test_mute_is_idempotent_ends_instead_of_deleting_and_is_audited`); inbox reads do not.

| Route | Asset | Principal / role | Audit | Rate limit | Test id |
|-|-|-|-|-|-|
| GET /notifications | inbox rows | owner only | none | none | test_inbox_is_private_to_the_user_and_the_team |
| GET /notifications/unread-count | count | owner only | none | none | test_inbox_is_private_to_the_user_and_the_team |
| POST /notifications/read-all | own live items | owner only | none | none | test_read_all_only_touches_my_live_items |
| POST /notifications/{nid}/read, /dismiss, /snooze (3 ops) | item state | owner only | none | none | test_read_dismiss_snooze_state_machine |
| GET /notifications/link/{nid} | deep link, scope access | owner + scope visibility | none | none | test_link_returns_the_run_path_then_404_after_access_is_lost |
| GET/PUT /notifications/preferences (2 ops) | user prefs | owner only | PUT audited | none | test_put_preferences_validates_audits_and_is_idempotent |
| GET/PUT /notifications/preferences/scopes/{scope_kind}/{scope_id} (2 ops) | scoped prefs | owner + visible scope | PUT audited | none | test_scope_preferences_need_a_visible_scope_and_a_known_kind |
| POST /notifications/mute | mute row | owner + visible scope | audited | none | test_cannot_mute_a_scope_you_cannot_see |
| DELETE /notifications/mute/{mute_id} | mute end date | owner | audited | none | test_mute_is_idempotent_ends_instead_of_deleting_and_is_audited |
| POST /notifications/unsubscribe | email opt-out token | token holder | none | none | test_unsubscribe_unknown_or_expired_token_is_404 |

## Table B — trust-boundary facts (each with file:line)

1. `HARNESS_PILOT_TEAMS` is a comma-separated allowlist; the parsed set is empty when the env is
   unset or blank and `pilot_allowed()` then returns True for every team (`collab.py:80-86`).
2. `_pilot_gate()` is called at the top of every collab route in the assembly and raises
   404 `PILOT_NOT_ENABLED` for a team outside that set (`api.py:1133-1139, 1237-1383`).
3. Self-approval is refused unless `HARNESS_ALLOW_SELF_APPROVAL=1` (`collab.py:89-92`), and the
   refusal writes `approval.self_denied` (`collab.py:1114-1120`).
4. Team membership removal is a soft `removed_at` column, not a row delete
   (`section1/migrations/0082_team_member_soft_remove.sql:5-10`).
5. A session for a removed member is refused with the same 401 as an invalid session
   (`section1/src/harness_identity/auth.py:124-131`).
6. Project rows carry a `team_id` foreign key to `teams` (`section1/migrations/0001_initial.sql:66-73`);
   `agent_runs` point at projects (`0001_initial.sql:142`).
7. No collab or participation handler deletes run/project rows when membership changes
   (`participation.py:157-188` deletes only the participant row, presence row and pending handoff).
8. The approved digest is computed as sha256 over action, sorted paths and diff, plus staged
   content when present (`collab.py:95-102`), minted at request time (`collab.py:922`) and
   recomputed on amend (`collab.py:1063`).
9. The digest is verified in the decision CAS (`collab.py:1121-1129`), classified as
   `DIGEST_MISMATCH` when stale (`collab.py:1134-1135`), and re-verified at claim (`collab.py:1184-1190`).
10. Amending an approved row resets it to pending with the new digest and writes
    `approval.invalidated` (`collab.py:1064-1095`).
11. Unknown/foreign/not-allowed mention ids are silently dropped and counted once, so the
    invalid class is indistinguishable (`discussion.py:396-413`).
12. A valid mention produces an in-app notification row with ids only (`discussion.py:232-253`)
    and a display name in the comment read model (`discussion.py:448-451`), so the difference
    between delivered mentions and `ignoredMentions` is observable to the comment author
    (`discussion.py:573`).
13. Per-IP rate limits are installed only for the nine collab mutation templates
    (`delivery.py:206-217`, wired at `deploy/runners/services.py:462-467`); the limiter fails open
    on store failure (`ratelimit_hooks.py:37-50`).
14. `POST /runs/{runId}/approvals` deliberately has no limiter entry because its path is shared
    with the three-second list poll (`delivery.py:203-205`).
15. Run start (not a multiplayer route) has a separate team budget guard answered as 429
    `RATE_LIMITED` with `Retry-After` (`api.py:745-777`).
16. Denial auditing is capped per principal per minute, after which one marker row is written
    and further rows are dropped (`collab.py:411-431`); audit-store failure never changes the
    response (`collab.py:452-457`).

Claim count with file:line = **16 numbered facts + 51 Table A rows = 67**. Paths opened for
this sheet = **14** (`collab.py`, `api.py`, `participation.py`, `presence.py`, `discussion.py`,
`notify.py`, `delivery.py`, `ratelimit_hooks.py`, `scheduler_proposal.py`,
`deploy/runners/services.py`, `section1/src/harness_identity/notifications.py`,
`section1/src/harness_identity/auth.py`, `section1/migrations/0001_initial.sql`,
`section1/migrations/0082_team_member_soft_remove.sql`).

## Open questions for a person (questions only)

1. Should an unset `HARNESS_PILOT_TEAMS` mean "all teams", given that the fail-open default is
   what a deployment gets if the variable is simply forgotten?
2. At what point, if any, should run data be detached or deleted when a team or seat is removed?
3. Is the `ignoredMentions` count an acceptable disclosure of team membership to a comment author?
4. Should the approvals-list path stay outside the per-IP limiter because the poll shares it, or
   should the poll and the mutation be split?
5. Is a per-principal audit-denial cap of 120 per minute sufficient for the B-09 evidence run?
6. Who is expected to own the 7 live-PG-only cells listed in `lease-transition-table-2026-11-28.md`?
7. Are the strict xfails recorded in the M1/M2 hand-backs to be treated as defects or as
   accepted design gaps before B-09 is modeled?
