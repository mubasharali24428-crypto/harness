# hy4 batch 10 hand-back — N3 (live-PG reviewer runbook)

## Assumptions

Snapshot `0c5a064b`. Document only: I ran no live-PG command, started no database and touched no docker. Every env var named in the runbook is cited at a file:line I opened. The three modules create/drop their own throwaway databases.

Plan: 1. read DSN/skip code -> verify: file:line for each var. 2. read PROJECT-STATE warnings -> verify: never-point-at list. 3. write copy-paste command -> verify: all seven cell names present. No tests run, no negative controls apply.

## Status / duration

DONE. 2026-11-28 21:57–21:58 PKT (~00:01).

## Files written

- `docs/briefs/evidence/mp/live-pg-reviewer-runbook-2026-11-28.md`

## Result

The runbook names `HARNESS_TEST_PG` (`test_collab_race_codes_live_pg.py:22-25,36-43`; chaos `:22-25,35-42`; sweep `:24-27,29-32`), `HARNESS_TEST_PG_DSN` (same `_server_dsn` lines; `PROJECT-STATE.md:80`), `HARNESS_DATABASE_URL` (`PROJECT-STATE.md:79`, explicitly noted that these three modules do not read it), `LC_ALL` (`PROJECT-STATE.md:82`) and `WALG_FILE_PREFIX`/`--env-file .env` (`PROJECT-STATE.md:87-91`). It lists all 7 live-PG cell names plus the sweep file's 2 tests, the pass/skip expectations (`7 passed` for the selector; `9 passed` for all three files) and the never-point-at list (live compose DB at 127.0.0.1:5499, WALG/deploy/.env prefixes, .env contents).

NEEDS-REVIEWER-RUN: all commands in this runbook. No run output is claimed.

## Least sure of

Whether a reviewer's throwaway port 5599 is free on their host; the runbook uses it only as an example shape and says to substitute a separate throwaway PG server.
