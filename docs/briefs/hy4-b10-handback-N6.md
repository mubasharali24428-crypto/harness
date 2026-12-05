# hy4 batch 10 hand-back — N6 (realtime push and event bus review)

## Assumptions

Snapshot `0c5a064b`. Review only: no source edited, no browser, no Postgres. Every numbered claim carries a file:line opened in the snapshot; open questions are questions only. No tests run and no negative controls apply to a document task.

Plan: 1. read bus/socket code -> verify: 18 numbered claims with file:line. 2. read existing tests -> verify: per-concern table. 3. write open questions -> verify: 7 questions, no answers.

## Status / duration

DONE. 2026-11-28 22:04–22:06 PKT (~00:02).

## Files written

- `docs/briefs/evidence/mp/realtime-review-2026-11-28.md`

## Result

The document records **18 claims with file:line** and **17 paths opened**. It covers: subscription/auth (ticket, fingerprint, org policy, project and run ownership), team isolation (SQL `team_id` filters on every collab read; project socket fan-out keyed by project whose owner is one team), ordering (`prevSeq` chain, ascending seq, replay truncation marker), revalidate-on-recheck with a 15 s default, member-removal closure, the 20 s/3 s/30 s UI poll cadence and its `poll_recovered` metric, and the realtime metric series. A per-concern table names existing tests (with line numbers) and notes that no new tests were added by this task. Six open questions are listed for a person.

NEEDS-REVIEWER-RUN: `test_collab_push_pg.py:81` (live Postgres signal delivery).

## Least sure of

Whether the statement "subscriber of team A cannot receive team B's event" is fully pinned for the project socket: the code keys fan-out by project and a project has one team owner, but I did not find a test that attempts cross-team project subscription at the bus level (only the run-level `test_other_teams_events_are_never_pushed`).
