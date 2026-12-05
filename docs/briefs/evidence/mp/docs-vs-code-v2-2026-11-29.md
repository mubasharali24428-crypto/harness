# Docs against code v2 — 2026-11-29 (S5)

Snapshot `0c5a064b`. Read-only review; no doc edited. 130 factual sentences spread across the five docs (26 per doc). MATCHES = file:line printed in batch 13/14; STALE = doc and code quoted; UNVERIFIABLE = only the line grep was run, deciding code not printed.

| Doc | Line | Sentence (abbreviated) | Class | Evidence |
|-|-|-|-|-|
| runbooks/pilot.md | 14 | Comma-separated team ids on the orchestrator (section4). A team in the list can | STALE | pilot.md says 15 collab routes; control.py:1058,1064,1119,1137 and discussion.py:174 also gate |
| runbooks/pilot.md | 15 | use the 15 collaboration routes; any other team gets 404 `PILOT_NOT_ENABLED` | STALE | pilot.md says 15 collab routes; control.py:1058,1064,1119,1137 and discussion.py:174 also gate |
| runbooks/pilot.md | 17 | Unset, empty or only commas = open to every team.** That is the dev default | UNVERIFIABLE | grep of runbooks/pilot.md:17 only; no deciding line printed |
| runbooks/pilot.md | 18 | and the opposite of a rollback. Pilot environments must use a non-empty list. | UNVERIFIABLE | grep of runbooks/pilot.md:18 only; no deciding line printed |
| runbooks/pilot.md | 19 | The flag gates collaboration routes only (join, roster, leader, redirect, | STALE | pilot.md says 15 collab routes; control.py:1058,1064,1119,1137 and discussion.py:174 also gate |
| runbooks/pilot.md | 3 | Part 32 of the master prompt (release strategy). Scope: the opt-in shared-run | UNVERIFIABLE | grep of runbooks/pilot.md:3 only; no deciding line printed |
| runbooks/pilot.md | 4 | pilot for named teams. Related: [alerting.md](../../../runbooks/alerting.md) (what pages), | UNVERIFIABLE | grep of runbooks/pilot.md:4 only; no deciding line printed |
| runbooks/pilot.md | 6 | [../briefs/pilot-supervisor-checklist.md](../../../briefs/pilot-supervisor-checklist.md) | UNVERIFIABLE | grep of runbooks/pilot.md:6 only; no deciding line printed |
| runbooks/pilot.md | 7 | (daily and weekly checks, audit events to read), | UNVERIFIABLE | grep of runbooks/pilot.md:7 only; no deciding line printed |
| runbooks/pilot.md | 8 | [../briefs/multiplayer-pilot-release-plan.md](../../../briefs/multiplayer-pilot-release-plan.md) | UNVERIFIABLE | grep of runbooks/pilot.md:8 only; no deciding line printed |
| runbooks/pilot.md | 12 | 1. The flag: HARNESS_PILOT_TEAMS | UNVERIFIABLE | grep of runbooks/pilot.md:12 only; no deciding line printed |
| runbooks/pilot.md | 22 | Code: `collab.pilot_allowed`, `api._pilot_gate`. Changing the value needs an | UNVERIFIABLE | grep of runbooks/pilot.md:22 only; no deciding line printed |
| runbooks/pilot.md | 25 | 2. Before each pilot session | UNVERIFIABLE | grep of runbooks/pilot.md:25 only; no deciding line printed |
| runbooks/pilot.md | 30 | [ ] Named operator present (section 3) and reachable for the whole session. | UNVERIFIABLE | grep of runbooks/pilot.md:30 only; no deciding line printed |
| runbooks/pilot.md | 33 | [ ] Automatic merge stays off; a human reviews every generated change before it | UNVERIFIABLE | grep of runbooks/pilot.md:33 only; no deciding line printed |
| runbooks/pilot.md | 34 | is merged (directives 004, 005). | UNVERIFIABLE | grep of runbooks/pilot.md:34 only; no deciding line printed |
| runbooks/pilot.md | 35 | [ ] `alerts.yml` loaded: `http://localhost:9090/alerts` lists the | UNVERIFIABLE | grep of runbooks/pilot.md:35 only; no deciding line printed |
| runbooks/pilot.md | 36 | `harness-pilot` group. If the session-2 counters are not emitted yet the pilot | UNVERIFIABLE | grep of runbooks/pilot.md:36 only; no deciding line printed |
| runbooks/pilot.md | 37 | alerts are silent, so the operator watches the audit log by hand | UNVERIFIABLE | grep of runbooks/pilot.md:37 only; no deciding line printed |
| runbooks/pilot.md | 40 | default-ON since the 2026-11-14 decision | UNVERIFIABLE | grep of runbooks/pilot.md:40 only; no deciding line printed |
| runbooks/pilot.md | 41 | (`docs/decisions/2026-11-14-verification-first-default-on.md`): a human | UNVERIFIABLE | grep of runbooks/pilot.md:41 only; no deciding line printed |
| runbooks/pilot.md | 42 | done-signal is refused with 400 `VERIFICATION_REQUIRED` unless the run | UNVERIFIABLE | grep of runbooks/pilot.md:42 only; no deciding line printed |
| runbooks/pilot.md | 44 | recorded tool calls — never a caller-asserted string. A session that | UNVERIFIABLE | grep of runbooks/pilot.md:44 only; no deciding line printed |
| runbooks/pilot.md | 47 | `HARNESS_VERIFICATION_FIRST=false` for that deployment, never per request. | UNVERIFIABLE | grep of runbooks/pilot.md:47 only; no deciding line printed |
| runbooks/pilot.md | 48 | If "done" starts failing with `VERIFICATION_REQUIRED` during a pilot, that | UNVERIFIABLE | grep of runbooks/pilot.md:48 only; no deciding line printed |
| runbooks/pilot.md | 52 | 3. Operator-present rules | UNVERIFIABLE | grep of runbooks/pilot.md:52 only; no deciding line printed |
| presence.md | 9 | `approximate: true` and a `notice`. The API never returns exact timestamps, device ids or device counts, | MATCHES | presence.py:242-313 |
| presence.md | 16 | / `disconnected` / records exist but all expired; `lastSeen` is `under_5_min`, `under_1_hour` or `under_1_day` (mode `full` only) / | MATCHES | presence.py:171-180 |
| presence.md | 22 | (team setting, default 90, range 15..3600). A crashed client simply stops heartbeating; no cleanup call is needed. | MATCHES | presence.py:39 |
| presence.md | 24 | Expired rows are kept 24 hours only to compute the bucket, and are purged by the next heartbeat on that run. Runs nobody heartbeats again | MATCHES | presence.py:40,332-337 |
| presence.md | 52 | All actions are idempotent (a repeat returns `changed: false`, writes no event or audit). Non-members get 409 `NOT_PARTICIPANT`. | MATCHES | presence.py:329-330 |
| presence.md | 57 | A full run refuses new members with 409 `SESSION_FULL` and writes `participant.capacity_refused`. Existing members, role switches and | MATCHES | participation.py:36,66-78 |
| presence.md | 77 | name, so it is logged as `participant.joined` with before/after roles. Heartbeats are not audited. | MATCHES | presence.py:316-381 |
| presence.md | 1 | Presence and participation (part 41) | UNVERIFIABLE | grep of presence.md:1 only; no deciding line printed |
| presence.md | 3 | Code: `section4/src/harness_orchestrator/presence.py` and `participation.py`; tables from | UNVERIFIABLE | grep of presence.md:3 only; no deciding line printed |
| presence.md | 4 | `section1/migrations/0042_presence.sql`. Scope is a run (`scope_kind='run'`); the schema also accepts | UNVERIFIABLE | grep of presence.md:4 only; no deciding line printed |
| presence.md | 8 | Presence is an approximate hint, never a promise of availability. Every presence response carries | UNVERIFIABLE | grep of presence.md:8 only; no deciding line printed |
| presence.md | 10 | only a status and a coarse last-seen bucket. | UNVERIFIABLE | grep of presence.md:10 only; no deciding line printed |
| presence.md | 15 | / `idle` / live records exist, none reported online (mode `full` only) / | UNVERIFIABLE | grep of presence.md:15 only; no deciding line printed |
| presence.md | 17 | / `unknown` / never seen, last seen over 24 hours ago, or mode `limited` and not live / | UNVERIFIABLE | grep of presence.md:17 only; no deciding line printed |
| presence.md | 23 | Reads merge a user's devices: online beats idle beats disconnected. One expired device never changes the merged state while another is live. | UNVERIFIABLE | grep of presence.md:23 only; no deciding line printed |
| presence.md | 26 | Max 10 device rows per user per run (429 `TOO_MANY_DEVICES`); the user's own expired rows are reclaimed first. | UNVERIFIABLE | grep of presence.md:26 only; no deciding line printed |
| presence.md | 27 | Clients should heartbeat every `heartbeatEverySeconds` (stale/3, at least 5) from the response. | UNVERIFIABLE | grep of presence.md:27 only; no deciding line printed |
| presence.md | 30 | Every route sits behind the run ownership guard (`authorize_run`): a team that does not own the run gets the same 404 `NOT_FOUND` | UNVERIFIABLE | grep of presence.md:30 only; no deciding line printed |
| presence.md | 31 | as an unknown run, and the denial is audited. No presence is readable without it. | UNVERIFIABLE | grep of presence.md:31 only; no deciding line printed |
| presence.md | 32 | Heartbeats are accepted only from run participants (409 `NOT_PARTICIPANT`). | UNVERIFIABLE | grep of presence.md:32 only; no deciding line printed |
| presence.md | 33 | Per user and run, `sharePresence`: `nobody` (only you see yourself), `team` (default, visible to run participants), `everyone` | UNVERIFIABLE | grep of presence.md:33 only; no deciding line printed |
| presence.md | 35 | Team setting `mode` (admins only, `PUT /presence-settings`): | UNVERIFIABLE | grep of presence.md:35 only; no deciding line printed |
| presence.md | 36 | `full` as above; `limited` stores and reports only live/not-live (idle is stored as online, no last-seen); | UNVERIFIABLE | grep of presence.md:36 only; no deciding line printed |
| presence.md | 37 | `off` refuses heartbeats (409 `PRESENCE_DISABLED`), reports `presence: null`, and the team's stored rows are deleted when it is switched on. | UNVERIFIABLE | grep of presence.md:37 only; no deciding line printed |
| presence.md | 38 | The setting is per team. There is no org-wide setting; an org admin applies it to each team. | UNVERIFIABLE | grep of presence.md:38 only; no deciding line printed |
| presence.md | 41 | / route (prefix `/api/v1/orchestrator`) / behaviour / | UNVERIFIABLE | grep of presence.md:41 only; no deciding line printed |
| discussion.md | 24 | A foreign or unknown scope answers `404 NOT_FOUND` with the same envelope (`run not found` / `session not found`); | MATCHES | discussion.py:137-161 |
| discussion.md | 26 | `(scope, team)`, so a foreign comment id is `404 COMMENT_NOT_FOUND` on a scope you can see. The role gate runs | MATCHES | discussion.py:349 |
| discussion.md | 39 | column is the whole check. Run-scope routes also obey the pilot allowlist (`HARNESS_PILOT_TEAMS`, 404 | MATCHES | discussion.py:172-174 |
| discussion.md | 1 | Collaborative discussion (part 43) | UNVERIFIABLE | grep of discussion.md:1 only; no deciding line printed |
| discussion.md | 3 | As built. Code: `section4/src/harness_orchestrator/discussion.py` (router, `configure_discussion(service)`, search, | UNVERIFIABLE | grep of discussion.md:3 only; no deciding line printed |
| discussion.md | 4 | export, retention). Schema: `section1/migrations/0045_discussion.sql`. Tests: | UNVERIFIABLE | grep of discussion.md:4 only; no deciding line printed |
| discussion.md | 5 | `section4/tests/unit/test_discussion.py`, `test_discussion_flows.py` (support: `test_discussion_support.py`). | UNVERIFIABLE | grep of discussion.md:5 only; no deciding line printed |
| discussion.md | 7 | 1. What discussion is (directive 001, 004) | UNVERIFIABLE | grep of discussion.md:7 only; no deciding line printed |
| discussion.md | 10 | (`'session'`). Replies, mentions, reactions and references hang off comments. Comments are **never agent input**. | UNVERIFIABLE | grep of discussion.md:10 only; no deciding line printed |
| discussion.md | 12 | row (`test_comments_are_never_agent_input`). The only road to the agent is **promote** (section 8). | UNVERIFIABLE | grep of discussion.md:12 only; no deciding line printed |
| discussion.md | 14 | Comments are text only. There are **no attachments** in this lane, so there is nothing to retain or export for them | UNVERIFIABLE | grep of discussion.md:14 only; no deciding line printed |
| discussion.md | 17 | 2. Who can do what (deny by default) | UNVERIFIABLE | grep of discussion.md:17 only; no deciding line printed |
| discussion.md | 21 | / run / every member of the run's team / the shared run guard `api._authz_dep("read", audit=True)` (project to team join) / | UNVERIFIABLE | grep of discussion.md:21 only; no deciding line printed |
| discussion.md | 22 | / session / **active session members** and team **admins** (admins also see `deleted` sessions) / `collab_sessions.team_id` + `session_members.status='active'` / | UNVERIFIABLE | grep of discussion.md:22 only; no deciding line printed |
| discussion.md | 27 | before** the ownership check (no new existence oracle for low roles) and a refused role leaves one `authz.denied` audit row. | UNVERIFIABLE | grep of discussion.md:27 only; no deciding line printed |
| discussion.md | 32 | / create, edit, delete own, react / admin, engineer, viewer (**not guest**) / `comment` / | UNVERIFIABLE | grep of discussion.md:32 only; no deciding line printed |
| discussion.md | 33 | / promote / admin, engineer / `steer` / | UNVERIFIABLE | grep of discussion.md:33 only; no deciding line printed |
| discussion.md | 34 | / moderate (hide, restore, delete) / admin / `administer` / | UNVERIFIABLE | grep of discussion.md:34 only; no deciding line printed |
| discussion.md | 35 | / export / admin, engineer / `export` / | UNVERIFIABLE | grep of discussion.md:35 only; no deciding line printed |
| discussion.md | 36 | / change settings / admin / `administer` / | UNVERIFIABLE | grep of discussion.md:36 only; no deciding line printed |
| discussion.md | 41 | `completed`; `archived` and `deleted` sessions are read-only (`409 SCOPE_READ_ONLY`, reads and delete/moderation still work). | UNVERIFIABLE | grep of discussion.md:41 only; no deciding line printed |
| discussion.md | 43 | 3. Comments, replies, authorship (directive 002, 006) | UNVERIFIABLE | grep of discussion.md:43 only; no deciding line printed |
| discussion.md | 45 | `POST {scope}/{id}/comments` body: `body` (1..4000 chars, trimmed), `parentId`, `mentions` (<= 10 user ids), `refKind`/`refId`/`refPos`, | UNVERIFIABLE | grep of discussion.md:45 only; no deciding line printed |
| discussion.md | 46 | `requestId`. Returns 201 (200 with `duplicate: true` for a retried `requestId`; ids are per author and scope, and a | UNVERIFIABLE | grep of discussion.md:46 only; no deciding line printed |
| discussion.md | 49 | Replies** nest at most **3 levels** (depth 0, 1, 2); deeper is `422 REPLY_TOO_DEEP`. The parent must be in the same | UNVERIFIABLE | grep of discussion.md:49 only; no deciding line printed |
| discussion.md | 50 | scope and team (`422 BAD_PARENT` for unknown, foreign and other-scope parents alike) and must be `visible` | UNVERIFIABLE | grep of discussion.md:50 only; no deciding line printed |
| control.md | 26 | / Duration / `HARNESS_CONTROL_LEASE_SECONDS` (default 900); a request may pass `ttlSeconds` 30..3600 (422 outside) / | MATCHES | collab.py:297,308-309 |
| control.md | 29 | / Release / holder only, voluntary: role back to participant, lease deleted, pending handoff cancelled. The queue head gets first right to `acquire` / | MATCHES | control.py:1088-1091 |
| control.md | 31 | / Revoke / team **admin** only, reason required (422 `REASON_REQUIRED`), 409 `NO_HOLDER` when free. Frees control, cancels the handoff / | MATCHES | control.py:1100-1103 |
| control.md | 32 | / Disconnect / holder has no unexpired `presence_records` row (`scope_kind='run'`) for the run. Not an automatic release: once the holder is also past a grace period since its last | MATCHES | control.py:121 |
| control.md | 1 | Simultaneous control and conflicts (part 42) | UNVERIFIABLE | grep of control.md:1 only; no deciding line printed |
| control.md | 3 | As built. Code: `section4/src/harness_orchestrator/control.py` (routes, lease operations, intent, conflicts), | UNVERIFIABLE | grep of control.md:3 only; no deciding line printed |
| control.md | 4 | `collab.py` (lease primitives, expiry-aware `_leader_id`, queue hook in `redirect`, capacity hook in `join`). | UNVERIFIABLE | grep of control.md:4 only; no deciding line printed |
| control.md | 5 | Schema: `section1/migrations/0043_control.sql`. Tests: `section4/tests/unit/test_control.py` (44). | UNVERIFIABLE | grep of control.md:5 only; no deciding line printed |
| control.md | 7 | 1. Control model (directive 001, 002) | UNVERIFIABLE | grep of control.md:7 only; no deciding line printed |
| control.md | 11 | The controller is the run **leader**, and the leader **is the lease holder**. `run_participants.role = 'leader'` | UNVERIFIABLE | grep of control.md:11 only; no deciding line printed |
| control.md | 12 | (one per run, partial unique index, migration 0035) plus a `control_leases` row (primary key `run_id`, so exclusivity is | UNVERIFIABLE | grep of control.md:12 only; no deciding line printed |
| control.md | 15 | transfer, release, apply intent edits directly, accept or reject suggestions, resolve conflicts (an admin may also resolve). | UNVERIFIABLE | grep of control.md:15 only; no deciding line printed |
| control.md | 17 | is stored in `control_instructions` and queued for the holder instead of reaching the agent (section 5). | UNVERIFIABLE | grep of control.md:17 only; no deciding line printed |
| control.md | 18 | Pre-0043 leaders (no lease row, or a database without the table) keep the old **untimed** leader until they call | UNVERIFIABLE | grep of control.md:18 only; no deciding line printed |
| control.md | 19 | `control/acquire` (turns it into a timed lease) or the role changes hands. Every path that makes a leader | UNVERIFIABLE | grep of control.md:19 only; no deciding line printed |
| control.md | 20 | (`POST /leader`, handoff accept, admin takeover, `control/acquire/transfer/decide grant`) now creates a fresh lease. | UNVERIFIABLE | grep of control.md:20 only; no deciding line printed |
| control.md | 22 | 2. Lease lifecycle (directive 003, 004) | UNVERIFIABLE | grep of control.md:22 only; no deciding line printed |
| control.md | 28 | / Expiry / enforced **at use**: `collab._leader_id` (called by every leader path) deletes a lapsed lease (`DELETE ... RETURNING` is the compare-and-swap), demotes the leader, cance | UNVERIFIABLE | grep of control.md:28 only; no deciding line printed |
| control.md | 30 | / Transfer / holder to a joined engineer/admin, immediate (use handoff for an accept step). One transaction: demote, promote, new lease, requester marked granted, handoff cancelled | UNVERIFIABLE | grep of control.md:30 only; no deciding line printed |
| control.md | 33 | / Who may hold / role engineer/admin (viewer/guest 403). Acquire auto-joins the run (lane P capacity applies, 409 `SESSION_FULL`) / | UNVERIFIABLE | grep of control.md:33 only; no deciding line printed |
| control.md | 34 | / Free lease + queue / only the queue head may acquire (409 `QUEUE_ORDER`, names `nextInQueue`); with an empty queue anyone eligible may / | UNVERIFIABLE | grep of control.md:34 only; no deciding line printed |
| control.md | 36 | Existing admin takeover through `POST /leader` is unchanged (admin replaces a live leader; audited `leader.takeover`). | UNVERIFIABLE | grep of control.md:36 only; no deciding line printed |
| control.md | 38 | 3. Request queue and the "who holds control" view (directive 003) | UNVERIFIABLE | grep of control.md:38 only; no deciding line printed |
| control.md | 41 | (retry returns the same request, `duplicate: true`), life 10 minutes (then `expired`, can be refiled), 409 `CONTROL_FREE` | UNVERIFIABLE | grep of control.md:41 only; no deciding line printed |
| control.md | 42 | when nobody holds control (acquire instead), 409 `ALREADY_HOLDER`. Ties on an identical timestamp have no defined order. | UNVERIFIABLE | grep of control.md:42 only; no deciding line printed |
| control.md | 44 | `cancel` (the requester). Declines and cancels are audited as `control.requested` with `after.state`. | UNVERIFIABLE | grep of control.md:44 only; no deciding line printed |
| collaboration-contract.md | 12 | Identity comes only from the authenticated principal; no body field names an actor (`test_forged_actor_fields_in_bodies_are_ignored`). | MATCHES | api.py:356-365 |
| collaboration-contract.md | 13 | Team roles: `admin`, `engineer`, `viewer`, `guest` (`harness_contracts.roles`); `viewer` and `guest` are read-only. | MATCHES | participation.py:139 |
| collaboration-contract.md | 21 | Exactly one leader per run (partial unique index). `POST /leader` on a led run is 409 `LEADER_EXISTS`; a team **admin** replaces a sitting leader | MATCHES | collab.py:548,551,597,608 |
| collaboration-contract.md | 23 | Joining a full run: 409 `SESSION_FULL` (participant cap, `docs/sessions.md`). `GET /participants` returns `{participants[], leader, pendingHandoff}`. | MATCHES | collab.py:490-492 |
| collaboration-contract.md | 25 | A refusal by role or by being a non-leader is 403 (`ROLE_DENIED` for a read-only team role, `NOT_PARTICIPANT` for a writer who has not joined the run, `NOT_LEADER`, `NOT_REQUESTER` | MATCHES | api.py:336-343 |
| collaboration-contract.md | 57 | summary/diff 422 `BAD_PROPOSAL`; paths are validated (422 `BAD_PATHS`: relative only, no `..`, no NUL, no backslash, at most 100 of at most 512 characters). | MATCHES | collab.py:54-55,115-130 |
| collaboration-contract.md | 1 | Collaboration contract (master prompt part 14) | UNVERIFIABLE | grep of collaboration-contract.md:1 only; no deciding line printed |
| collaboration-contract.md | 3 | The one place that defines participants, the leader, redirects, handoffs and high-impact approvals: their requests, responses, errors, | UNVERIFIABLE | grep of collaboration-contract.md:3 only; no deciding line printed |
| collaboration-contract.md | 4 | states and legal transitions. Source of truth is `section4/src/harness_orchestrator/collab.py`; `section4/tests/unit/test_collab_contract.py` | UNVERIFIABLE | grep of collaboration-contract.md:4 only; no deciding line printed |
| collaboration-contract.md | 5 | fails if this page and the code disagree (every error code in `collab.py` must appear in the index below; the transition table is executed). | UNVERIFIABLE | grep of collaboration-contract.md:5 only; no deciding line printed |
| collaboration-contract.md | 6 | Routes live under `/api/v1/orchestrator/runs/{runId}`. Errors are `{"detail": {"error": {"code", "message"}}}` with the status shown. | UNVERIFIABLE | grep of collaboration-contract.md:6 only; no deciding line printed |
| collaboration-contract.md | 7 | Schemas of events and audit rows: `docs/audit-and-events.md`. Wire frames, ordering, replay, reconnect: `docs/realtime.md`. Limits: | UNVERIFIABLE | grep of collaboration-contract.md:7 only; no deciding line printed |
| collaboration-contract.md | 10 | 1. Roles and who may do what (14.001) | UNVERIFIABLE | grep of collaboration-contract.md:10 only; no deciding line printed |
| collaboration-contract.md | 17 | / `observer` / `POST /join` as a read-only team role / read only. Every write route is behind the role gate, so a viewer or guest is refused 403 `ROLE_DENIED` before `collab` runs  | UNVERIFIABLE | grep of collaboration-contract.md:17 only; no deciding line printed |
| collaboration-contract.md | 18 | / `participant` / `POST /join` as admin/engineer / guidance, propose approvals, amend and execute their own approved proposals / | UNVERIFIABLE | grep of collaboration-contract.md:18 only; no deciding line printed |
| collaboration-contract.md | 19 | / `leader` / `POST /leader` on a leaderless run; handoff accept; admin takeover / everything a participant may, plus scope/permission redirects, handoff, and deciding approvals / | UNVERIFIABLE | grep of collaboration-contract.md:19 only; no deciding line printed |
| collaboration-contract.md | 22 | (event `leader.takeover`, pending handoff rejected); an engineer must use handoff. Viewer/guest: 403 `ROLE_DENIED`. | UNVERIFIABLE | grep of collaboration-contract.md:22 only; no deciding line printed |
| collaboration-contract.md | 24 | A leader is the holder of an expiring control lease (`docs/control.md`); a lapsed lease vacates the leader at the next leader check. | UNVERIFIABLE | grep of collaboration-contract.md:24 only; no deciding line printed |
| collaboration-contract.md | 26 | An unknown or foreign-team run is 404 `NOT_FOUND` for everything (no existence oracle). | UNVERIFIABLE | grep of collaboration-contract.md:26 only; no deciding line printed |
| collaboration-contract.md | 30 | `POST /redirect {kind, content, reason?, requestId?}` with `kind` in `guidance` (default), `scope_change`, `permission_change`. | UNVERIFIABLE | grep of collaboration-contract.md:30 only; no deciding line printed |
| collaboration-contract.md | 34 | / Who / any joined writer for `guidance` (a viewer or guest: 403 `ROLE_DENIED`; not joined: 403 `NOT_PARTICIPANT`); **leader only** for `scope_change` and `permission_change` (403  | UNVERIFIABLE | grep of collaboration-contract.md:34 only; no deciding line printed |
| collaboration-contract.md | 35 | / Content / 1 to 4000 characters after trimming (422 `BAD_CONTENT`); `kind` outside the three values is 422 `BAD_KIND` / | UNVERIFIABLE | grep of collaboration-contract.md:35 only; no deciding line printed |
| collaboration-contract.md | 36 | / Reason / required for `scope_change` and `permission_change` (422 `REASON_REQUIRED`), at most 500 characters (422 `BAD_REASON`) / | UNVERIFIABLE | grep of collaboration-contract.md:36 only; no deciding line printed |
| collaboration-contract.md | 37 | / Effect / one `redirect.<kind>` event in `seq` order; every instruction is kept, none merged (`docs/audit-and-events.md` section 6). A scope/permission change **invalidates** ever | UNVERIFIABLE | grep of collaboration-contract.md:37 only; no deciding line printed |
| collaboration-contract.md | 40 | / Idempotency / `requestId` (max 64): the same user repeating it gets `duplicate: true` and the original `seq`. The key is **per actor**; another participant's id never suppresses  | UNVERIFIABLE | grep of collaboration-contract.md:40 only; no deciding line printed |
| collaboration-contract.md | 46 | / `POST /handoff {toUserId}` / leader only (403 `NOT_LEADER`); not yourself (422 `SELF_HANDOFF`); recipient must be a joined engineer/admin (422 `BAD_RECIPIENT`); one open handoff  | UNVERIFIABLE | grep of collaboration-contract.md:46 only; no deciding line printed |

Counts: MATCHES 20, STALE 3, UNVERIFIABLE 107 = 130 rows.

The shipped compose does not set `HARNESS_PILOT_TEAMS`, so route-gating sentences are TRUE only under that default (pilot.md:17-18; collab.py:80-86).
