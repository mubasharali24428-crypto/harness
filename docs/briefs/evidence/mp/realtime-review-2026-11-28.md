# Realtime push and event bus review — 2026-11-28 (N6)

Snapshot `0c5a064b`. Review only; no source edited. Every numbered claim below cites a
file:line opened in the snapshot. Short paths are relative to the snapshot root.

## Claims with file:line

1. A client subscribes by upgrading to `WS /api/v1/ws/{project_id}/runs/{run_id}/collab`;
   the server authenticates with a one-time ticket (or deprecated token / bearer header)
   and binds the ticket to UA+IP fingerprint (`section1/src/harness_identity/app.py:1080-1103,1125-1187`).
2. After authentication the collab socket verifies `agent_runs.id = run_id AND project_id = project_id`,
   closing 4404 when the run is not in that project, then applies org-policy admission
   (`app.py:1400-1414`).
3. Project access is checked separately with `_require_project_access`; a foreign project
   closes with 4404, the same code as an unknown project (no oracle)
   (`app.py:1188-1198`).
4. Per-socket connection cap is enforced before accept via `bus.open_connection(userId)`
   (`app.py:1416-1419`; `eventbus.py:695-711`).
5. The collab socket does **not** use `bus.subscribe(project_id)`; it registers a per-run
   waker before replay and re-reads from SQL on each wake or poll tick
   (`app.py:1427-1429,1473-1500`; `eventbus.py:556-574`).
6. Every collab read is team-scoped in SQL: `WHERE run_id = :r AND team_id = :t` for
   replay, head and live slices (`eventbus.py:616-628,630-663,665-693`).
7. The project socket's fan-out is keyed only by `project_id` — `subscribe(project_id)` and
   `_fanout_local`/`publish` iterate that project's queue set
   (`eventbus.py:433-451,502-529,536-552`).
8. Projects carry a single `team_id` FK to `teams`, so a project subscription is bound to one
   team by ownership (`section1/migrations/0001_initial.sql:66-73`); membership is checked
   on upgrade (claim 3) and rechecked while open (claim 14).
9. Ephemeral and noise kinds are filtered from the durable stream by `_visible_sql()`
   (`eventbus.py:163-175`).
10. Each frame carries `seq`, `prevSeq`, `kind`, `actor`, `payload`, `ts`, `runId`, `projectId`,
    `teamId`, `schemaVersion` (`eventbus.py:177-213`).
11. `prevSeq` names the previous visible event of the same run, so a gap between the client
    cursor and `prevSeq` proves a missing event; raw `seq` is table-global and gaps in it
    are normal (`eventbus.py:177-186,589-613`).
12. Ordering is ascending `seq` on live slices and on replay catch-up (which fetches DESC
    then reverses to send oldest-first) (`eventbus.py:630-663,665-693`).
13. Resume uses `?afterSeq=<last seq seen>`; replay is capped at `REPLAY_MAX_EVENTS` and a
    `replayTruncated` marker names the oldest seq sent so the client can backfill over HTTP
    (`app.py:1290-1317,1440-1470`; `eventbus.py:30-32,630-663`).
14. An open socket revalidates access every `WS_REVALIDATE_SECONDS` (default 15 s);
    a store error keeps the socket open and retries, only a definite "no" closes it
    (`eventbus.py:851-853`; `app.py:1223-1234,1332-1335,1480-1483`).
15. `principal_still_valid` returns False when the member left the team, the project is gone
    or changed team, the run left the project, or the session expired — that closes the
    collab socket (`eventbus.py:937-957`; `app.py:1480-1483`).
16. The 20 s UI safety poll is `pollIntervalMs(live=true, hidden=false) = 20000`; when the
    socket is not live it is 3 s (±20% jitter) and a hidden tab stretches it to 30 s
    (`section7/app/projects/[projectId]/runs/[runId]/realtimeCore.ts:159-165`).
17. That poll re-reads `collab-history` from the cursor through the same reducer; a tick that
    finds events with no wake-up is counted as `poll_recovered` on the server
    (`collabStream.ts:85-93`; `app.py:1485-1500`;
    `section1/src/harness_identity/realtime_metrics.py:14-28`).
18. Server-side metrics expose connect/resume/refused, close reasons, recovered events and
    delivery/replay-age histograms (`realtime_metrics.py:1-40`).

Claim count with file:line = **18**. Paths opened for this review = **17**:
`section1/src/harness_identity/{eventbus.py,realtime_metrics.py,app.py}` (3),
`section1/migrations/0001_initial.sql` (1),
`section7/app/projects/[projectId]/runs/[runId]/{collabStream.ts,realtimeCore.ts,useCollabStream.ts,sharedRunPanel.tsx,collabStream.test.ts,realtimeCore.test.ts}` (6),
and the section1 test files `{test_realtime.py,test_ws_auth.py,test_ws_fingerprint.py,test_ws_replay_cap.py,test_audit_export_and_collab_push.py,test_collab_push_pg.py,test_policy_sockets.py}` (7).

## Existing tests and missing ones

| Concern | Existing test id | Missing |
|-|-|-|
| Subscription auth / fingerprint | `test_ws_auth.py:176-195,233-325`; `test_ws_fingerprint.py:208-303,330-347`; `test_c5_ws_hygiene.py:181-226` | no new test drafted here |
| Cross-team isolation | `test_audit_export_and_collab_push.py:247` "test_other_teams_events_are_never_pushed"; `test_ws_auth.py:195` foreign-team project | no new test drafted here |
| Ordering / prevSeq / resume | `test_realtime.py:79,101,110,144`; `test_ws_replay_cap.py:200,255,387,492,599` | no new test drafted here |
| Poll fallback / recovered metrics | `test_audit_export_and_collab_push.py:209,223`; `test_realtime.py:377,410` | no new test drafted here |
| Member removed / logout | `test_realtime.py:302,321,332,346,360` | no new test drafted here |
| Slow consumer / caps | `test_realtime.py:198,218,263,278`; `test_collab_push_pg.py:81` | no new test drafted here |
| UI poll constants | `realtimeCore.test.ts` (20 s / 3 s behavior is covered by the N2 draft `collab.gaps.test.tsx`) | 20 s poll was uncovered in batch 8/9; N2 draft covers it |

No new test was added by this review task. Live-Postgres signal delivery is NEEDS-REVIEWER-RUN
(`test_collab_push_pg.py:81` requires PG).

## Open questions for a person (questions only)

1. Should the project socket's fan-out remain keyed only by project, given that a project has one team owner?
2. Is 15 s the intended maximum delay before a removed member's open socket is closed?
3. Should a store error during access recheck keep the socket open, or should it close fail-closed?
4. Does the 20 s live poll plus 3 s fallback poll cover the freshness objective when NOTIFY is lost for longer than one tick?
5. Should the `replayTruncated` marker require the client to page via HTTP before it shows a gap, or is the displayed chain enough?
6. Which team owns running `test_collab_push_pg.py:81` against Postgres before B-09 is modeled?
