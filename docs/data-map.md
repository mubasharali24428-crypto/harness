# Data map (Master prompt parts 31/52/58 — updated for Session 8)

Updated 2026-10-19 after reviewing migrations 0001–0056, `section4/src/harness_orchestrator/retention.py`,
`section4/src/harness_orchestrator/exports.py`, `deploy/runners/events_retention.py`, and the security
and privacy paths referenced below. "Reader" = code path serving the data; each authorization claim
still depends on the targeted tests referenced by parts 31/50/52. Retention runners are opt-in
compose profiles; unless operators enable and monitor them, expired data remains stored.

## Database tables (Postgres, owner: section1 migrations)
| Data class | Tables | Reader (code) | Retention / deletion rule | Notes |
|---|---|---|---|---|
| Identity & sessions | `users`, `auth_sessions`, `ws_tickets`, `login_otps`, `oauth_states`, `sso_login_states`, `key_derivation_params` | identity (section1) | OTP/ticket/state rows carry `expires_at`; the opt-in `events-retention` sidecar deletes rows expired more than a day ago from `login_otps`, `auth_sessions`, `ws_tickets`, `oauth_states` and `sso_login_states` (`prune_identity_expired_once`); invites are kept as history; `POST /api/v1/account/erasure` pseudonymises the account (see Gaps, below) | Dev OTP console output exists only in explicit dev transport; production SMTP errors log type/status, not message contents (`section1/src/harness_identity/notifier.py`) |
| Teams & settings | `teams`, `team_members`, `team_invites`, `team_settings`, `user_settings`, `team_sso_configs`, `api_keys`, `team_model_prefs` | identity teams/settings/api_keys modules; `team_model_prefs` is written and read by the model router (S3 `harness_router/prefs.py`) | FK deletion story in migration 0023; `team_model_prefs` cascades on team delete (migration 0062); no scheduled purge | API keys encrypted (vault, `crypto.py`, `reencrypt_vault.py`); `team_model_prefs` stores model ids and an effort label only — no secrets |
| Projects & work | `projects`, `meetings`, `meeting_messages`, `engineering_briefs`, `agent_plans`, `project_rules`, `context_chunks` (pgvector) | identity / orchestrator | none scheduled | `context_chunks` holds repo-derived text |
| Runs | `agent_runs`, `run_claims`, `run_participants`, `run_handoffs`, `pull_requests`, `review_comments`, `github_connections`, `model_configs`, `run_retention_holds` | orchestrator | run rows kept; `retention.py` purges staged material only for eligible, unheld runs | Team admins can create/read/release run holds through the audited Section 4 API; Section 1 event/audit pruning and PostgreSQL event-partition removal preserve held-run evidence. `github_connections` holds tokens (encrypted) |
| Collaboration events | `run_collab_events` | orchestrator `collab.py` | deleted by `retention.py` for eligible runs (default 30 d, `HARNESS_RETENTION_DAYS`) | guidance text may contain sensitive content |
| Approvals | `high_impact_approvals` | orchestrator `staging.py` | metadata (digest, paths, state) never purged; diffs blanked by retention | |
| Event stream | `agent_events` (monthly partitions, 0028) | orchestrator + WS replay | 30 d deployment default via events-retention runner; orgs can request shorter windows in 0055 | runner is opt-in; held-run events are excluded from global deletes and prevent dropping any partition that contains held evidence; WS replay is bounded by stored rows |
| Audit | `audit_log` | identity `audit.py` route | 365 d deployment default via sidecar; orgs can request shorter windows in 0055 | append-only/hash-chain while retained; run-targeted audit rows survive while their run hold exists; retention is opt-in and shorter org window does not override global purge |
| Billing & cost | `billing_plans`, `cost_ledger`, `cost_ledger_daily`, `stripe_webhook_events`, `rate_buckets` | identity billing | none scheduled | Stripe remains undrilled and flag-off: Stripe is unavailable in Pakistan (accepted risk) |
| Delivery | `notification_outbox`, `idempotency_keys` | identity notifier | outbox 30 d (`OUTBOX_RETENTION_DAYS`) | outbox is the only notification path today |

## Files, logs, caches
| Data class | Location | Reader | Retention / deletion | Notes |
|---|---|---|---|---|
| Per-run workspace (outputs) | `P1_WORKSPACE`/`DSH_WORKSPACE` per run id | sandbox/engine worker | Section 4 run-retention CLI is dry-run unless `--apply`; workspace output is kept unless `--include-workspace`; held runs are excluded | Authored-content deletion and both backup scripts honor run holds (Session 11); S3 Object Lock legal holds cover bucket lifecycle rules (2026-11-29, `docs/runbooks/backup-and-pitr.md`) |
| Staging baseline + withheld files | engine session root (`DSH_SESSION_ROOT`) | orchestrator staging | removed by `retention.py` after run end unless the run has a hold | withheld material awaiting a decision is never deleted |
| Diff store | `diffstore.py` | orchestrator | follows run retention (unverified) | crafted-diff risk: see threat model |
| Service logs | stdout of each service | operators | operator-defined | correlation ids: see ops evidence |
| Backups / WAL | WAL-G target (`docs/runbooks/backup-and-pitr.md`) | operator | operator-defined; backup expiry is separate from live-row retention | PITR drilled against an S3-compatible versioned bucket 2026-10-25 (`docs/briefs/evidence/pilot-prep/walg-s3-pitr-drill.json`); a provider-specific bucket/IAM drill is still a deployment step; deleted data may remain in backups until expiry |
| Frontend | browser storage / session token | user's browser | until logout | `section7/src/lib/session.ts` |

## Telemetry fields
| Field source | What it contains | Where |
|---|---|---|
| `pilot_metrics.py` CLI | per-team run counts, approval latency, interventions (derived from events) | stdout, no PII beyond ids |
| `csp_report.py` | CSP violation reports | identity logs |
| cost ledger | tokens/cost per run & team | `cost_ledger*` |

## Gaps confirmed in Session 8

- Migration 0056 adds run holds managed by team admins through Section 4's audited API. Section 4
  run purge, Section 1 event/audit pruning and PostgreSQL partition retirement honor active holds.
  Authored-content deletion leaves held content untouched (Session 11), and both backup scripts skip
  expiry while a hold exists or cannot be read.
- No tenant-specific physical residency routing. Workspace `dataResidency` is a declared workspace
  field; it does not route databases, event partitions, exports, provider calls, or backups. With
  `HARNESS_DEPLOYMENT_REGION` set, a workspace declaring another region is refused at create/update and its runs
  are refused (`docs/workspaces.md`, 2026-11-29), so one deployment holds one declared region.
- Account erasure (`POST /api/v1/account/erasure`, `section1/.../erasure.py`, Session 11) is a person erasing
  their own account. `users` is pseudonymised, never deleted (`audit_log` is RESTRICT-linked and held evidence
  must keep its ids): the email becomes a placeholder, the account is deactivated, credentials, sessions, GitHub
  links, settings, inbox/preferences/mutes, org and workspace seats, invites and queued mail addressed to the
  email are deleted, and `team_members`/`session_members` display names become "Deleted user" with the seat's
  `user_id` cleared. It refuses (409) while the person is the only admin of a team or only owner of an
  organization, and while a run under retention hold involves them. Authored text (comments, task specs, plan and
  review comments) and evidence tables keep only the opaque id (`KEPT` in `erasure.py` names each with a reason;
  a guard test fails for any new table with a personal column that is in no list). Authored text is removed by a
  Part 50 deletion request, which honors holds. Run on PostgreSQL 18 against the full migration chain
  (`section1/tests/test_session11_pg.py`, which also scans every real table for personal columns); the screen is
  `/settings/account`.
- Event/audit retention is only active when the opt-in retention sidecar is deployed and monitored.
- Section 4 pins the SDK `sdk-minimal` profile and adds a per-run `workspace-write` policy overlay.
  Since 2026-10-21 (B1) the runtime's bash tool is replaced by a plugin that sends every command through
  Section 5's shell gate (allow-list, forbidden and scope paths, confinement), so plans with `forbiddenPaths`
  run with the paths enforced at argument level (`docs/briefs/evidence/s12/part52.md`).
- External model/provider handling, encryption at rest/in transit, and backup expiration depend on
  deployment/provider controls and have not been independently verified here.

## Tables added after Session 8 (classified 2026-11-29)

Every table the migrations leave in place is named in this file; `section1/tests/test_data_map_complete.py` fails when a
migration adds a table that is not. "Owning team" means route guards scope the rows to the team that owns the run,
project or workspace, and other teams get the same 404 as an unknown id. Retention is the rule in the cited doc; "kept"
means no purge is documented.

| Data class | Tables | Who can read | Why collected | Retention |
|---|---|---|---|---|
| Organizations | `organizations`, `org_members`, `org_invites`, `org_service_identities`, `org_session_assurance`, `scim_tokens`, `scim_user_links` | org members (list); owners/admins (members, invites, identities); team admins (SCIM token hints only) | membership and authorization; directory sync | removed members kept as history (`removed_at`), guests expire (`docs/organizations.md`) |
| Policy | `policy_documents`, `policy_assignments`, `policy_custom_roles`, `policy_change_requests`, `policy_emergency_grants`, `policy_stepup`, `policy_decision_log` | org administrators | authorization decisions and their audit | decision log 90 d purge; the rest kept (`docs/permissions.md`) |
| Workspaces | `workspaces`, `workspace_members`, `workspace_bindings`, `workspace_binding_allowlist`, `workspace_settings_versions`, `workspace_templates` | by visibility: private = members and team admins, team = the team, org = read-only to same-org teams | grouping work and its settings | deleted workspace purged 30 d later, tombstone kept (`docs/workspaces.md`) |
| Sessions, presence, control | `collab_sessions`, `session_runs`, `session_templates`, `presence_records`, `team_presence_settings`, `participant_prefs`, `control_leases`, `control_requests`, `control_instructions`, `control_conflicts`, `run_intent_versions` | owning team | shared runs: who is present, who holds control, what the run intends | session soft delete then purge after its `retentionDays`; expired presence rows kept 24 h; lapsed leases swept (`docs/sessions.md`, `docs/presence.md`, `docs/control.md`) |
| Discussion | `comments`, `comment_mentions`, `comment_reactions`, `comment_revisions`, `comment_promotions`, `discussion_settings` | people who can see the scope (re-authorized on read) | collaboration | per the scope's discussion settings (`docs/discussion.md`) |
| Plans and execution | `task_specs`, `task_spec_revisions`, `plan_versions`, `plan_edits`, `plan_comments`, `assignment_plan_versions`, `run_subtasks`, `run_subtask_deps`, `run_subtask_blockers`, `run_subtask_evidence`, `run_execution_limits`, `run_attempts`, `run_completion`, `run_completion_history`, `run_changes`, `run_git_state`, `agent_tool_calls`, `agent_assignments`, `agent_definitions`, `agent_run_pools`, `run_adapter_leases`, `scheduler_proposals` | owning team | what was asked, approved, run and spent; tool calls without hidden reasoning | kept with the run (`docs/plans.md`, `docs/execution.md`, `docs/agents.md`) |
| Artifacts, search, export | `artifacts`, `artifact_lineage`, `artifact_shares`, `merge_approvals`, `visual_artifacts`, `search_documents`, `search_index_state`, `export_jobs`, `deletion_requests` | owning team, authorized live on each read | run outputs, review, search and the user's own export and deletion requests | artifact and export purge jobs, deletion workflow (`docs/artifacts.md`, `docs/search-and-export.md`) |
| Notifications | `notification_inbox`, `notification_preferences`, `notification_mutes`, `notification_dedupe`, `notification_unsub_tokens` | the recipient | in-app inbox and opt-in email | handled inbox rows 90 d, dedupe 30 d, expired tokens (`docs/notifications.md`) |
| Integrations and runners | `integration_webhooks`, `integration_webhook_deliveries`, `github_write_keys`, `siem_sinks`, `team_runners`, `runner_jobs`, `runner_nonces`, `deployments` | team admins | outbound webhooks, GitHub writes, SIEM push, bring-your-own runners | kept (`docs/integrations.md`) |
| Memory and meetings | `case_memory`, `project_memory`, `team_skills`, `meeting_prompts`, `meeting_summaries`, `project_index_reservations`, `project_guest_grants` | owning team; a guest only through a project grant | reuse of the team's own past work and meeting notes | kept |
| Operations | `audit_chain_head`, `backup_runs`, `team_daily_run_reservations`, `agent_events_legacy` | operators; nothing user-facing | audit anchoring, backup alerts, daily run caps, pre-partition event history | kept; `backup_runs` holds metadata only |

## Who can read run history and audit records (31.005)

| Record | Who can read | Proof |
|---|---|---|
| A run's history: state, events, steps, collaboration events, approvals, plan, artifacts, discussion | every member of the run's team (all team roles hold `read`); any other team gets the same 404 as an unknown run | `test_foreign_and_unknown_runs_answer_the_same_404_on_every_route`, `test_unknown_run_id_stays_no_oracle_404` |
| Team audit trail (`/audit`, `/audit/export`, `/audit/pack`) | team admins of that team; export and pack also need step-up; never another team | `test_non_admin_is_refused_and_cross_team_is_unreachable` |
| Organization history and policy decision log | org administrators (decision log bounded to 200 rows and 31 days per query) | `docs/permissions.md`, `docs/organizations.md` |
| Organization spend | org owners and billing admins | `test_org_usage_breaks_spend_down_for_billing_managers_only` |
| Support staff | only what the customer's own team can read, or audited emergency access | `docs/runbooks/support.md` section 1 |

## Minimization review (31.001, 31.002), 2026-11-29

Each class above says why it is collected; nothing is kept only "in case". Not collected: browser analytics or
tracking scripts (the UI loads none; `test_data_map_complete.py` checks `section7/package.json` carries no analytics SDK),
keystrokes, screen recordings. Access logs carry an anonymised user, not a name or email
(`test_access_log_single_json_line_with_anonymized_user`). Event payloads are capped at 8 KB before they are stored
(`test_publish_refuses_payload_over_8kb_before_persistence`), file contents live once in the content-addressed artifact
store rather than in events, and the run read returns no prompt or response text (`test_support_runbook.py`). Prompts,
guidance and comments are stored because the product needs them to run and review work; they are treated as user
content (31.004) and follow the retention rows above.

## Demo data (31.008)

Demos use synthetic data: `deploy/seed_demo.py` drives only the public API with a demo identity, and each demo login
mints a fresh team, so a demo cannot read another tenant's data (the seed imports no database driver; pinned by
`test_data_map_complete.py`). Users may run the product on their own real data; that is the directive's exception, not a gap.

## Where data leaves the deployment (31.010)

No analytics service receives user data. Data leaves only to destinations the operator or customer configures:
the model provider (prompts, selected code context, tool output), the email provider (address and message), GitHub
(when a team connects it and enables writes), outbound webhooks and SIEM sinks (team admin chosen), and the customer's
identity provider (SSO). The disclosure with countries and DPA status is `docs/legal/SUBPROCESSORS.md`; what
participants are told is `docs/participant-data-notice.md`.
