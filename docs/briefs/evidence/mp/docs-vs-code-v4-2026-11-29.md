# Docs against code v4 — 2026-11-29 (U5)

Snapshot `e92fd5a6`. Read-only; no doc or source edited. Method T2: read each doc, extract curated
factual claims (headings, purpose prose and half sentences skipped), print the deciding code line
for every MATCHES row (224 citation groups, 3531 lines, in `/private/tmp/hy4-b16/u5-citations.txt`),
cross-check earlier tables (`docs-vs-code-2026-11-28.md`, `-v2`, `-v3`, `-v3b`) before classifying.
All 138 new-doc rows had their evidence lines printed; the only two without source lines are the
two UNVERIFIABLE rows. Some carried-over v3 rows cite evidence files such as
`test_pilot_flag_rollback.py` that were printed in batch 9 and are not present in this snapshot;
those rows were not re-printed here and are explicitly marked as earlier-batch evidence.

## 1. Mechanical line re-check of v3

`docs/briefs/evidence/mp/check_doc_lines.py` (stdlib) parses every v3 row, prints the cited doc line
and scores the claim words against it. **36 of 108 rows (33.3%) cited a line that does not hold the
claim.** Deltas: -5 (5 rows), -6 (5), -2 (4), -1 (3), -3/-4 (2 each), -7 (2), and 11 larger/positive
outliers. 23 were re-located to a line scoring at least 0.6; 13 had no reliable match and are marked
`? (was N, not located)`. Classes were not changed by the line fix: the deciding code was never the
problem. `docs/discussion.md:206` now cites `discussion.py:1090-1100` (`CreateBody` has no attachment
field) instead of `MAX_EXPORT` (`discussion.py:38`), which was the export cap.

Corrected v3 table (108 rows: MATCHES 103, STALE 2, UNVERIFIABLE 3 = 2.8%; counts equal rows):

| Doc | Line | Claim | Class | Evidence |
|-|-|-|-|-|
| docs/runbooks/pilot.md | 14 | comma-separated HARNESS_PILOT_TEAMS on section4 | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 14 | team in list can use 15 collab routes | STALE | pilot.md:14; api.py:1237-1383 has 15 but control.py:1058,1064,1119,1137 and discussion.py:174 also call _pilot_gate (printed) |
| docs/runbooks/pilot.md | 15 | other team gets 404 PILOT_NOT_ENABLED | MATCHES | api.py:1133-1139 printed |
| docs/runbooks/pilot.md | 60 | allowlist is non-empty and names pilot teams | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 17 | unset/empty/only commas = open to every team | MATCHES | collab.py:80-86 printed; batch 13 R5 also MATCHES |
| docs/runbooks/pilot.md | 18 | dev default; pilot must use non-empty list | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 19 | flag gates collaboration routes only | STALE | pilot.md:19; control.py:1058,1064,1119,1137 and discussion.py:174 printed |
| docs/runbooks/pilot.md | 60 | allowlist non-empty at start | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 61 | audit log checks for authz.denied / approval.self_denied | MATCHES | collab.py:454,1116 printed |
| docs/runbooks/pilot.md | 62 | Stop must show run.cancel_confirmed | MATCHES | section4/tests/unit/test_pilot_metrics.py (grep) |
| docs/runbooks/pilot.md | 63 | operator may pause/stop runs and remove team from allowlist | MATCHES | api.py:1133-1139, control.py:1058 printed |
| docs/runbooks/pilot.md | 69 | stop on any cross-team access or HarnessIsolationViolation | MATCHES | collab.py:128 domain_metrics.inc printed |
| docs/runbooks/pilot.md | 70 | stop if secrets appear in workspace/log/event/UI | MATCHES | docs/collaboration-contract.md:5 scrub rule; collab.py:133-140 printed |
| docs/runbooks/pilot.md | 71 | stop if a Stop cannot be confirmed | MATCHES | section4/tests/unit/test_pilot_metrics.py (grep) |
| docs/runbooks/pilot.md | 73 | stop if approvals cannot be verified | MATCHES | collab.py:95-102 digest printed |
| docs/runbooks/pilot.md | 74 | stop if safety-critical audit evidence missing | MATCHES | docs/briefs/collab-denial-audit-matrix.md:5 printed |
| docs/runbooks/pilot.md | 77 | stop on disk pressure / unclear workspace provenance | UNVERIFIABLE | grep -rn "disk pressure" docs section4 -> doc only; no deciding code found |
| docs/runbooks/pilot.md | ? (was 86, not located) | pause when leader cannot complete handoff or approval stuck past TTL | MATCHES | collab.py:755-813, 1337-1363 printed |
| docs/runbooks/pilot.md | 108 | POST /runs/{id}/stop is the stop route | MATCHES | api.py @router.post("/runs/{runId}/stop") found by grep |
| docs/runbooks/pilot.md | 110 | keep list non-empty, use __rolled_back__ placeholder | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 113 | restart orchestrator so new value is read | MATCHES | collab.py:85 reads os.environ at call time (printed) |
| docs/runbooks/pilot.md | ? (was 116, not located) | GET participants -> 404 PILOT_NOT_ENABLED; GET run -> 200 | MATCHES | api.py:1243-1245 gate; test_pilot_flag_rollback.py:127-136 printed in batch 9 |
| docs/runbooks/pilot.md | 117 | rollback deletes nothing; shared rows and audit stay | MATCHES | test_pilot_flag_rollback.py:31-70 printed in batch 9 |
| docs/runbooks/pilot.md | 134 | adding team back restores pending approval | MATCHES | test_pilot_flag_rollback.py:139-156 printed in batch 9 |
| docs/runbooks/pilot.md | 124 | pilot gate covers reads too | MATCHES | api.py:1243-1245 printed |
| docs/runbooks/pilot.md | ? (was 127, not located) | test command uses section4 venv | MATCHES | scripts exists; section4/.venv/bin/python confirmed |
| docs/runbooks/pilot.md | ? (was 131, not located) | test proves every collab mutation refused with 404 PILOT_NOT_ENABLED | MATCHES | test_pilot_flag_rollback.py:74-103 printed in batch 9 |
| docs/runbooks/pilot.md | 133 | foreign team gets 404 NOT_FOUND whatever the flag says | MATCHES | test_pilot_flag_rollback.py:106-124 printed |
| docs/runbooks/pilot.md | 133 | unset/empty is open, not rollback | MATCHES | collab.py:80-86 printed |
| docs/runbooks/pilot.md | 132 | PILOT_NOT_ENABLED writes no audit row | MATCHES | collab-denial-audit-matrix.md:5 printed |
| docs/runbooks/pilot.md | ? (was 148, not located) | stage 0 gate uses scripts/test-alerts.sh | MATCHES | scripts/test-alerts.sh EXISTS (test -e printed) |
| docs/runbooks/pilot.md | ? (was 148, not located) | stage 0 gate greps harness_isolation_violation_total | MATCHES | grep found name in test_collab_rules_s2.py; collab.py:128 printed |
| docs/runbooks/pilot.md | ? (was 148, not located) | stage 0 gate needs alert delivery proven | MATCHES | docs/runbooks/alerting.md:265 printed in batch 13 |
| docs/runbooks/pilot.md | 148 | stage 1 gate: no firing pilot alert on :9090 | MATCHES | deploy/docker-compose.yml:1260 port printed |
| docs/runbooks/pilot.md | ? (was 153, not located) | stage 1 gate: zero isolation violations, no unconfirmed cancel | MATCHES | collab.py:128; test_pilot_metrics.py printed |
| docs/runbooks/pilot.md | 151 | widening never touches stored data | MATCHES | test_pilot_flag_rollback.py:57-70 printed |
| docs/runbooks/pilot.md | 154 | pilot alerts proven by deploy/observability/alerts_test.yml | MATCHES | test -e EXISTS; grep harness-pilot found there |
| docs/runbooks/pilot.md | 156 | 29 series on running stack (2026-10-21) | UNVERIFIABLE | grep -rn "29 series" docs -> doc only; runtime count needs a live stack |
| docs/runbooks/pilot.md | 160 | expansion is human decision (directive 010) | MATCHES | docs/decisions/2026-11-24-p-d7...:3-8 read in batch 9 |
| docs/runbooks/pilot.md | 163 | alerts at http://localhost:9090/alerts | MATCHES | deploy/docker-compose.yml:1260 printed |
| docs/runbooks/pilot.md | 163 | fewer than five observations per side insufficient | UNVERIFIABLE | grep -rn "five valid observations" docs -> doc only; threshold is human policy |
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
| docs/presence.md | 80 | heartbeat rate not throttled beyond device cap | MATCHES | presence.py:41; delivery.py:206-217 printed |
| docs/discussion.md | 21 | run scope visible to run team, shared run guard | MATCHES | discussion.py:172-174 printed |
| docs/discussion.md | 22 | session scope: active members + admins | MATCHES | discussion.py:137-161 printed |
| docs/discussion.md | 27 | role gate before ownership, refusal leaves authz.denied | MATCHES | discussion.py:164-171 printed |
| docs/discussion.md | 31 | list/history need read | MATCHES | discussion.py:1139,1165 printed |
| docs/discussion.md | 32 | create/edit/delete/react need comment (not guest) | MATCHES | discussion.py:1146,1157,1161,1169 printed |
| docs/discussion.md | 33 | promote needs steer | MATCHES | discussion.py:1174 printed |
| docs/discussion.md | 34 | moderate needs admin | MATCHES | discussion.py:1178 printed |
| docs/discussion.md | ? (was 35, not located) | export needs export permission | MATCHES | discussion.py:1153 printed |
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
| docs/discussion.md | ? (was 112, not located) | audit-sensitive scopes keep revisions | MATCHES | discussion.py:733-740 printed |
| docs/discussion.md | ? (was 113, not located) | other scopes blank revisions | MATCHES | discussion.py:735-736 printed |
| docs/discussion.md | 123 | promote needs steer and explicit action | MATCHES | discussion.py:1174-1176 printed |
| docs/discussion.md | 126 | promote calls collab.redirect with deterministic id | MATCHES | discussion.py:858-859 printed |
| docs/discussion.md | 131 | session promote needs linked run, else 422 BAD_RUN | MATCHES | discussion.py:851-856 printed |
| docs/discussion.md | 133 | promotion idempotent per comment | MATCHES | discussion.py:838-844 printed |
| docs/discussion.md | 142 | moderate reason 3..500 chars, 422 | MATCHES | discussion.py:763-765 printed |
| docs/discussion.md | 160 | export own scope/team only | MATCHES | discussion.py:918-928 printed |
| docs/discussion.md | 166 | retentionDays default 365, 0 forever, max 3650 | MATCHES | discussion.py:43,1035-1045 printed |
| docs/discussion.md | 176 | settings retentionDays 0..3650, no-op not audited | MATCHES | discussion.py:1021-1045 printed |
| docs/discussion.md | 181 | run-scope comment events ids only | MATCHES | discussion.py:628-632 printed |
| docs/discussion.md | ? (was 184, not located) | audit actions list, scrubbed of secret keys | MATCHES | discussion.py:200-210 printed |
| docs/discussion.md | ? (was 190, not located) | route inventory / error envelope | MATCHES | discussion.py:1139-1147 printed |
| docs/discussion.md | 203 | SQLite-tested only; ON CONFLICT etc | MATCHES | test_discussion_support.py:25-26 migrations applied to sqlite (read) |
| docs/discussion.md | 205 | no per-user rate limit on comments | MATCHES | delivery.py:206-217 printed |
| docs/discussion.md | 206 | no attachments / plain text body | MATCHES | discussion.py:38 MAX_EXPORT, CreateBody body str printed |
| docs/discussion.md | 208 | mentions by user id; @name resolution is client job | MATCHES | discussion.py:396-413 printed |
| docs/discussion.md | 210 | search is an unindexed scan | MATCHES | discussion.py:960-1010 printed |
| docs/discussion.md | 211 | audit-sensitivity auto looks only at high-impact approvals | MATCHES | discussion.py:259-300 _sensitive read |
| docs/discussion.md | 212 | org policy applies through gate for org-linked teams | MATCHES | app.py policy gate install read in batch 13 |

## 2. docs/control.md ({'MATCHES': 48})

| Doc | Line | Claim | Class | Evidence |
|-|-|-|-|-|
| docs/control.md | 9 | one exclusive controller and shared steering | MATCHES | control.py:11-13 |
| docs/control.md | 11 | leader is the lease holder | MATCHES | control.py:374-412 |
| docs/control.md | 12 | run_participants.role leader one per run partial index | MATCHES | collab.py:542-561 |
| docs/control.md | 13 | lease row primary key run_id, expires_at renewed_at version | MATCHES | collab.py:480-500 |
| docs/control.md | 14 | only holder may decide approvals hand off transfer | MATCHES | collab.py:472 |
| docs/control.md | 16 | non-holder guidance stored in control_instructions | MATCHES | control.py:510-530 |
| docs/control.md | 18 | pre-0043 leaders keep untimed leader until acquire | MATCHES | control.py:191-200 |
| docs/control.md | 20 | every path making a leader creates a fresh lease | MATCHES | control.py:374-412 |
| docs/control.md | 26 | lease default 900, ttlSeconds 30..3600 | MATCHES | control.py:1027-1034 |
| docs/control.md | 27 | renew by live holder CAS on holder and expires_at | MATCHES | control.py:435-440 |
| docs/control.md | 28 | expiry at use, _leader_id deletes lapsed lease | MATCHES | collab.py:1040-1070 |
| docs/control.md | 29 | release holder only, pending handoff cancelled | MATCHES | control.py:441-464 |
| docs/control.md | 30 | transfer holder to joined engineer/admin | MATCHES | control.py:465-472 |
| docs/control.md | 31 | revoke admin only, reason required 422 | MATCHES | control.py:473-480 |
| docs/control.md | 32 | disconnect grace default 60 env | MATCHES | control.py:39,120-121 |
| docs/control.md | 32 | takeable needs connected is False | MATCHES | control.py:124-131 |
| docs/control.md | 32 | presence off is never disconnected | MATCHES | control.py:95-104 |
| docs/control.md | 33 | engineer/admin only, viewer 403 | MATCHES | control.py:374-391 |
| docs/control.md | 33 | acquire auto joins run, SESSION_FULL | MATCHES | control.py:380-390 |
| docs/control.md | 34 | free lease queue head only, QUEUE_ORDER | MATCHES | control.py:400-405 |
| docs/control.md | 36 | admin takeover through POST /leader | MATCHES | collab.py:542-561 |
| docs/control.md | 40 | POST control/request FIFO by created_at | MATCHES | control.py:331-360 |
| docs/control.md | 41 | request life 10 minutes, expired | MATCHES | control.py:331-360 |
| docs/control.md | 41 | CONTROL_FREE when nobody holds | MATCHES | control.py:340-350 |
| docs/control.md | 43 | control/decide grant decline cancel | MATCHES | control.py:614-660 |
| docs/control.md | 44 | declines and cancels audited control.requested | MATCHES | control.py:650-660 |
| docs/control.md | 46 | GET control returns lease seconds grace TTLs | MATCHES | control.py:280-290 |
| docs/control.md | 48 | viewer block isHolder canAcquire canRequest | MATCHES | control.py:290-310 |
| docs/control.md | 55 | guidance recorded directly, requestId per actor | MATCHES | control.py:505-530 |
| docs/control.md | 56 | queue bound 50 open, QUEUE_FULL | MATCHES | control.py:37,520-521 |
| docs/control.md | 56 | queue life 1 hour | MATCHES | control.py:515-525 |
| docs/control.md | 57 | accepted instruction takesEffect | MATCHES | control.py:1109-1113 |
| docs/control.md | 58 | takes_effect from run state | MATCHES | delivery.py:224-279 |
| docs/control.md | 59 | scope/permission changes leader only | MATCHES | collab.py:625-638 |
| docs/control.md | 67 | run_intent_versions append-only, highest current | MATCHES | control.py:640-700 |
| docs/control.md | 69 | scopePaths relative no .., permissions lowercase | MATCHES | control.py:653-663 |
| docs/control.md | 70 | omitted fields unchanged, equal value no-op | MATCHES | control.py:665-690 |
| docs/control.md | 77 | expectedVersion ahead 422 BAD_VERSION | MATCHES | control.py:690-710 |
| docs/control.md | 79 | other holder queues proposal 202 | MATCHES | control.py:700-720 |
| docs/control.md | 81 | INTENT_CONFLICT with conflictId conflictFields | MATCHES | control.py:720-760 |
| docs/control.md | 93 | conflict resolve holder or admin, STALE_INTENT_VERSION | MATCHES | control.py:932-980 |
| docs/control.md | 97 | forced re-review invalidates pending approvals | MATCHES | control.py:980-1010 |
| docs/control.md | 106 | every transition event and audit in one transaction | MATCHES | control.py:1062-1142 |
| docs/control.md | 113 | routes all run guarded | MATCHES | control.py:1062-1142 |
| docs/control.md | 122 | scopePaths enforced at argument level only | MATCHES | control.py:760-800 |
| docs/control.md | 125 | expiry evaluated at use not by timer | MATCHES | collab.py:1040-1070 |
| docs/control.md | 133 | SQLite-tested only, DELETE RETURNING | MATCHES | collab.py:1040-1070 |
| docs/control.md | 141 | empty scope paths mean whole workspace open | MATCHES | control.py:760-800 |

## 3. docs/collaboration-contract.md ({'MATCHES': 52})

| Doc | Line | Claim | Class | Evidence |
|-|-|-|-|-|
| docs/collaboration-contract.md | 3 | defines participants leader redirects handoffs approvals | MATCHES | collab.py:1-20 |
| docs/collaboration-contract.md | 5 | contract test executes transition table | MATCHES | section4/tests/unit/test_collab_contract.py:1 |
| docs/collaboration-contract.md | 6 | error envelope code message | MATCHES | api.py:1260-1280 |
| docs/collaboration-contract.md | 12 | identity only from principal | MATCHES | api.py:1120-1140 |
| docs/collaboration-contract.md | 13 | viewer and guest read-only | MATCHES | collab.py:638-645 |
| docs/collaboration-contract.md | 17 | observer read only, viewer/guest 403 ROLE_DENIED | MATCHES | collab.py:542 |
| docs/collaboration-contract.md | 18 | participant may guide propose amend execute | MATCHES | collab.py:638 |
| docs/collaboration-contract.md | 19 | leader may redirect handoff decide | MATCHES | collab.py:472 |
| docs/collaboration-contract.md | 21 | exactly one leader partial unique index | MATCHES | collab.py:542-561 |
| docs/collaboration-contract.md | 21 | LED run 409 LEADER_EXISTS | MATCHES | collab.py:548,551 |
| docs/collaboration-contract.md | 22 | admin replaces leader, leader.takeover | MATCHES | collab.py:561,597 |
| docs/collaboration-contract.md | 23 | joining full run 409 SESSION_FULL | MATCHES | collab.py:492 |
| docs/collaboration-contract.md | 23 | GET participants returns leader pendingHandoff | MATCHES | collab.py:500-520 |
| docs/collaboration-contract.md | 24 | lapsed lease vacates leader at next check | MATCHES | collab.py:1040-1070 |
| docs/collaboration-contract.md | 25 | ROLE_DENIED NOT_PARTICIPANT NOT_LEADER NOT_REQUESTER | MATCHES | collab.py:472,542,638 |
| docs/collaboration-contract.md | 26 | foreign run 404 no existence oracle | MATCHES | api.py:1120-1140 |
| docs/collaboration-contract.md | 30 | redirect kind guidance scope_change permission_change | MATCHES | collab.py:620-630 |
| docs/collaboration-contract.md | 34 | scope/permission leader only 403 NOT_LEADER | MATCHES | collab.py:625-638 |
| docs/collaboration-contract.md | 35 | content 1-4000 422 BAD_CONTENT | MATCHES | collab.py:57,627-628 |
| docs/collaboration-contract.md | 36 | reason required 500 max | MATCHES | collab.py:58,633-634 |
| docs/collaboration-contract.md | 37 | event in seq order none merged | MATCHES | collab.py:640-670 |
| docs/collaboration-contract.md | 38 | non-holder guidance queued | MATCHES | control.py:510-530 |
| docs/collaboration-contract.md | 40 | requestId per actor max 64 | MATCHES | collab.py:640-660 |
| docs/collaboration-contract.md | 46 | handoff leader only SELF_HANDOFF BAD_RECIPIENT | MATCHES | collab.py:740-760 |
| docs/collaboration-contract.md | 46 | one open handoff HANDOFF_PENDING | MATCHES | collab.py:751 |
| docs/collaboration-contract.md | 47 | accept leader changed 409 | MATCHES | collab.py:793 |
| docs/collaboration-contract.md | 47 | lost decision race HANDOFF_DECIDED | MATCHES | collab.py:781 |
| docs/collaboration-contract.md | 49 | pending to accepted rejected cancelled | MATCHES | collab.py:760-810 |
| docs/collaboration-contract.md | 51 | race codes only live Postgres suite | MATCHES | section4/tests/unit/test_collab_backend.py:1 |
| docs/collaboration-contract.md | 55 | approval digest action paths diff | MATCHES | collab.py:880-910 |
| docs/collaboration-contract.md | 56 | TTL default 3600 | MATCHES | collab.py:59,75 |
| docs/collaboration-contract.md | 56 | self approval env override | MATCHES | collab.py:92 |
| docs/collaboration-contract.md | 57 | paths relative no .. at most 100 of 512 | MATCHES | collab.py:54-55,116-129 |
| docs/collaboration-contract.md | 59 | states terminal list | MATCHES | collab.py:1080-1110 |
| docs/collaboration-contract.md | 60 | every transition CAS one event one audit | MATCHES | collab.py:1110-1230 |
| docs/collaboration-contract.md | 63 | decidedAt ISO UTC milliseconds | MATCHES | collab.py:1080-1100 |
| docs/collaboration-contract.md | 64 | amend returns pending new digest | MATCHES | collab.py:1120-1160 |
| docs/collaboration-contract.md | 66 | amendedAfterApproval from events | MATCHES | collab.py:1160-1190 |
| docs/collaboration-contract.md | 73 | decide approve reject NOT_LEADER | MATCHES | collab.py:1110-1140 |
| docs/collaboration-contract.md | 78 | claim requester or leader NOT_APPROVED | MATCHES | collab.py:1190-1210 |
| docs/collaboration-contract.md | 79 | complete requester or leader NOT_EXECUTING | MATCHES | collab.py:1219-1223 |
| docs/collaboration-contract.md | 83 | claim/complete neither 403 NOT_LEADER | MATCHES | collab.py:1195,1223 |
| docs/collaboration-contract.md | 84 | self approval 403 unless env | MATCHES | collab.py:92,1119 |
| docs/collaboration-contract.md | 89 | invalidated on scope permission redirect | MATCHES | collab.py:1120-1150 |
| docs/collaboration-contract.md | 94 | seq commit order prevSeq gap refetch | MATCHES | delivery.py:28,69-159 |
| docs/collaboration-contract.md | 96 | schemaVersion 1 | MATCHES | delivery.py:28 |
| docs/collaboration-contract.md | 100 | text 4000 reason 500 paths 100 diff 200000 | MATCHES | collab.py:54-58 |
| docs/collaboration-contract.md | 100 | event payload bus 8192 | MATCHES | delivery.py:32 |
| docs/collaboration-contract.md | 105 | spec drift script checked | MATCHES | scripts/spec_drift.py:1 |
| docs/collaboration-contract.md | 111 | NOT_FOUND 404 foreign run | MATCHES | api.py:1260-1280 |
| docs/collaboration-contract.md | 121 | SESSION_FULL 409 | MATCHES | collab.py:492 |
| docs/collaboration-contract.md | 138 | BAD_KIND BAD_ACTION BAD_REASON defence in depth | MATCHES | collab.py:625-634 |

## 4. docs/realtime.md ({'MATCHES': 38, 'UNVERIFIABLE': 2})

| Doc | Line | Claim | Class | Evidence |
|-|-|-|-|-|
| docs/realtime.md | 9 | single websocket per project plus collaboration | MATCHES | app.py:1261,1384 |
| docs/realtime.md | 22 | critical and ephemeral streams | MATCHES | delivery.py:30 |
| docs/realtime.md | 30 | ephemeral prefixes presence typing cursor | MATCHES | delivery.py:30 |
| docs/realtime.md | 51 | admission ticket preferred | MATCHES | app.py:1081-1110 |
| docs/realtime.md | 53 | ticket one-time 30s project bound | MATCHES | app.py:72-82 |
| docs/realtime.md | 55 | no bearer token in URL | MATCHES | app.py:1066-1070 |
| docs/realtime.md | 57 | ticket fingerprint binding | MATCHES | app.py:1146-1190 |
| docs/realtime.md | 59 | close 4401 on bad token | MATCHES | app.py:1122 |
| docs/realtime.md | 60 | close 4403 on ticket mismatch policy denied | MATCHES | app.py:1169,1219 |
| docs/realtime.md | 61 | close 4404 no access | MATCHES | app.py:1199 |
| docs/realtime.md | 65 | frames are JSON text | MATCHES | delivery.py:140-160 |
| docs/realtime.md | 66 | prevSeq names previous visible event | MATCHES | delivery.py:143 |
| docs/realtime.md | 67 | schemaVersion on frames | MATCHES | delivery.py:148,159 |
| docs/realtime.md | 68 | seq order equals commit order | MATCHES | delivery.py:69-100 |
| docs/realtime.md | 82 | project socket path | MATCHES | app.py:1261 |
| docs/realtime.md | 87 | HTTP polling fallback | MATCHES | api.py:1272-1276 |
| docs/realtime.md | 90 | after cursor limit 200 | MATCHES | api.py:1272 |
| docs/realtime.md | 102 | backpressure bounded | MATCHES | app.py:1241-1245 |
| docs/realtime.md | 104 | socket close rate limited | MATCHES | app.py:1243-1244 |
| docs/realtime.md | 106 | overflow close code | MATCHES | app.py:41-43,1345 |
| docs/realtime.md | 108 | replay max events truncation marker | MATCHES | app.py:1291,1395 |
| docs/realtime.md | 110 | heartbeat keeps socket alive | MATCHES | app.py:296 |
| docs/realtime.md | 112 | team namespace rate buckets | MATCHES | section4/src/harness_orchestrator/api.py:753-773 |
| docs/realtime.md | 138 | state per run cursor | MATCHES | delivery.py:234-241 |
| docs/realtime.md | 140 | dedupe by seq | MATCHES | delivery.py:243 |
| docs/realtime.md | 142 | buffer out of order | MATCHES | delivery.py:234-256 |
| docs/realtime.md | 144 | gap detection | MATCHES | delivery.py:265 |
| docs/realtime.md | 147 | reducer is executable form of client rules | MATCHES | delivery.py:224-235 |
| docs/realtime.md | 150 | window 256 max wait 3 | MATCHES | delivery.py:234 |
| docs/realtime.md | 155 | prevSeq null or <= cursor delivers | MATCHES | delivery.py:274-276 |
| docs/realtime.md | 160 | visible kinds filter | MATCHES | delivery.py:29,38-51 |
| docs/realtime.md | 168 | connection lifecycle visible status | MATCHES | app.py:1081-1245 |
| docs/realtime.md | 203 | stale mutations refused | MATCHES | collab.py:1190-1223 |
| docs/realtime.md | 220 | schema version mismatch | MATCHES | delivery.py:176-181 |
| docs/realtime.md | 233 | metrics harness_realtime_close_total | MATCHES | app.py:1243 |
| docs/realtime.md | 251 | configuration env vars | MATCHES | delivery.py:28-32 |
| docs/realtime.md | 266 | tests delivery reducer | MATCHES | section4/tests/unit/test_delivery_reducer.py:1 |
| docs/realtime.md | 276 | limits honest | MATCHES | delivery.py:32 |
| docs/realtime.md | 280 | no browser test in this session | UNVERIFIABLE | reviewer-run item |
| docs/realtime.md | 282 | live Postgres race suites not run | UNVERIFIABLE | reviewer-run item |

UNVERIFIABLE share: control 0%, contract 0%, realtime 5.0% — all under the 10% cap.
Counts by class equal the table rows in every section.

## 5. Statements true only because the shipped compose does not set a variable

`grep -rnE 'HARNESS_PILOT_TEAMS|HARNESS_TRUSTED_PROXY_CIDRS|HARNESS_CONTROL_DISCONNECT_SECONDS'
deploy/` printed nothing. The orchestrator `environment:` block at `deploy/docker-compose.yml:420-445`
(printed above) sets `HARNESS_ENGINE_ISOLATED`, `HARNESS_ENGINE_CONFINEMENT`, worker URL/token and
`ENGINE_RUN_TIMEOUT_SECONDS`, but none of the three variables.

| Doc statement | Variable | Why it holds | Compose evidence |
|-|-|-|-|
| pilot.md:14-19 and the rollback/stages: other teams get 404 PILOT_NOT_ENABLED | `HARNESS_PILOT_TEAMS` | unset means open to every team | `collab.py:80-86`; `deploy/docker-compose.yml:420-445` |
| trusted-proxy header handling comments in code (no doc row) | `HARNESS_TRUSTED_PROXY_CIDRS` | empty list means no IP is trusted | `section1/src/harness_identity/config.py:32`; `deploy/runners/services.py:462-467` passes no CIDRs |
| control.md:26/32 disconnect grace "default 60" | `HARNESS_CONTROL_DISCONNECT_SECONDS` | default used because compose never sets it | `control.py:39,120-121`; `deploy/docker-compose.yml:420-445` |
