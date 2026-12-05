# UI error-code reachability v3 — 2026-11-29 (X3)

Snapshot 9fdf62b5. Extractor `extract_codes_ast_v3.py`: 438 codes / 915 sites. Loose second method: 777 candidates; 339 loose-only, 0 v3-only. Five UI message tables found (see hand-back). Reachability corrections: BAD_BRIEF route hit at planningApi.ts:51; LAST_OWNER at governanceApi.ts:134 (member PATCH) and orgs.py:848; ALREADY_MEMBER at /invites/accept has no UI hit; ADAPTER_REGISTERED at observersSection.tsx:24 (GET /adapters only); agent routes at controlApi.ts:105-107; presence heartbeat at controlApi.ts:88.

## All codes x all sites x routes

| Code | All sites (file:line) | Route(s) / enclosing helper |
|-|-|-|
| `ACCESS_REVOKED` | app.py:1238 | app.py:<helper> |
| `ACCOUNT_DISABLED` | auth.py:47, sso.py:802 | auth.py:<helper>, sso.py:sso_complete '/auth/sso/complete' |
| `ADAPTER_REGISTERED` | adapters.py:94 | adapters.py:register_adapter '/runs/{runId}/adapters/register' |
| `AGENTS_UNAVAILABLE` | agent_tree.py:83 | agent_tree.py:<helper> |
| `AGENT_BUDGET_EXHAUSTED` | agent_tree.py:723 | agent_tree.py:resume '/runs/{runId}/agents/{assignmentId}/resume' |
| `AGENT_MODEL_UNAVAILABLE` | agent_tree.py:299 | agent_tree.py:<helper> |
| `AGENT_ROLE_FIXED` | sessions.py:558 | sessions.py:put_member '/{sid}/members/{ref}' |
| `ALREADY_DECIDED` | execution.py:1548, execution.py:1586 | execution.py:<helper> |
| `ALREADY_HOLDER` | control.py:337 | control.py:<helper> |
| `ALREADY_MEMBER` | orgs.py:377 | orgs.py:accept_invite '/invites/accept' |
| `ALREADY_RESOLVED` | control.py:950, control.py:970 | control.py:<helper> |
| `ARTIFACTS_UNAVAILABLE` | artifacts.py:167 | artifacts.py:<helper> |
| `ARTIFACT_CONTENT_MISSING` | artifacts.py:735 | artifacts.py:<helper> |
| `ARTIFACT_DELETED` | artifacts.py:717, shares.py:127, shares.py:283 | artifacts.py:<helper>, shares.py:create_share '/runs/{runId}/artifacts/{artifactId}/share', shares.py:open_share '/shares/{token}' |
| `ARTIFACT_EXPIRED` | artifacts.py:719, shares.py:285 | artifacts.py:<helper>, shares.py:open_share '/shares/{token}' |
| `ARTIFACT_QUARANTINED` | artifacts.py:722 | artifacts.py:<helper> |
| `ARTIFACT_QUOTA_EXCEEDED` | artifacts.py:443 | artifacts.py:<helper> |
| `ARTIFACT_TOO_LARGE` | artifacts.py:359, artifacts.py:364 | artifacts.py:<helper> |
| `ASSIGNMENT_NOT_ACTIVE` | agent_tree.py:885, agent_tree.py:909 | agent_tree.py:record_tool_call '/runs/{runId}/agents/{assignmentId}/tool-calls' |
| `ATTEMPT_IN_PROGRESS` | execution.py:1697, execution.py:1709, execution.py:2168 | execution.py:<helper> |
| `ATTESTATION_MISMATCH` | runner_api.py:288, runner_api.py:1058 | runner_api.py:<helper>, runner_api.py:runner_heartbeat '/runner/heartbeat' |
| `ATTESTATION_TOO_LARGE` | runner_api.py:308 | runner_api.py:<helper> |
| `AUDIT_CHAIN_UNAVAILABLE` | app.py:941 | app.py:verify_audit '/audit/verify' |
| `AUDIT_RETENTION_DAYS` | orgs.py:632 | orgs.py:patch_org '/{org_id}' |
| `AUTHZ_UNAVAILABLE` | agent_tree.py:125, api.py:368, plan_gate.py:619 | agent_tree.py:<helper>, api.py:<helper>, plan_gate.py:<helper> |
| `AUTH_NOT_CONFIGURED` | plan_gate.py:214 | plan_gate.py:<helper> |
| `BAD_ACTION` | collab.py:898 | collab.py:<helper> |
| `BAD_BODY` | discussion.py:557, discussion.py:646 | discussion.py:<helper> |
| `BAD_BRIEF` | assignment_plan.py:106, assignment_plan.py:110 | assignment_plan.py:<helper> |
| `BAD_CONTENT` | collab.py:628 | collab.py:<helper> |
| `BAD_CURSOR` | discussion.py:535, plans.py:1129, search.py:880 | discussion.py:<helper>, plans.py:<helper>, search.py:<helper> |
| `BAD_DECISION` | control.py:560, control.py:564 | control.py:<helper> |
| `BAD_DEPENDENCY` | execution.py:712 | execution.py:<helper> |
| `BAD_FIELD_PATH` | plans.py:1031 | plans.py:<helper> |
| `BAD_FILTER` | search.py:889, search.py:990 | search.py:<helper> |
| `BAD_GIT_STATE` | artifacts.py:1369 | artifacts.py:<helper> |
| `BAD_GOAL` | control.py:654 | control.py:<helper> |
| `BAD_KIND` | collab.py:625 | collab.py:<helper> |
| `BAD_MERGE_APPROVAL` | artifacts.py:1675 | artifacts.py:merge_approval '/runs/{runId}/merge-approval' |
| `BAD_NAME` | artifacts.py:547, visuals.py:304 | artifacts.py:upload_artifact '/runs/{runId}/artifacts', visuals.py:attach_visual '/runs/{runId}/visuals' |
| `BAD_PARENT` | discussion.py:587 | discussion.py:<helper> |
| `BAD_PATCH` | plans.py:307, plans.py:310, plans.py:313, plans.py:317, plans.py:321, plans.py:332 | plans.py:<helper> |
| `BAD_PATHS` | collab.py:117, collab.py:129 | collab.py:<helper> |
| `BAD_PERMISSIONS` | control.py:664 | control.py:<helper> |
| `BAD_PLAN` | plans.py:342 | plans.py:<helper> |
| `BAD_PROPOSAL` | collab.py:901 | collab.py:<helper> |
| `BAD_QUERY` | discussion.py:965, search.py:984, search.py:988 | discussion.py:<helper>, search.py:<helper> |
| `BAD_RANGE` | exports.py:715 | exports.py:<helper> |
| `BAD_REASON` | collab.py:634 | collab.py:<helper> |
| `BAD_REASSIGN` | assignment_plan.py:189 | assignment_plan.py:review '/projects/{projectId}/assignment-plans/{version}/review' |
| `BAD_RECIPIENT` | collab.py:721, control.py:166, sessions.py:1011 | collab.py:<helper>, control.py:<helper>, sessions.py:transfer_owner '/{sid}/owner' |
| `BAD_REF` | discussion.py:386, discussion.py:389, discussion.py:393, execution.py:1262 | discussion.py:<helper>, execution.py:<helper> |
| `BAD_REFERENCE` | artifacts.py:419, artifacts.py:430 | artifacts.py:<helper> |
| `BAD_REQUEST_ID` | artifacts.py:554, artifacts.py:1673, visuals.py:307 | artifacts.py:merge_approval '/runs/{runId}/merge-approval', artifacts.py:upload_artifact '/runs/{runId}/artifacts', visuals.py:attach_visual '/runs/{runId}/visuals' |
| `BAD_RESOLUTION` | control.py:962 | control.py:<helper> |
| `BAD_REVIEW` | artifacts.py:1210 | artifacts.py:review_change '/runs/{runId}/changes/{changeId}/review' |
| `BAD_RUN` | discussion.py:855 | discussion.py:<helper> |
| `BAD_SCOPE` | exports.py:746 | exports.py:<helper> |
| `BAD_STATE` | control.py:889, policy.py:1085, policy.py:1126 | control.py:<helper>, policy.py:emergency_approve '/policy/orgs/{org_id}/emergency/{gid}/approve', policy.py:emergency_revoke '/policy/orgs/{org_id}/emergency/{gid}/revoke' |
| `BAD_VERSION` | control.py:695, control.py:836, delivery.py:191 | control.py:<helper>, delivery.py:<helper> |
| `BASE_STALE` | artifacts.py:1638 | artifacts.py:<helper> |
| `BILLING_DISABLED` | stripe_adapter.py:416 | stripe_adapter.py:<helper> |
| `BINDING_NOT_APPROVED` | workspaces.py:834 | workspaces.py:add_binding '/{ws_id}/bindings' |
| `BLOCKER_LIMIT` | execution.py:1072 | execution.py:<helper> |
| `BLOCKER_NOT_FOUND` | execution.py:1138 | execution.py:<helper> |
| `BOUNDARY_SWEEP_GRACE_SECONDS` | service.py:275, worker_daemon.py:279 | service.py:<helper>, worker_daemon.py:<helper> |
| `BOUNDARY_SWEEP_INTERVAL_SECONDS` | worker.py:163 | worker.py:<helper> |
| `BRANCH_IN_USE` | artifacts.py:1573 | artifacts.py:put_git_state '/runs/{runId}/git-state' |
| `BUS_PAYLOAD_MAX_BYTES` | eventbus.py:74 | eventbus.py:<helper> |
| `CHANGES_NOT_RECORDED` | artifacts.py:1640 | artifacts.py:<helper> |
| `CHANGES_NOT_REVIEWED` | artifacts.py:1644 | artifacts.py:<helper> |
| `CHANGES_REJECTED` | artifacts.py:1642 | artifacts.py:<helper> |
| `CHANGE_ALREADY_REVIEWED` | artifacts.py:1232, artifacts.py:1243 | artifacts.py:review_change '/runs/{runId}/changes/{changeId}/review' |
| `CHANGE_STALE` | artifacts.py:1226 | artifacts.py:review_change '/runs/{runId}/changes/{changeId}/review' |
| `CHANGE_SUPERSEDED` | artifacts.py:1224 | artifacts.py:review_change '/runs/{runId}/changes/{changeId}/review' |
| `CHILDREN_ACTIVE` | agent_tree.py:887, agent_tree.py:934 | agent_tree.py:record_tool_call '/runs/{runId}/agents/{assignmentId}/tool-calls' |
| `CHILD_RUN_FAILED` | delegation.py:122 | delegation.py:<helper> |
| `COLLAB_WS_POLL_SECONDS` | app.py:1375 | app.py:<helper> |
| `COMMAND_NOT_IN_PLAN` | runner_api.py:980 | runner_api.py:post_job_events '/runner/jobs/{run_id}/events' |
| `COMMENT_DELETED` | discussion.py:773 | discussion.py:<helper> |
| `COMMENT_NOT_FOUND` | discussion.py:349 | discussion.py:<helper> |
| `COMMENT_UNAVAILABLE` | discussion.py:654, discussion.py:808, discussion.py:846 | discussion.py:<helper> |
| `COMPLETION_ACCEPTED` | execution.py:242, execution.py:1685 | execution.py:<helper> |
| `CONCURRENT_SPAWN` | agent_tree.py:776 | agent_tree.py:cancel '/runs/{runId}/agents/{assignmentId}/cancel' |
| `CONFIG_MISSING` | stripe_adapter.py:446, stripe_adapter.py:476 | stripe_adapter.py:billing_webhook '/billing/webhook', stripe_adapter.py:create_checkout_session '/billing/checkout-session' |
| `CONTEXT_MAX_TOKENS` | context_resolver.py:55 | context_resolver.py:<helper> |
| `CONTEXT_SEARCH_BASE_URL` | context_resolver.py:89 | context_resolver.py:<helper> |
| `CONTEXT_SEARCH_TOKEN` | context_resolver.py:90 | context_resolver.py:<helper> |
| `CONTROL_FREE` | control.py:339 | control.py:<helper> |
| `COST_UNPRICED` | review_summary.py:272 | review_summary.py:<helper> |
| `DEEPSEEK_API_KEY` | engine.py:581, live_mode.py:42 | engine.py:<helper>, live_mode.py:<helper> |
| `DEEPSEEK_BASE_URL` | engine.py:583, live_mode.py:43 | engine.py:<helper>, live_mode.py:<helper> |
| `DELETION_NOT_FOUND` | exports.py:1330 | exports.py:<helper> |
| `DELETION_PENDING` | exports.py:1089 | exports.py:<helper> |
| `DEMO_FIXTURE_INVALID` | demo.py:76 | demo.py:<helper> |
| `DEMO_SEED_FAILED` | demo.py:455 | demo.py:seed_demo '/demo/seed' |
| `DEPENDENCIES_INCOMPLETE` | execution.py:975, execution.py:1203 | execution.py:<helper> |
| `DEPENDENCY_CYCLE` | execution.py:968 | execution.py:<helper> |
| `DEPLOYMENT_DECIDED` | deployments.py:267 | deployments.py:approve_deployment '/runs/{runId}/deployments/{deploymentId}/approve' |
| `DEPLOYMENT_REVOKED` | deployments.py:265 | deployments.py:approve_deployment '/runs/{runId}/deployments/{deploymentId}/approve' |
| `DEPLOYMENT_STALE` | deployments.py:272, deployments.py:280 | deployments.py:approve_deployment '/runs/{runId}/deployments/{deploymentId}/approve' |
| `DIFF_OMITTED` | review_summary.py:277 | review_summary.py:<helper> |
| `DIGEST_MISMATCH` | collab.py:1135 | collab.py:<helper> |
| `DISCUSSION_UNAVAILABLE` | discussion.py:142, discussion.py:187 | discussion.py:<helper> |
| `DOMAIN_NOT_ALLOWED` | orgs.py:374, orgs.py:944 | orgs.py:accept_invite '/invites/accept', orgs.py:create_invite '/{org_id}/invites' |
| `DSH_` | confine.py:43 | confine.py:<helper> |
| `DSH_ALLOW_INSTALLS` | confine.py:51 | confine.py:<helper> |
| `DSH_CONTEXT_WINDOW` | context_window.py:18 | context_window.py:<helper> |
| `DSH_MCP_SERVERS` | mcp.py:31 | mcp.py:<helper> |
| `DSH_MODEL` | engine.py:585, live_mode.py:44, service.py:1572 | engine.py:<helper>, live_mode.py:<helper>, service.py:<helper> |
| `DSH_PATCH_FILES` | engine.py:1444, readiness.py:45 | engine.py:<helper>, readiness.py:<helper> |
| `DSH_SESSION_ROOT` | engine.py:576, retention.py:165 | engine.py:<helper>, retention.py:<helper> |
| `DSH_WORKSPACE` | engine.py:573, retention.py:164 | engine.py:<helper>, retention.py:<helper> |
| `DUPLICATE_CALL` | runner_api.py:984 | runner_api.py:post_job_events '/runner/jobs/{run_id}/events' |
| `EDITED_AFTER_LAST_TEST` | review_summary.py:264 | review_summary.py:<helper> |
| `EDIT_ALREADY_DECIDED` | plans.py:1328, plans.py:1357 | plans.py:<helper> |
| `EDIT_NOT_FOUND` | plans.py:1201 | plans.py:<helper> |
| `EDIT_WINDOW_CLOSED` | discussion.py:662 | discussion.py:<helper> |
| `EGRESS_WEB_PORT` | container_runtime.py:21 | container_runtime.py:<helper> |
| `ELAPSED_UNKNOWN` | review_summary.py:275 | review_summary.py:<helper> |
| `EMPTY_ARTIFACT` | artifacts.py:558, visuals.py:164 | artifacts.py:upload_artifact '/runs/{runId}/artifacts', visuals.py:<helper> |
| `EMPTY_EDIT` | control.py:668 | control.py:<helper> |
| `EMPTY_UPDATE` | artifacts.py:1492 | artifacts.py:put_git_state '/runs/{runId}/git-state' |
| `ENGINE_BREAKER_COOLDOWN_SECONDS` | engine_runtime.py:174 | engine_runtime.py:<helper> |
| `ENGINE_BREAKER_THRESHOLD` | engine_runtime.py:169 | engine_runtime.py:<helper> |
| `ENGINE_LIVE_MODE` | live_mode.py:41 | live_mode.py:<helper> |
| `ENGINE_MAX_CONCURRENCY` | engine_runtime.py:107 | engine_runtime.py:<helper> |
| `ENGINE_RUN_TIMEOUT_SECONDS` | engine_runtime.py:113 | engine_runtime.py:<helper> |
| `ENVIRONMENT_INVALID` | deployments.py:142 | deployments.py:request_deployment '/runs/{runId}/deployments' |
| `ERASURE_ON_HOLD` | erasure.py:114 | erasure.py:erase_account '/erasure' |
| `ESCALATION` | policy.py:802, policy.py:855, policy.py:1095 | policy.py:assign_role '/policy/orgs/{org_id}/assignments', policy.py:emergency_approve '/policy/orgs/{org_id}/emergency/{gid}/approve', policy.py:put_role '/policy/orgs/{org_id}/roles/{name}' |
| `EVENT_CAP_REACHED` | runner_api.py:969 | runner_api.py:post_job_events '/runner/jobs/{run_id}/events' |
| `EVIDENCE_LIMIT` | execution.py:1288 | execution.py:<helper> |
| `EVIDENCE_REQUIRED` | execution.py:1220 | execution.py:<helper> |
| `EXECUTION_LIMIT_EXCEEDED` | execution.py:71 | execution.py:<helper> |
| `EXECUTION_UNAVAILABLE` | execution.py:177 | execution.py:<helper> |
| `EXPIRED` | collab.py:1150 | collab.py:<helper> |
| `EXPORT_CORRUPT` | exports.py:948 | exports.py:<helper> |
| `EXPORT_EXPIRED` | exports.py:940, exports.py:946 | exports.py:<helper> |
| `EXPORT_FAILED` | exports.py:844 | exports.py:<helper> |
| `EXPORT_NOT_FOUND` | exports.py:926, exports.py:936 | exports.py:<helper> |
| `EXPORT_TOO_LARGE` | exports.py:825 | exports.py:<helper> |
| `EXPORT_UNAVAILABLE` | exports.py:942 | exports.py:<helper> |
| `EXPORT_UNAVAILABLE_DB` | exports.py:1447 | exports.py:<helper> |
| `FEATURE_OFF` | scheduler_proposal.py:57 | scheduler_proposal.py:<helper> |
| `FORBIDDEN` | agents.py:183, agents.py:188, api_keys.py:107, api_keys.py:196, app.py:920, app.py:977, approval_rendering.py:109, approval_rendering.py:137, billing.py:421, invites.py:154, invites.py:316, memory_api.py:82 … | agents.py:<helper>, api_keys.py:mint_key '/keys', api_keys.py:revoke_key '/keys/{key_id}', app.py:export_audit_pack '/audit/pack', app.py:verify_audit '/audit/verify', approval_rendering.py:get_member_rendering '/teams/{team_id}/members/{user_id}/rendering', approval_rendering.py:put_member_rendering '/teams/{team_id}/members/{user_id}/rendering', billing.py:update_billing_plan '/billing/plan' … |
| `GIT_STATE_MISSING` | artifacts.py:1636 | artifacts.py:<helper> |
| `HANDOFF_DECIDED` | collab.py:781 | collab.py:<helper> |
| `HANDOFF_PENDING` | collab.py:751 | collab.py:<helper> |
| `HARNESS_AGENT_ALLOW_SELF_APPROVAL` | agents.py:34 | agents.py:<helper> |
| `HARNESS_AGENT_UNAVAILABLE_MODELS` | agent_tree.py:62 | agent_tree.py:<helper> |
| `HARNESS_ALLOW_SELF_APPROVAL` | collab.py:92, plans.py:1314 | collab.py:<helper>, plans.py:<helper> |
| `HARNESS_APPROVAL_TTL_SECONDS` | collab.py:59 | collab.py:<helper> |
| `HARNESS_APP_URL` | notifications.py:884 | notifications.py:<helper> |
| `HARNESS_ARTIFACT_MAX_BYTES` | artifacts.py:556 | artifacts.py:upload_artifact '/runs/{runId}/artifacts' |
| `HARNESS_ARTIFACT_RETENTION_DAYS` | artifacts.py:449 | artifacts.py:<helper> |
| `HARNESS_ARTIFACT_ROOT` | artifact_store.py:39 | artifact_store.py:<helper> |
| `HARNESS_ARTIFACT_RUN_MAX_BYTES` | artifacts.py:442 | artifacts.py:<helper> |
| `HARNESS_ARTIFACT_RUN_MAX_COUNT` | artifacts.py:440 | artifacts.py:<helper> |
| `HARNESS_AUTHZ_TEST_MODE` | authz.py:40 | authz.py:<helper> |
| `HARNESS_BILLING` | billing.py:137, stripe_adapter.py:222 | billing.py:<helper>, stripe_adapter.py:<helper> |
| `HARNESS_BOUNDARY_SWEEP_SECONDS` | worker_daemon.py:275 | worker_daemon.py:<helper> |
| `HARNESS_BROWSER_GATE` | engine.py:258 | engine.py:<helper> |
| `HARNESS_CHECKPOINT_ROOT` | run_checkpoints.py:49 | run_checkpoints.py:<helper> |
| `HARNESS_CONTROL_DISCONNECT_SECONDS` | control.py:39 | control.py:<helper> |
| `HARNESS_CONTROL_LEASE_SECONDS` | collab.py:297 | collab.py:<helper> |
| `HARNESS_CSP_ENFORCE` | security_headers.py:71 | security_headers.py:<helper> |
| `HARNESS_CSP_EXTRA_ORIGINS` | security_headers.py:121 | security_headers.py:<helper> |
| `HARNESS_DENIAL_RUN_LIMIT` | loop_guard.py:124 | loop_guard.py:<helper> |
| `HARNESS_DENIAL_WINDOW_LIMIT` | loop_guard.py:129 | loop_guard.py:<helper> |
| `HARNESS_DIFFSTORE_ROOT` | diffstore.py:35 | diffstore.py:<helper> |
| `HARNESS_EGRESS_PROXY_CONTAINER` | container_runtime.py:19 | container_runtime.py:<helper> |
| `HARNESS_ENGINE_CONFINEMENT` | confine.py:35 | confine.py:<helper> |
| `HARNESS_ENGINE_IMAGE` | container_runtime.py:67 | container_runtime.py:<helper> |
| `HARNESS_ENGINE_ISOLATED` | engine.py:556 | engine.py:<helper> |
| `HARNESS_ENGINE_TIMEOUT_SECONDS` | engine.py:862, engine.py:1004 | engine.py:<helper> |
| `HARNESS_ENGINE_WORKER_MODULE` | engine.py:782 | engine.py:<helper> |
| `HARNESS_EXPORT_DIR` | exports.py:152 | exports.py:<helper> |
| `HARNESS_EXPORT_MAX_BYTES` | exports.py:139 | exports.py:<helper> |
| `HARNESS_EXPORT_MAX_RECORDS` | exports.py:143 | exports.py:<helper> |
| `HARNESS_EXPORT_TTL_SECONDS` | exports.py:147 | exports.py:<helper> |
| `HARNESS_GITHUB_URL` | verdict_post.py:154 | verdict_post.py:<helper> |
| `HARNESS_GOAL_IMAGES` | goal_images.py:106 | goal_images.py:<helper> |
| `HARNESS_GOAL_IMAGE_MAX_BYTES` | goal_images.py:98 | goal_images.py:<helper> |
| `HARNESS_GOAL_IMAGE_MAX_COUNT` | goal_images.py:99 | goal_images.py:<helper> |
| `HARNESS_GOAL_IMAGE_TOTAL_BYTES` | goal_images.py:100 | goal_images.py:<helper> |
| `HARNESS_IMAGE_GATE` | engine.py:284 | engine.py:<helper> |
| `HARNESS_IMAGE_TAG` | audit_pack.py:191 | audit_pack.py:<helper> |
| `HARNESS_LOOP_REPEAT_LIMIT` | loop_guard.py:50 | loop_guard.py:<helper> |
| `HARNESS_MAINTENANCE_MODE` | api.py:126 | api.py:<helper> |
| `HARNESS_MAX_WORKSPACES_PER_TEAM` | workspaces.py:57 | workspaces.py:<helper> |
| `HARNESS_MODELS_URL` | model_client.py:25 | model_client.py:<helper> |
| `HARNESS_NOTIFY_DEDUPE_DAYS` | notify.py:360 | notify.py:<helper> |
| `HARNESS_NOTIFY_EMAIL` | notifier.py:610 | notifier.py:<helper> |
| `HARNESS_NOTIFY_GROUP_SECONDS` | notify.py:59 | notify.py:<helper> |
| `HARNESS_NOTIFY_RETENTION_DAYS` | notify.py:359 | notify.py:<helper> |
| `HARNESS_PILOT_TEAMS` | collab.py:80 | collab.py:<helper> |
| `HARNESS_PLAN_APPROVAL_TTL_SECONDS` | state_machine.py:93 | state_machine.py:<helper> |
| `HARNESS_REPO_CONTEXT` | engine.py:1174 | engine.py:<helper> |
| `HARNESS_RETENTION_DAYS` | retention.py:37 | retention.py:<helper> |
| `HARNESS_REVIEW_URL` | verdict_post.py:155 | verdict_post.py:<helper> |
| `HARNESS_RISK_ENVELOPES` | approval_copy.py:90 | approval_copy.py:<helper> |
| `HARNESS_RUNS_BIND` | confine.py:275 | confine.py:<helper> |
| `HARNESS_RUNS_ROOT` | confine.py:273 | confine.py:<helper> |
| `HARNESS_RUNS_VOLUME` | confine.py:272 | confine.py:<helper> |
| `HARNESS_SANDBOX_PROXY_URL` | confine.py:49 | confine.py:<helper> |
| `HARNESS_SDK_MAX_TOKENS` | engine.py:474 | engine.py:<helper> |
| `HARNESS_SEARCH_AUTO_SYNC_SECONDS` | search.py:949, search.py:1126 | search.py:<helper> |
| `HARNESS_SEARCH_ENGINE` | search.py:842 | search.py:<helper> |
| `HARNESS_SEARCH_OVERLAP_SECONDS` | search.py:699, search.py:1134 | search.py:<helper> |
| `HARNESS_SEARCH_SCAN_BUDGET` | search.py:994 | search.py:<helper> |
| `HARNESS_SESSION_RETENTION_DAYS` | sessions.py:58 | sessions.py:<helper> |
| `HARNESS_SHELL_GATE` | engine.py:206 | engine.py:<helper> |
| `HARNESS_SIEM_ALLOWED_HOSTS` | siem_sink.py:92 | siem_sink.py:<helper> |
| `HARNESS_SIEM_POLL_SECONDS` | siem_sink.py:614, siem_worker.py:27 | siem_sink.py:<helper>, siem_worker.py:<helper> |
| `HARNESS_SKILLS_ROOT` | skills.py:40 | skills.py:<helper> |
| `HARNESS_SUBAGENTS` | delegation.py:60 | delegation.py:<helper> |
| `HARNESS_SUBSTANTIAL_LINES` | staging.py:33 | staging.py:<helper> |
| `HARNESS_TEAM_BUDGET_WARN_PCT` | billing.py:401, budget.py:102 | billing.py:<helper>, budget.py:<helper> |
| `HARNESS_TLS_ENABLED` | security_headers.py:107 | security_headers.py:<helper> |
| `HARNESS_VERIFICATION_FIRST` | service.py:2969 | service.py:<helper> |
| `HARNESS_VISION_MODELS` | goal_images.py:118 | goal_images.py:<helper> |
| `HARNESS_VISUAL_MAX_BYTES` | visuals.py:48 | visuals.py:<helper> |
| `HARNESS_WEBHOOK_ALLOWED_HOSTS` | webhooks.py:165 | webhooks.py:<helper> |
| `HARNESS_WEBHOOK_POLL_SECONDS` | webhook_worker.py:23 | webhook_worker.py:<helper> |
| `HARNESS_WEB_GATE` | engine.py:234 | engine.py:<helper> |
| `HARNESS_WEB_PROXY_URL` | engine.py:242, engine.py:267 | engine.py:<helper> |
| `HARNESS_WORKER_DAEMON_BIND` | worker_daemon.py:283 | worker_daemon.py:<helper> |
| `HARNESS_WORKER_DAEMON_TOKEN` | engine.py:68 | engine.py:<helper> |
| `HARNESS_WORKER_DAEMON_URL` | engine.py:66 | engine.py:<helper> |
| `HARNESS_WORKSPACE_ALLOWED_RESIDENCY` | workspaces.py:51 | workspaces.py:<helper> |
| `HARNESS_WORKSPACE_SEED` | engine.py:639 | engine.py:<helper> |
| `HEARTBEAT_TIMEOUT_SECONDS` | run_queue.py:40 | run_queue.py:<helper> |
| `ILLEGAL_STATE` | agents.py:314, notifications.py:416, sessions.py:186, workspaces.py:203 | agents.py:new_version '/{agent_id}', notifications.py:<helper>, sessions.py:<helper>, workspaces.py:<helper> |
| `ILLEGAL_TRANSITION` | agent_tree.py:92, agent_tree.py:729, agent_tree.py:828, agents.py:337, agents.py:353, sessions.py:877, sessions.py:905, workspaces.py:879, workspaces.py:899 | agent_tree.py:<helper>, agent_tree.py:reassign '/runs/{runId}/agents/{assignmentId}/reassign', agent_tree.py:resume '/runs/{runId}/agents/{assignmentId}/resume', agents.py:<helper>, sessions.py:<helper>, workspaces.py:<helper> |
| `INFO` | logging_utils.py:133, siem_worker.py:53, webhook_worker.py:38 | logging_utils.py:<helper>, siem_worker.py:<helper>, webhook_worker.py:<helper> |
| `INTENT_CONFLICT` | control.py:855 | control.py:<helper> |
| `INTERNAL_ERROR` | envelope_middleware.py:169 | envelope_middleware.py:<helper> |
| `INVALID_CODE` | policy.py:561 | policy.py:stepup_verify '/stepup/verify' |
| `INVALID_DOMAIN` | orgs.py:615 | orgs.py:patch_org '/{org_id}' |
| `INVALID_EVENT_TYPES` | webhooks.py:312 | webhooks.py:create_webhook '' |
| `INVALID_QUIET_HOURS` | notifications.py:654 | notifications.py:put_preferences '/preferences' |
| `INVALID_SCOPE` | orgs.py:1185 | orgs.py:create_service_identity '/{org_id}/service-identities' |
| `INVALID_SIEM_URL` | siem_sink.py:175 | siem_sink.py:<helper> |
| `INVALID_SIGNATURE` | stripe_adapter.py:484 | stripe_adapter.py:billing_webhook '/billing/webhook' |
| `INVALID_STATE` | plan_gate.py:343, plan_gate.py:397, plan_gate.py:477, plan_gate.py:520, plans.py:1434, plans.py:1448 | plan_gate.py:approve_plan '/plans/{planId}/approve', plan_gate.py:propose_plan '/plans', plan_gate.py:reject_plan '/plans/{planId}/reject', plan_gate.py:start_run '/runs/{runId}/start', plans.py:<helper> |
| `INVALID_TIMEZONE` | notifications.py:646 | notifications.py:put_preferences '/preferences' |
| `INVALID_WEBHOOK_URL` | webhooks.py:169 | webhooks.py:<helper> |
| `INVITE_ALREADY_REDEEMED` | invites.py:417, invites.py:462 | invites.py:<helper>, invites.py:resend_invite '/teams/{team_id}/invites/{invite_id}/resend' |
| `INVITE_EXPIRED` | invites.py:421, invites.py:471, orgs.py:364 | invites.py:<helper>, invites.py:resend_invite '/teams/{team_id}/invites/{invite_id}/resend', orgs.py:accept_invite '/invites/accept' |
| `INVITE_IDENTITY_MISMATCH` | invites.py:480 | invites.py:<helper> |
| `INVITE_NOT_FOUND` | invites.py:458 | invites.py:<helper> |
| `INVITE_REDEEMED` | orgs.py:362, orgs.py:386 | orgs.py:accept_invite '/invites/accept' |
| `INVITE_REVOKED` | invites.py:412, invites.py:468, orgs.py:360 | invites.py:<helper>, invites.py:resend_invite '/teams/{team_id}/invites/{invite_id}/resend', orgs.py:accept_invite '/invites/accept' |
| `JOB_NOT_LEASED` | runner_api.py:782, runner_api.py:1194, runner_api.py:1246 | runner_api.py:<helper>, runner_api.py:finish_job '/runner/jobs/{run_id}/finish', runner_api.py:heartbeat_job '/runner/jobs/{run_id}/heartbeat' |
| `JOB_NOT_OFFERED` | runner_api.py:1126 | runner_api.py:claim_job '/runner/jobs/{run_id}/claim' |
| `JOB_TAKEN` | runner_api.py:571, runner_api.py:594 | runner_api.py:assign_job '/team-runners/{runner_id}/jobs' |
| `LAST_ADMIN` | teams_api.py:157, teams_api.py:225 | teams_api.py:change_member_role '/teams/{team_id}/members/{user_id}', teams_api.py:remove_member '/teams/{team_id}/members/{user_id}' |
| `LAST_OWNER` | orgs.py:483, orgs.py:848, orgs.py:905, workspaces.py:720 | orgs.py:change_role '/{org_id}/members/{user_id}', orgs.py:delete_my_identity '/me/identity', orgs.py:remove_member '/{org_id}/members/{user_id}', workspaces.py:<helper> |
| `LEADER_CHANGED` | collab.py:561, collab.py:793, control.py:182, control.py:209 | collab.py:<helper>, control.py:<helper> |
| `LEADER_EXISTS` | collab.py:548, collab.py:551, collab.py:597, collab.py:608 | collab.py:<helper> |
| `LEADER_MUST_HAND_OFF` | participation.py:37 | participation.py:<helper> |
| `LEADER_MUST_PARTICIPATE` | sessions.py:564 | sessions.py:put_member '/{sid}/members/{ref}' |
| `LEADER_NOT_ELIGIBLE` | sessions.py:762 | sessions.py:update_session '/{sid}' |
| `LEASE_EXPIRED` | control.py:427 | control.py:<helper> |
| `LEASE_HELD` | control.py:192, control.py:392, control.py:411 | control.py:<helper> |
| `LEASE_LOST` | runner_api.py:1211, runner_api.py:1272 | runner_api.py:finish_job '/runner/jobs/{run_id}/finish', runner_api.py:heartbeat_job '/runner/jobs/{run_id}/heartbeat' |
| `LIMIT_EXCEEDED` | scim.py:320, siem_sink.py:239 | scim.py:create_scim_token '/teams/{team_id}/scim/tokens', siem_sink.py:create_sink '' |
| `MEMBER_LIMIT_REACHED` | sessions.py:472 | sessions.py:<helper> |
| `MEMORY_TOO_LARGE` | memory_api.py:153 | memory_api.py:create_memory '/projects/{project_id}/memory' |
| `MFA_REQUIRED` | orgs.py:234 | orgs.py:<helper> |
| `MUTE_CONFLICT` | notifications.py:777 | notifications.py:mute '/mute' |
| `NAME_TAKEN` | agents.py:251, runner_api.py:378, skills_api.py:267, workspaces.py:484, workspaces.py:579 | agents.py:register '', runner_api.py:register_runner '/team-runners', skills_api.py:create_skill '/teams/{team_id}/skills', workspaces.py:create_workspace '', workspaces.py:update_workspace '/{ws_id}' |
| `NOTE_REQUIRED` | assignment_plan.py:183 | assignment_plan.py:review '/projects/{projectId}/assignment-plans/{version}/review' |
| `NOTHING_TO_DEPLOY` | deployments.py:150 | deployments.py:request_deployment '/runs/{runId}/deployments' |
| `NOT_AMENDABLE` | collab.py:1081 | collab.py:<helper> |
| `NOT_APPROVED` | collab.py:1193 | collab.py:<helper> |
| `NOT_ARTIFACT_OWNER` | artifacts.py:634 | artifacts.py:delete_artifact '/runs/{runId}/artifacts/{artifactId}' |
| `NOT_AUTHOR` | discussion.py:652, discussion.py:749 | discussion.py:<helper> |
| `NOT_A_TEAM_MEMBER` | sessions.py:520, workspaces.py:695 | sessions.py:add_member '/{sid}/members', workspaces.py:put_member '/{ws_id}/members/{user_id}' |
| `NOT_EXECUTING` | collab.py:1223 | collab.py:<helper> |
| `NOT_FOUND` | agent_tree.py:127, agent_tree.py:310, agent_tree.py:318, agents.py:195, api.py:382, api_keys.py:161, api_keys.py:208, app.py:150, approval_rendering.py:111, approval_rendering.py:119, approval_rendering.py:139, approval_rendering.py:147 … | agent_tree.py:<helper>, agents.py:<helper>, api.py:<helper>, api_keys.py:list_keys '/keys', api_keys.py:revoke_key '/keys/{key_id}', app.py:<helper>, approval_rendering.py:get_member_rendering '/teams/{team_id}/members/{user_id}/rendering', approval_rendering.py:put_member_rendering '/teams/{team_id}/members/{user_id}/rendering' … |
| `NOT_LEADER` | collab.py:472 | collab.py:<helper> |
| `NOT_PARTICIPANT` | collab.py:638, collab.py:906, control.py:820, participation.py:110, participation.py:136, participation.py:255, presence.py:330 | collab.py:<helper>, control.py:<helper>, participation.py:<helper>, participation.py:observe '/runs/{runId}/participation/observe', participation.py:participate '/runs/{runId}/participation/participate', presence.py:heartbeat '/runs/{runId}/presence/heartbeat' |
| `NOT_PENDING` | collab.py:1153, control.py:589, control.py:595, control.py:627, exports.py:1349, exports.py:1368, exports.py:1380 | collab.py:<helper>, control.py:<helper>, exports.py:<helper> |
| `NOT_QUEUED` | runner_api.py:576, runner_api.py:1149 | runner_api.py:assign_job '/team-runners/{runner_id}/jobs', runner_api.py:claim_job '/runner/jobs/{run_id}/claim' |
| `NOT_REQUESTER` | collab.py:1062, control.py:585 | collab.py:<helper>, control.py:<helper> |
| `NOT_REVIEWED` | skills_api.py:355, skills_api.py:391 | skills_api.py:disable_skill '/teams/{team_id}/skills/{name}/disable', skills_api.py:enable_skill '/teams/{team_id}/skills/{name}/enable' |
| `NO_BASE` | plans.py:986 | plans.py:<helper> |
| `NO_CHANGE` | plans.py:1253 | plans.py:<helper> |
| `NO_CHANGES` | review_summary.py:280 | review_summary.py:<helper> |
| `NO_COMMANDS` | runner_api.py:807 | runner_api.py:<helper> |
| `NO_HOLDER` | control.py:482 | control.py:<helper> |
| `NO_REPORT` | execution.py:1544 | execution.py:<helper> |
| `NO_TESTS_RUN` | review_summary.py:257 | review_summary.py:<helper> |
| `ORGANIZATION_EXECUTION_DISABLED` | org_execution_gate.py:19 | org_execution_gate.py:<helper> |
| `OWNER_CANNOT_LEAVE` | sessions.py:591 | sessions.py:remove_member '/{sid}/members/{ref}' |
| `OWNER_NOT_IN_TEAM` | plans.py:691 | plans.py:<helper> |
| `OWNER_ROLE_FIXED` | sessions.py:560 | sessions.py:put_member '/{sid}/members/{ref}' |
| `PARENT_NOT_ACTIVE` | agent_tree.py:721 | agent_tree.py:resume '/runs/{runId}/agents/{assignmentId}/resume' |
| `PARENT_NOT_IN_SESSION` | sessions.py:337 | sessions.py:link_run '/{sid}/runs' |
| `PARENT_UNAVAILABLE` | discussion.py:589 | discussion.py:<helper> |
| `PATCH_TOO_LARGE` | plans.py:1249 | plans.py:<helper> |
| `PATH` | confine.py:108 | confine.py:<helper> |
| `PLANNING_UNAVAILABLE` | assignment_plan.py:79 | assignment_plan.py:<helper> |
| `PLANS_UNAVAILABLE` | plans.py:205 | plans.py:<helper> |
| `PLAN_ALREADY_DECIDED` | plan_gate.py:65, plans.py:1446 | plan_gate.py:<helper>, plans.py:<helper> |
| `PLAN_DECIDED` | assignment_plan.py:179 | assignment_plan.py:review '/projects/{projectId}/assignment-plans/{version}/review' |
| `PLAN_LOCKED` | plans.py:517, plans.py:1417 | plans.py:<helper> |
| `PLAN_NOT_APPROVED` | plan_gate.py:515, runner_api.py:804 | plan_gate.py:start_run '/runs/{runId}/start', runner_api.py:<helper> |
| `PLAN_REQUIRED` | sso.py:369 | sso.py:<helper> |
| `PLAN_TOO_LARGE` | plans.py:281, runner_api.py:809 | plans.py:<helper>, runner_api.py:<helper> |
| `POST` | engine.py:714, engine.py:1007, engine.py:1063, service.py:2691, stripe_adapter.py:203 | engine.py:<helper>, service.py:<helper>, stripe_adapter.py:<helper> |
| `PRESENCE_DISABLED` | presence.py:322 | presence.py:heartbeat '/runs/{runId}/presence/heartbeat' |
| `PRESENCE_UNAVAILABLE` | presence.py:66 | presence.py:<helper> |
| `PREVIEW_UNAVAILABLE` | artifacts.py:728 | artifacts.py:<helper> |
| `PROJECT_ALREADY_LINKED` | workspaces.py:772 | workspaces.py:link_project '/{ws_id}/projects' |
| `QUEUE_FULL` | control.py:521 | control.py:<helper> |
| `QUEUE_ORDER` | control.py:400 | control.py:<helper> |
| `QUOTA_EXCEEDED` | workspaces.py:456 | workspaces.py:create_workspace '' |
| `RATE_LIMITED` | eventbus.py:918, ratelimit.py:510 | eventbus.py:<helper>, ratelimit.py:<helper> |
| `REASON_REQUIRED` | collab.py:632, control.py:478, discussion.py:765, exports.py:1339 | collab.py:<helper>, control.py:<helper>, discussion.py:<helper>, exports.py:<helper> |
| `REPLAY_MAX_EVENTS` | eventbus.py:33 | eventbus.py:<helper> |
| `REPLAY_REJECTED` | runner_api.py:239 | runner_api.py:<helper> |
| `REPLY_TOO_DEEP` | discussion.py:593 | discussion.py:<helper> |
| `REPORT_CONFLICT` | execution.py:1476 | execution.py:<helper> |
| `REPO_MISMATCH` | artifacts.py:1502 | artifacts.py:put_git_state '/runs/{runId}/git-state' |
| `REQUEST_ID_REUSED` | artifacts.py:401, artifacts.py:1698, visuals.py:359 | artifacts.py:<helper>, artifacts.py:merge_approval '/runs/{runId}/merge-approval', visuals.py:attach_visual '/runs/{runId}/visuals' |
| `RETENTION_DAYS` | orgs.py:626 | orgs.py:patch_org '/{org_id}' |
| `RETENTION_LIMIT` | orgs.py:628, orgs.py:634 | orgs.py:patch_org '/{org_id}' |
| `RETENTION_NOT_ELAPSED` | sessions.py:963 | sessions.py:purge_session '/{sid}/purge' |
| `REVISION_UNKNOWN` | deployments.py:154 | deployments.py:request_deployment '/runs/{runId}/deployments' |
| `ROLE_CHANGED` | participation.py:123, participation.py:149 | participation.py:observe '/runs/{runId}/participation/observe', participation.py:participate '/runs/{runId}/participation/participate' |
| `ROLE_DENIED` | agent_tree.py:129, api.py:396, assignment_plan.py:92, collab.py:542, control.py:78, control.py:475, demo.py:140, discussion.py:171, discussion.py:1213, exports.py:721, exports.py:908, exports.py:922 … | agent_tree.py:<helper>, api.py:<helper>, assignment_plan.py:<helper>, collab.py:<helper>, control.py:<helper>, demo.py:<helper>, discussion.py:<helper>, discussion.py:discussion_settings_put '/discussion-settings' … |
| `RS256` | sso.py:87 | sso.py:<helper> |
| `RULES_TOO_LARGE` | rules_api.py:129 | rules_api.py:save_rules '/projects/{project_id}/rules' |
| `RUNNER_REVOKED` | runner_api.py:477, runner_api.py:526 | runner_api.py:assign_job '/team-runners/{runner_id}/jobs', runner_api.py:rotate_runner '/team-runners/{runner_id}/rotate' |
| `RUN_ABANDONED` | execution.py:72 | execution.py:<helper> |
| `RUN_ALREADY_FINISHED` | execution.py:1977 | execution.py:<helper> |
| `RUN_ALREADY_LINKED` | sessions.py:326, sessions.py:355 | sessions.py:link_run '/{sid}/runs' |
| `RUN_HAS_CHILDREN` | sessions.py:369 | sessions.py:unlink_run '/{sid}/runs/{run_id}' |
| `RUN_NOT_COMPLETED` | review_summary.py:226 | review_summary.py:<helper> |
| `RUN_NOT_EXECUTING` | runner_api.py:927, runner_api.py:966 | runner_api.py:job_spec '/runner/jobs/{run_id}/spec', runner_api.py:post_job_events '/runner/jobs/{run_id}/events' |
| `RUN_NOT_RESUMABLE` | execution.py:1687 | execution.py:<helper> |
| `SCHEDULER_UNAVAILABLE` | scheduler_proposal.py:80 | scheduler_proposal.py:<helper> |
| `SCOPE_READ_ONLY` | discussion.py:297 | discussion.py:<helper> |
| `SCOPE_UNBINDABLE` | delegation.py:144 | delegation.py:delegate '/runs/{runId}/delegations' |
| `SEARCH_UNAVAILABLE` | search.py:1176, search.py:1197 | search.py:search_route '/search', search.py:search_status_route '/search/status' |
| `SECOND_APPROVER_REQUIRED` | policy.py:727 | policy.py:<helper> |
| `SELF_ACCEPT_FORBIDDEN` | execution.py:1560 | execution.py:<helper> |
| `SELF_APPROVAL` | agents.py:340, collab.py:1118, plans.py:1333, policy.py:1087 | agents.py:<helper>, collab.py:<helper>, plans.py:<helper>, policy.py:emergency_approve '/policy/orgs/{org_id}/emergency/{gid}/approve' |
| `SELF_DECISION` | exports.py:1333 | exports.py:<helper> |
| `SELF_HANDOFF` | collab.py:708 | collab.py:<helper> |
| `SELF_REMOVAL` | teams_api.py:162 | teams_api.py:remove_member '/teams/{team_id}/members/{user_id}' |
| `SELF_TRANSFER` | control.py:469, sessions.py:1006 | control.py:<helper>, sessions.py:transfer_owner '/{sid}/owner' |
| `SERVICE_NOT_CONFIGURED` | demo.py:365, plan_gate.py:88 | demo.py:seed_demo '/demo/seed', plan_gate.py:<helper> |
| `SESSION_FULL` | collab.py:492, participation.py:36 | collab.py:<helper>, participation.py:<helper> |
| `SESSION_HAS_ACTIVE_RUNS` | sessions.py:897 | sessions.py:<helper> |
| `SESSION_NOT_ACTIVE` | execution.py:1730, session_gate.py:31, sessions.py:328, sessions.py:346 | execution.py:<helper>, session_gate.py:<helper>, sessions.py:link_run '/{sid}/runs' |
| `SESSION_NOT_ARCHIVED` | sessions.py:876 | sessions.py:<helper> |
| `SESSION_NOT_DELETED` | sessions.py:955 | sessions.py:purge_session '/{sid}/purge' |
| `SHARE_BLOCKED` | shares.py:289 | shares.py:open_share '/shares/{token}' |
| `SHARE_EXPIRED` | shares.py:269 | shares.py:open_share '/shares/{token}' |
| `SHARE_LINK_TTL_SECONDS` | shares.py:45 | shares.py:<helper> |
| `SHARE_REFUSED` | shares.py:130 | shares.py:create_share '/runs/{runId}/artifacts/{artifactId}/share' |
| `SKILL_TOO_LARGE` | skills_api.py:247 | skills_api.py:create_skill '/teams/{team_id}/skills' |
| `SLOW_CONSUMER` | eventbus.py:892 | eventbus.py:<helper> |
| `SLUG_TAKEN` | orgs.py:533 | orgs.py:create_org '' |
| `SOLE_ADMIN` | erasure.py:98 | erasure.py:erase_account '/erasure' |
| `SSO_EMAIL_MISSING` | sso.py:795 | sso.py:sso_complete '/auth/sso/complete' |
| `SSO_EMAIL_NOT_MEMBER` | sso.py:810 | sso.py:sso_complete '/auth/sso/complete' |
| `SSO_IDP_INVALID` | sso.py:789 | sso.py:sso_complete '/auth/sso/complete' |
| `SSO_IDP_UNREACHABLE` | sso.py:752 | sso.py:sso_complete '/auth/sso/complete' |
| `SSO_NOT_CONFIGURED` | sso.py:600, sso.py:711 | sso.py:sso_complete '/auth/sso/complete', sso.py:sso_start '/auth/sso/start' |
| `SSO_REQUIRED` | orgs.py:232 | orgs.py:<helper> |
| `SSO_SECRET_UNREADABLE` | sso.py:612, sso.py:727 | sso.py:sso_complete '/auth/sso/complete', sso.py:sso_start '/auth/sso/start' |
| `SSO_STATE_INVALID` | sso.py:687, sso.py:703 | sso.py:<helper>, sso.py:sso_complete '/auth/sso/complete' |
| `SSO_TOKEN_EXCHANGE_FAILED` | sso.py:759, sso.py:769 | sso.py:sso_complete '/auth/sso/complete' |
| `STAGING_MISMATCH` | api.py:1402 | api.py:collab_apply_staged '/runs/{runId}/approvals/{approvalId}/apply' |
| `STALE_CLIENT_STATE` | delivery.py:177, sessions.py:1002, sessions.py:1019 | delivery.py:<helper>, sessions.py:transfer_owner '/{sid}/owner' |
| `STALE_COMMENT_VERSION` | discussion.py:657, discussion.py:694, discussion.py:755, discussion.py:777, discussion.py:787, discussion.py:848 | discussion.py:<helper> |
| `STALE_EDIT` | plans.py:1340, plans.py:1366 | plans.py:<helper> |
| `STALE_INTENT_VERSION` | control.py:782, control.py:848, control.py:953 | control.py:<helper> |
| `STALE_REPORT` | execution.py:1550 | execution.py:<helper> |
| `STALE_REQUEST` | runner_api.py:221, runner_api.py:227 | runner_api.py:<helper> |
| `STALE_VERSION` | assignment_plan.py:142, assignment_plan.py:177, execution.py:602, execution.py:628, execution.py:642, execution.py:859, plans.py:1422 | assignment_plan.py:<helper>, assignment_plan.py:review '/projects/{projectId}/assignment-plans/{version}/review', execution.py:<helper>, plans.py:<helper> |
| `STEPUP_REQUIRED` | policy.py:480 | policy.py:<helper> |
| `STRIPE_API_BASE` | stripe_adapter.py:158 | stripe_adapter.py:<helper> |
| `STRIPE_API_KEY` | billing.py:150, stripe_adapter.py:224 | billing.py:<helper>, stripe_adapter.py:<helper> |
| `STRIPE_ERROR` | stripe_adapter.py:459 | stripe_adapter.py:create_checkout_session '/billing/checkout-session' |
| `STRIPE_WEBHOOK_SECRET` | stripe_adapter.py:472 | stripe_adapter.py:billing_webhook '/billing/webhook' |
| `SUBAGENTS_DISABLED` | delegation.py:132 | delegation.py:delegate '/runs/{runId}/delegations' |
| `SUBTASK_BLOCKED` | execution.py:971, execution.py:1200 | execution.py:<helper> |
| `SUBTASK_CLOSED` | execution.py:1067, execution.py:1198 | execution.py:<helper> |
| `SUBTASK_DONE` | execution.py:954 | execution.py:<helper> |
| `SUBTASK_LIMIT` | execution.py:897 | execution.py:<helper> |
| `SUBTASK_NOT_FOUND` | execution.py:850 | execution.py:<helper> |
| `TEAM_ALREADY_LINKED` | orgs.py:1078 | orgs.py:link_team '/{org_id}/teams' |
| `TEST_RESULT_UNKNOWN` | review_summary.py:260 | review_summary.py:<helper> |
| `TITLE_REQUIRED` | delegation.py:142 | delegation.py:delegate '/runs/{runId}/delegations' |
| `TMPDIR` | artifact_store.py:42, diffstore.py:38 | artifact_store.py:<helper>, diffstore.py:<helper> |
| `TOOL_CALLS_NOT_SURFACED` | review_summary.py:231 | review_summary.py:<helper> |
| `TOOL_CALL_LIMIT` | runner_api.py:1033 | runner_api.py:post_job_events '/runner/jobs/{run_id}/events' |
| `TOOL_NOT_IN_SCOPE` | agent_tree.py:940 | agent_tree.py:record_tool_call '/runs/{runId}/agents/{assignmentId}/tool-calls' |
| `TOO_MANY_COMMENTS` | plans.py:1065 | plans.py:<helper> |
| `TOO_MANY_DEPENDENCIES` | execution.py:700 | execution.py:<helper> |
| `TOO_MANY_DEVICES` | presence.py:360 | presence.py:heartbeat '/runs/{runId}/presence/heartbeat' |
| `TOO_MANY_EDITS` | plans.py:1246 | plans.py:<helper> |
| `TOO_MANY_VERSIONS` | plans.py:841 | plans.py:<helper> |
| `UNAUTHENTICATED` | orgs.py:452 | orgs.py:service_whoami '/service/whoami' |
| `UNAUTHORIZED` | runner_api.py:190, runner_api.py:195, runner_api.py:202, runner_api.py:207, runner_api.py:214 | runner_api.py:<helper> |
| `UNKNOWN_CALL` | runner_api.py:1003 | runner_api.py:post_job_events '/runner/jobs/{run_id}/events' |
| `UNRECONCILED_SIDE_EFFECTS` | execution.py:1721 | execution.py:<helper> |
| `USAGE_UNAVAILABLE` | review_summary.py:270 | review_summary.py:<helper> |
| `VALIDATION_ERROR` | agent_tree.py:188, agent_tree.py:193, agent_tree.py:871, agents.py:61, agents.py:71, agents.py:74, agents.py:84, agents.py:124, agents.py:128, agents.py:131, agents.py:134, agents.py:242 … | agent_tree.py:<helper>, agent_tree.py:record_tool_call '/runs/{runId}/agents/{assignmentId}/tool-calls', agents.py:<helper>, agents.py:list_agents '', agents.py:new_version '/{agent_id}', agents.py:register '', api_keys.py:mint_key '/keys', app.py:export_audit '/audit/export' … |
| `VERSION_CONFLICT` | agents.py:277, notifications.py:570, notifications.py:595, notifications.py:604, plans.py:700, plans.py:790, plans.py:909, plans.py:922, policy.py:628, policy.py:736, sessions.py:416, sessions.py:535 … | agents.py:<helper>, notifications.py:<helper>, plans.py:<helper>, policy.py:<helper>, policy.py:put_document '/policy/orgs/{org_id}/documents/{level}/{scope_id}', sessions.py:add_member '/{sid}/members', sessions.py:create_session '', sessions.py:save_template '/templates' … |
| `VERSION_NOT_FOUND` | plans.py:547, plans.py:675 | plans.py:<helper> |
| `VERSION_NOT_OPEN` | plans.py:1230 | plans.py:<helper> |
| `VISUAL_DIMENSIONS` | visuals.py:181, visuals.py:185 | visuals.py:<helper> |
| `VISUAL_PAIR_INVALID` | visuals.py:312, visuals.py:314, visuals.py:322 | visuals.py:attach_visual '/runs/{runId}/visuals' |
| `VISUAL_PAIR_REVISION_MISMATCH` | visuals.py:329 | visuals.py:attach_visual '/runs/{runId}/visuals' |
| `VISUAL_PAIR_TAKEN` | visuals.py:342, visuals.py:395 | visuals.py:attach_visual '/runs/{runId}/visuals' |
| `VISUAL_PAIR_UNAVAILABLE` | visuals.py:326 | visuals.py:attach_visual '/runs/{runId}/visuals' |
| `VISUAL_REVISION_UNBOUND` | visuals.py:211 | visuals.py:<helper> |
| `VISUAL_TOO_LARGE` | visuals.py:166 | visuals.py:<helper> |
| `VISUAL_TYPE_MISMATCH` | visuals.py:178 | visuals.py:<helper> |
| `VISUAL_TYPE_NOT_ALLOWED` | visuals.py:171, visuals.py:175 | visuals.py:<helper> |
| `WORKER_CLAIM_BATCH` | worker.py:90 | worker.py:<helper> |
| `WORKER_POLL_BACKOFF_FACTOR` | worker.py:150 | worker.py:<helper> |
| `WORKER_POLL_MIN_SECONDS` | worker.py:139 | worker.py:<helper> |
| `WORKSPACE_MISMATCH` | sessions.py:331 | sessions.py:link_run '/{sid}/runs' |
| `WORKSPACE_NOT_ACTIVE` | execution.py:1736, sessions.py:623, workspace_gate.py:38 | execution.py:<helper>, sessions.py:<helper>, workspace_gate.py:<helper> |
| `WORKSPACE_NOT_ARCHIVED` | workspaces.py:878 | workspaces.py:<helper> |
| `WS_INBOUND_PER_MINUTE` | eventbus.py:844 | eventbus.py:<helper> |
| `WS_MAX_CONNECTIONS_PER_USER` | eventbus.py:848 | eventbus.py:<helper> |
| `WS_MAX_FRAMES_PER_SECOND` | eventbus.py:839 | eventbus.py:<helper> |
| `WS_REVALIDATE_SECONDS` | eventbus.py:853 | eventbus.py:<helper> |
| `WS_SEND_TIMEOUT_SECONDS` | eventbus.py:834 | eventbus.py:<helper> |
