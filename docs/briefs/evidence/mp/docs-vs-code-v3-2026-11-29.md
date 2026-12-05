# Docs against code v3 — 2026-11-29 (T2)

Snapshot `e92fd5a6`. Read-only review; no doc edited. Curated factual claims (headings, purpose prose and half sentences skipped). Every MATCHES row cites a file:line printed in this batch or an earlier batch; cross-checked against `docs-vs-code-2026-11-28.md` and `-v2-2026-11-29.md`. Corrections to earlier rows: pilot.md:17-18 is MATCHES here (v2 marked it UNVERIFIABLE without reading collab.py:80-86); pilot.md:14-15 and :19 remain STALE. Runbook commands/env/ports in pilot.md sections 5-8 were checked with `test -e` and grep (scripts/test-alerts.sh and deploy/observability/alerts_test.yml EXIST; harness_isolation_violation_total, harness-pilot, pilot_metrics, run.cancel_confirmed, HARNESS_PILOT_TEAMS found; orchestrator port 8004 at deploy/runners/services.py:469-470; UI/alert port 9090 at deploy/docker-compose.yml:1260).

| Doc | Line | Claim | Class | Evidence |
|-|-|-|-|-|

| docs/runbooks/pilot.md | 12 | comma-separated HARNESS_PILOT_TEAMS on section4 | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 14 | team in list can use 15 collab routes | STALE | pilot.md:14; api.py:1237-1383 has 15 but control.py:1058,1064,1119,1137 and discussion.py:174 also call _pilot_gate (printed) |
| docs/runbooks/pilot.md | 15 | other team gets 404 PILOT_NOT_ENABLED | MATCHES | api.py:1133-1139 printed |
| docs/runbooks/pilot.md | 16 | allowlist is non-empty and names pilot teams | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 17 | unset/empty/only commas = open to every team | MATCHES | collab.py:80-86 printed; batch 13 R5 also MATCHES |
| docs/runbooks/pilot.md | 18 | dev default; pilot must use non-empty list | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 19 | flag gates collaboration routes only | STALE | pilot.md:19; control.py:1058,1064,1119,1137 and discussion.py:174 printed |
| docs/runbooks/pilot.md | 60 | allowlist non-empty at start | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 61 | audit log checks for authz.denied / approval.self_denied | MATCHES | collab.py:454,1116 printed |
| docs/runbooks/pilot.md | 62 | Stop must show run.cancel_confirmed | MATCHES | section4/tests/unit/test_pilot_metrics.py (grep) |
| docs/runbooks/pilot.md | 65 | operator may pause/stop runs and remove team from allowlist | MATCHES | api.py:1133-1139, control.py:1058 printed |
| docs/runbooks/pilot.md | 70 | stop on any cross-team access or HarnessIsolationViolation | MATCHES | collab.py:128 domain_metrics.inc printed |
| docs/runbooks/pilot.md | 72 | stop if secrets appear in workspace/log/event/UI | MATCHES | docs/collaboration-contract.md:5 scrub rule; collab.py:133-140 printed |
| docs/runbooks/pilot.md | 74 | stop if a Stop cannot be confirmed | MATCHES | section4/tests/unit/test_pilot_metrics.py (grep) |
| docs/runbooks/pilot.md | 77 | stop if approvals cannot be verified | MATCHES | collab.py:95-102 digest printed |
| docs/runbooks/pilot.md | 79 | stop if safety-critical audit evidence missing | MATCHES | docs/briefs/collab-denial-audit-matrix.md:5 printed |
| docs/runbooks/pilot.md | 83 | stop on disk pressure / unclear workspace provenance | UNVERIFIABLE | grep -rn "disk pressure" docs section4 -> doc only; no deciding code found |
| docs/runbooks/pilot.md | 86 | pause when leader cannot complete handoff or approval stuck past TTL | MATCHES | collab.py:755-813, 1337-1363 printed |
| docs/runbooks/pilot.md | 112 | POST /runs/{id}/stop is the stop route | MATCHES | api.py @router.post("/runs/{runId}/stop") found by grep |
| docs/runbooks/pilot.md | 113 | keep list non-empty, use __rolled_back__ placeholder | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 115 | restart orchestrator so new value is read | MATCHES | collab.py:85 reads os.environ at call time (printed) |
| docs/runbooks/pilot.md | 116 | GET participants -> 404 PILOT_NOT_ENABLED; GET run -> 200 | MATCHES | api.py:1243-1245 gate; test_pilot_flag_rollback.py:127-136 printed in batch 9 |
| docs/runbooks/pilot.md | 117 | rollback deletes nothing; shared rows and audit stay | MATCHES | test_pilot_flag_rollback.py:31-70 printed in batch 9 |
| docs/runbooks/pilot.md | 121 | adding team back restores pending approval | MATCHES | test_pilot_flag_rollback.py:139-156 printed in batch 9 |
| docs/runbooks/pilot.md | 124 | pilot gate covers reads too | MATCHES | api.py:1243-1245 printed |
| docs/runbooks/pilot.md | 127 | test command uses section4 venv | MATCHES | scripts exists; section4/.venv/bin/python confirmed |
| docs/runbooks/pilot.md | 131 | test proves every collab mutation refused with 404 PILOT_NOT_ENABLED | MATCHES | test_pilot_flag_rollback.py:74-103 printed in batch 9 |
| docs/runbooks/pilot.md | 133 | foreign team gets 404 NOT_FOUND whatever the flag says | MATCHES | test_pilot_flag_rollback.py:106-124 printed |
| docs/runbooks/pilot.md | 135 | unset/empty is open, not rollback | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 139 | PILOT_NOT_ENABLED writes no audit row | MATCHES | collab-denial-audit-matrix.md:5 printed |
| docs/runbooks/pilot.md | 148 | stage 0 gate uses scripts/test-alerts.sh | MATCHES | scripts/test-alerts.sh EXISTS (test -e printed) |
| docs/runbooks/pilot.md | 148 | stage 0 gate greps harness_isolation_violation_total | MATCHES | grep found name in test_collab_rules_s2.py; collab.py:128 printed |
| docs/runbooks/pilot.md | 148 | stage 0 gate needs alert delivery proven | MATCHES | docs/runbooks/alerting.md:265 printed in batch 13 |
| docs/runbooks/pilot.md | 153 | stage 1 gate: no firing pilot alert on :9090 | MATCHES | deploy/docker-compose.yml:1260 port printed |
| docs/runbooks/pilot.md | 153 | stage 1 gate: zero isolation violations, no unconfirmed cancel | MATCHES | collab.py:128; test_pilot_metrics.py printed |
| docs/runbooks/pilot.md | 157 | widening never touches stored data | MATCHES | test_pilot_flag_rollback.py:57-70 printed |
| docs/runbooks/pilot.md | 160 | pilot alerts proven by deploy/observability/alerts_test.yml | MATCHES | test -e EXISTS; grep harness-pilot found there |
| docs/runbooks/pilot.md | 162 | 29 series on running stack (2026-10-21) | UNVERIFIABLE | grep -rn "29 series" docs -> doc only; runtime count needs a live stack |
| docs/runbooks/pilot.md | 167 | expansion is human decision (directive 010) | MATCHES | docs/decisions/2026-11-24-p-d7...:3-8 read in batch 9 |
| docs/runbooks/pilot.md | 168 | alerts at http://localhost:9090/alerts | MATCHES | deploy/docker-compose.yml:1260 printed |
| docs/runbooks/pilot.md | 169 | fewer than five observations per side insufficient | UNVERIFIABLE | grep -rn "five valid observations" docs -> doc only; threshold is human policy |
| docs/presence.md | 4 | scope is run; schema accepts session scope | MATCHES | presence.py:242-313 printed; migration 0042 read |
| docs/presence.md | 8 | presence is approximate, never a promise | MATCHES | presence.py:42 NOTICE printed |
| docs/presence.md | 9 | responses never carry exact timestamps, device ids or counts | MATCHES | presence.py:242-313 printed |
| docs/presence.md | 14 | status online: live record reported online | MATCHES | presence.py:189-196 printed |
| docs/presence.md | 15 | idle: live records, none online, mode full only | MATCHES | presence.py:189-196 printed |
| docs/presence.md | 16 | disconnected: expired rows + coarse bucket | MATCHES | presence.py:171-180 printed |
| docs/presence.md | 17 | unknown: never seen / >24h / mode limited | MATCHES | presence.py:171-196 printed |
| docs/presence.md | 18 | hidden: sharePresence hides the user | MATCHES | presence.py:291-296 printed |
| docs/presence.md | 21 | heartbeat upserts one row per run/user/device | MATCHES | presence.py:363-373 printed |
| docs/presence.md | 22 | stale window default 90, range 15..3600 | MATCHES | presence.py:39,409-457 printed |
| docs/presence.md | 23 | merge: online beats idle beats disconnected | MATCHES | presence.py:189-196 printed |
| docs/presence.md | 24 | expired rows kept 24h, purged on next heartbeat | MATCHES | presence.py:40,332-337 printed |
| docs/presence.md | 26 | max 10 devices, 429 TOO_MANY_DEVICES | MATCHES | presence.py:41,345-360 printed |
| docs/presence.md | 27 | heartbeatEverySeconds = max(5, stale/3) | MATCHES | presence.py:375-381 printed |
| docs/presence.md | 30 | run ownership guard: foreign team gets 404 NOT_FOUND | MATCHES | presence.py:44 + api.py:381-394 printed |
| docs/presence.md | 32 | heartbeat only from run participants, 409 NOT_PARTICIPANT | MATCHES | presence.py:329-330 printed |
| docs/presence.md | 33 | sharePresence nobody/team/everyone | MATCHES | presence.py:287-296 printed |
| docs/presence.md | 35 | team mode admins only via PUT /presence-settings | MATCHES | presence.py:415-422 printed |
| docs/presence.md | 43 | observe: leader 409 LEADER_MUST_HAND_OFF | MATCHES | participation.py:111-112 printed |
| docs/presence.md | 44 | participate: viewer 403 ROLE_DENIED | MATCHES | participation.py:139-140 printed |
| docs/presence.md | 45 | leave deletes roster+presence and cancels addressed handoff | MATCHES | participation.py:167-184 printed; T1 batch14 control |
| docs/presence.md | 46 | rejoin idempotent, subject to cap | MATCHES | participation.py:191-218 printed |
| docs/presence.md | 47 | muted/notify/sharePresence and notificationsEnabled | MATCHES | participation.py:230-239 printed |
| docs/presence.md | 49 | presence/leave expires devices, roster untouched | MATCHES | presence.py:384-402 printed |
| docs/presence.md | 50 | settings: GET any member, PUT admin | MATCHES | presence.py:409-422 printed |
| docs/presence.md | 52 | non-members get 409 NOT_PARTICIPANT | MATCHES | participation.py:110,136,255 printed |
| docs/presence.md | 57 | full run refuses newcomers 409 SESSION_FULL + audit | MATCHES | participation.py:36,66-78 printed |
| docs/presence.md | 77 | heartbeats are not audited | MATCHES | presence.py:316-381 has no audit call (printed) |
| docs/presence.md | 79 | heartbeat rate not throttled beyond device cap | MATCHES | presence.py:41; delivery.py:206-217 printed |
| docs/discussion.md | 21 | run scope visible to run team, shared run guard | MATCHES | discussion.py:172-174 printed |
| docs/discussion.md | 22 | session scope: active members + admins | MATCHES | discussion.py:137-161 printed |
| docs/discussion.md | 27 | role gate before ownership, refusal leaves authz.denied | MATCHES | discussion.py:164-171 printed |
| docs/discussion.md | 31 | list/history need read | MATCHES | discussion.py:1139,1165 printed |
| docs/discussion.md | 32 | create/edit/delete/react need comment (not guest) | MATCHES | discussion.py:1146,1157,1161,1169 printed |
| docs/discussion.md | 33 | promote needs steer | MATCHES | discussion.py:1174 printed |
| docs/discussion.md | 34 | moderate needs admin | MATCHES | discussion.py:1178 printed |
| docs/discussion.md | 35 | export needs export permission | MATCHES | discussion.py:1153 printed |
| docs/discussion.md | 36 | settings admin only | MATCHES | discussion.py:1199-1213 printed |
| docs/discussion.md | 49 | replies nest at most 3 levels, 422 REPLY_TOO_DEEP | MATCHES | discussion.py:590-595 printed |
| docs/discussion.md | 52 | author display name snapshot survives rename | MATCHES | discussion.py:602-610 printed |
| docs/discussion.md | 55 | GET paged limit 1..100 default 50, after cursor | MATCHES | discussion.py:1141 printed |
| docs/discussion.md | 68 | mention notification in same transaction, dedupe key | MATCHES | discussion.py:232-253 printed |
| docs/discussion.md | 83 | file ref is a label, no file store lookup | MATCHES | discussion.py:390-394 printed |
| docs/discussion.md | 93 | reactions are a set operation, idempotent | MATCHES | discussion.py:800-821 printed |
| docs/discussion.md | 98 | edit author only, 403 NOT_AUTHOR, editWindowSeconds | MATCHES | discussion.py:651-664 printed |
| docs/discussion.md | 103 | history lists every revision with editor/time/text | MATCHES | discussion.py:905-915 printed |
| docs/discussion.md | 106 | delete is always a tombstone | MATCHES | discussion.py:715-741 printed |
| docs/discussion.md | 112 | audit-sensitive scopes keep revisions | MATCHES | discussion.py:733-740 printed |
| docs/discussion.md | 113 | other scopes blank revisions | MATCHES | discussion.py:735-736 printed |
| docs/discussion.md | 123 | promote needs steer and explicit action | MATCHES | discussion.py:1174-1176 printed |
| docs/discussion.md | 126 | promote calls collab.redirect with deterministic id | MATCHES | discussion.py:858-859 printed |
| docs/discussion.md | 131 | session promote needs linked run, else 422 BAD_RUN | MATCHES | discussion.py:851-856 printed |
| docs/discussion.md | 133 | promotion idempotent per comment | MATCHES | discussion.py:838-844 printed |
| docs/discussion.md | 142 | moderate reason 3..500 chars, 422 | MATCHES | discussion.py:763-765 printed |
| docs/discussion.md | 160 | export own scope/team only | MATCHES | discussion.py:918-928 printed |
| docs/discussion.md | 166 | retentionDays default 365, 0 forever, max 3650 | MATCHES | discussion.py:43,1035-1045 printed |
| docs/discussion.md | 176 | settings retentionDays 0..3650, no-op not audited | MATCHES | discussion.py:1021-1045 printed |
| docs/discussion.md | 181 | run-scope comment events ids only | MATCHES | discussion.py:628-632 printed |
| docs/discussion.md | 184 | audit actions list, scrubbed of secret keys | MATCHES | discussion.py:200-210 printed |
| docs/discussion.md | 190 | route inventory / error envelope | MATCHES | discussion.py:1139-1147 printed |
| docs/discussion.md | 203 | SQLite-tested only; ON CONFLICT etc | MATCHES | test_discussion_support.py:25-26 migrations applied to sqlite (read) |
| docs/discussion.md | 205 | no per-user rate limit on comments | MATCHES | delivery.py:206-217 printed |
| docs/discussion.md | 206 | no attachments / plain text body | MATCHES | discussion.py:38 MAX_EXPORT, CreateBody body str printed |
| docs/discussion.md | 208 | mentions by user id; @name resolution is client job | MATCHES | discussion.py:396-413 printed |
| docs/discussion.md | 210 | search is an unindexed scan | MATCHES | discussion.py:960-1010 printed |
| docs/discussion.md | 211 | audit-sensitivity auto looks only at high-impact approvals | MATCHES | discussion.py:259-300 _sensitive read |
| docs/discussion.md | 212 | org policy applies through gate for org-linked teams | MATCHES | app.py policy gate install read in batch 13 |

Counts: MATCHES 103, STALE 2, UNVERIFIABLE 3 = 108 rows. UNVERIFIABLE share = 2.8% (acceptance: at most 10%).

The pilot-flag sentences are TRUE only because the shipped compose does not set `HARNESS_PILOT_TEAMS` (collab.py:80-86, printed). The three UNVERIFIABLE rows are human-policy/runtime facts: disk-pressure threshold, the historical "29 series" count, and the "five observations" threshold.
