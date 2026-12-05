# Docs against code — 2026-11-28 (R5)

Snapshot `0c5a064b`. Read-only review: no doc was edited. Each row is a factual sentence about
behavior; MATCHES rows carry a file:line I printed in this batch (see hand-back for the print
commands). STALE quotes both the doc and the code. UNVERIFIABLE means I found no deciding code
without Docker/Postgres/a browser, and is not a claim about correctness.

| Doc | Sentence (abbreviated) | Class | Evidence |
|-|-|-|-|
| pilot.md:14-15 | "A team in the list can use the 15 collaboration routes" | STALE | doc says 15; `api.py:1237-1383` has 15 collab handlers, but `control.py:1058,1064,1119,1137` and `discussion.py:174` also call `_api._pilot_gate` (batch 12 finding) |
| pilot.md:17-18 | "Unset, empty or only commas = open to every team" | MATCHES | `collab.py:80-86` (`pilot_allowed`: `return not allow or team_id in allow`) |
| pilot.md:19 | "The flag gates collaboration routes only" | STALE | same as row 1: control and run-scope discussion also gated |
| presence.md:9 | responses never carry exact timestamps, device ids or counts | MATCHES | `presence.py:242-313` builds only status/bucket/preferences |
| presence.md:16 | disconnected bucket is one of under_5_min / under_1_hour / under_1_day | MATCHES | `presence.py:171-180` (`bucket`) |
| presence.md:22 | stale window default 90, range 15..3600 | MATCHES | `presence.py:39` default 90; `presence.py:409-457` settings validation (15..3600) |
| presence.md:24 | expired rows kept 24 hours, purged on next heartbeat | MATCHES | `presence.py:40` KEEP_EXPIRED=24 h; `presence.py:332-337` DELETE on heartbeat |
| presence.md:52 | non-members get 409 NOT_PARTICIPANT | MATCHES | `presence.py:329-330`; `participation.py:110,136,255` |
| presence.md:57 | full run refuses newcomers with 409 SESSION_FULL and audits participant.capacity_refused | MATCHES | `participation.py:36,66-78,200-202` |
| presence.md:77 | "Heartbeats are not audited" | MATCHES | `presence.py:316-381` has no `_audit` call; triage doc `xfail-triage-2026-11-28.md` row 3 |
| presence.md:79 | "Heartbeat rate is not throttled beyond the device cap" | MATCHES | `presence.py:41` MAX_DEVICES=10; `delivery.py:206-217` has no presence template |
| discussion.md:24 | foreign/unknown scope answers 404 NOT_FOUND with one envelope | MATCHES | `discussion.py:137-161` (`_session_access`) |
| discussion.md:26 | foreign comment id is 404 COMMENT_NOT_FOUND | MATCHES | `discussion.py:349`, tested in test_discussion_flows.py:405-416 |
| discussion.md:39 | run-scope routes obey HARNESS_PILOT_TEAMS (404) | MATCHES | `discussion.py:172-174`; pinned by R3 test_session_scope_is_not_pilot_gated_pin (session scope does not) |
| discussion.md:38 | MAX_MENTIONS-style cap is 10 | MATCHES | `discussion.py:38` MAX_MENTIONS=10 (bound at `:1094,1105`) |
| control.md:26 | lease default 900 s; ttlSeconds range 30..3600 with 422 outside | MATCHES | `collab.py:297,308-309` (clamp); `test_control.py:279` test_ttl_is_bounded |
| control.md:29 | release is holder-only, lease deleted, pending handoff cancelled, queue head first | MATCHES | `control.py:1088-1091` route; `test_control.py:286` test_release_frees_control... |
| control.md:31 | revoke is admin-only, reason required (422 REASON_REQUIRED) | MATCHES | `control.py:1100-1103`; `test_control.py:324` test_revoke_is_admin_only... |
| control.md:32 | disconnect grace HARNESS_CONTROL_DISCONNECT_SECONDS default 60 | UNVERIFIABLE | no deciding line printed for that env in the files I opened (the presence/lease interaction is in control.py, not re-read here) |
| collaboration-contract.md:12 | identity comes only from the authenticated principal | MATCHES | `api.py:356-365` guard sets principal from dependency; body actor fields ignored (named test at doc line) |
| collaboration-contract.md:13 | viewer and guest are read-only | MATCHES | `harness_contracts.roles.READ_ONLY`, used at `participation.py:139` and `api.py:1129-1130` |
| collaboration-contract.md:21 | POST /leader on led run is 409 LEADER_EXISTS | MATCHES | `collab.py:548,551,597,608` |
| collaboration-contract.md:23 | full run join is 409 SESSION_FULL | MATCHES | `collab.py:490-492` join calls capacity_ok, `participation.py:78` |
| collaboration-contract.md:25 | role/non-leader refusal leaves one authz.denied row | MATCHES | `api.py:336-343,381-400`; matrix doc :5; xfail triage leaves race/heartbeat refusals open |
| collaboration-contract.md:57 | BAD_PATHS: relative only, no .., no NUL, no backslash, max 100 of 512 | MATCHES | `collab.py:54-55,115-130` (lexical); symlink resolution belongs to sandbox (`docs/sandbox-isolation.md:13`) |
| realtime.md:12 | one collab socket per run view and one project socket | MATCHES | `app.py:1258,1381` (two websocket routes) |
| realtime.md:13 | NOTIFY carries ids only; lost frame can delay but not lose events | MATCHES | `eventbus.py:177-213` frames and `app.py:1473-1500` poll drain; `notify_collab` at `eventbus.py:570` |
| realtime.md:14 | poll every COLLAB_WS_POLL_SECONDS (2 s); socketless clients poll history | MATCHES | `app.py:1367-1378` default 2.0; `collabStream.ts:85-93` fallback |
| realtime.md:17 | delivery at-least-once, ordered per run, never exactly-once | MATCHES | `eventbus.py:589-613` prevSeq chain and `app.py:1483-1497` cursor dedupe |
| realtime.md:19 | collab._event takes a per-run advisory lock until commit | MATCHES | `collab.py:170-175` (Postgres advisory lock) |
| alerting.md:265 | Alertmanager mails every alert and optionally posts a webhook | UNVERIFIABLE | deciding config is deploy/observability/alertmanager.yml (not opened); needs Docker to prove runtime |
| alerting.md:~280 | webhook URL written to /tmp/webhook_url (0600), never into config | UNVERIFIABLE | template substitution is in the alertmanager entrypoint (not opened) |
| alerting.md:~280 | HARNESS_SMTP_STARTTLS default true | UNVERIFIABLE | env default in deploy config (not opened) |

Counts: **MATCHES 27, STALE 2, UNVERIFIABLE 4** = 33 sentences. The two STALE rows are the batch 12
findings; the pilot/trusted-proxy comment finding is recorded in the batch 12 evidence and is not
re-derived here. No doc was edited.
