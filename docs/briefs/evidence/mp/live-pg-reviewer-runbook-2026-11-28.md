# Live-PG reviewer runbook for the multiplayer cells — 2026-11-28 (N3)

I ran nothing and touched no docker. This is a copy-paste runbook for a reviewer with a
**throwaway local PostgreSQL**. All commands use the pinned snapshot `0c5a064b` layout;
the three live-PG modules create and drop their own uniquely named databases.

## How the files get their DSN and skip (read at file:line)

- The race file skips unless `HARNESS_TEST_PG` is set, with reason text at
  `section4/tests/unit/test_collab_race_codes_live_pg.py:22-25`.
- `_server_dsn()` uses the **value** of `HARNESS_TEST_PG` if it contains `://`, otherwise
  falls back to `HARNESS_TEST_PG_DSN`, otherwise to
  `postgresql://harness:harness@127.0.0.1:5499/harness`
  (`test_collab_race_codes_live_pg.py:36-43`; identical in
  `test_collab_chaos_live_pg.py:35-42` and
  `test_session_purge_lease_sweep_live_pg.py:29-32`).
- The chaos and sweep files carry the same `HARNESS_TEST_PG` skip at
  `test_collab_chaos_live_pg.py:22-25` and `test_session_purge_lease_sweep_live_pg.py:24-27`.
- Each fixture creates `harness_s12_race_<hex>` / `harness_chaos_<hex>` /
  `harness_s12_sweep_<hex>`, applies all `section1/migrations/*.sql`, calls
  `ensure_forward_partitions`, and drops the database with `WITH (FORCE)` in teardown
  (`test_collab_race_codes_live_pg.py:45-101`,
  `test_collab_chaos_live_pg.py:44-90`,
  `test_session_purge_lease_sweep_live_pg.py:39-99`).
- `HARNESS_DATABASE_URL` appears in `docs/briefs/PROJECT-STATE.md:79` for live-PG runs, but
  **none of these three modules reads it** (searched all three files); the DSN is
  `HARNESS_TEST_PG` / `HARNESS_TEST_PG_DSN` only. Setting it alone does not unskip them.
- A throwaway local PG on macOS needs `LC_ALL=en_US.UTF-8` (`PROJECT-STATE.md:82`).
- `HARNESS_PILOT_TEAMS` is an allowlist; unset or empty opens collaboration to every team
  (`PROJECT-STATE.md:83`; `collab.py:80-86`). These modules call collab functions directly,
  not the HTTP pilot gate, so it does not change their outcome.

## Commands (reviewer runs these, not me)

Replace `<REPO>` with the checkout path and `<THROWAWAY_DSN>` with a DSN for a **separate
throwaway PG server** (example shape: `postgresql://harness:harness@127.0.0.1:5599/postgres`).
The admin user in that DSN needs `CREATEDB`.

```sh
export LC_ALL=en_US.UTF-8
export HARNESS_TEST_PG='<THROWAWAY_DSN>'          # value contains :// -> used verbatim
export HARNESS_TEST_PG_DSN='<THROWAWAY_DSN>'      # fallback name cited in PROJECT-STATE.md:80
REPO="<REPO>"
SNAP="/private/tmp/hy4-b10/snap"
cd "$SNAP/section4"
PYTHONPATH="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src" \
  "$REPO/section4/.venv/bin/python" -m pytest -q -p no:cacheprovider \
  --basetemp="$(mktemp -d /private/tmp/hy4-b10-livepg.XXXX)" \
  tests/unit/test_collab_race_codes_live_pg.py \
  tests/unit/test_collab_chaos_live_pg.py \
  tests/unit/test_session_purge_lease_sweep_live_pg.py
```

To run only the seven cells listed in `lease-transition-table-2026-11-28.md`, append:

```sh
  -k 'test_handoff_decided_when_another_decision_commits_first or test_leader_changed_when_the_proposer_is_demoted_during_accept or test_many_leaders_racing_yield_exactly_one or test_concurrent_approve_and_reject_have_one_winner or test_pending_approval_and_guidance_cursor_survive_restart or test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency or test_retention_purge_runs_on_real_postgres'
```

Names were read at `test_collab_race_codes_live_pg.py:109,129` and
`test_collab_chaos_live_pg.py:98,115,127,149,173`. The sweep module's two extra tests are
`test_scheduled_purge_erases_due_members_keeps_runs_and_audits_the_system` and
`test_lease_sweep_releases_only_lapsed_leases_and_audits_each`
(`test_session_purge_lease_sweep_live_pg.py:101,152`).

## What to expect

- **Skip** (what I saw here, with `HARNESS_TEST_PG` unset): `pytest` reports the modules as
  skipped with the reason string from the `skipif` lines above, e.g.
  `HARNESS_TEST_PG not set; live-PG race-code tests skipped`. A skip is not a pass.
- **Pass**: the summary line should show at least `2 passed` (race), `5 passed` (chaos) and
  `2 passed` (sweep), i.e. `9 passed` across the three files; the seven-cell `-k` selector
  should show `7 passed`. Each test's throwaway database is dropped in teardown; a leftover
  `harness_*_<hex>` database indicates teardown did not run.
- **Failure**: the race tests are timing probes — a failure means the coded refusal
  (`HANDOFF_DECIDED`, `LEADER_CHANGED`) was not produced under a real lock. Keep the exact
  pytest line and hand it to a person; do not edit the test to relax it.

## Must NEVER be pointed at

- The **live compose database** at `postgresql://harness:harness@127.0.0.1:5499/harness`
  (`PROJECT-STATE.md:79-80`) — that is the default in all three `_server_dsn()` functions
  and the live service DSN. Use a separate throwaway server/port instead.
- Any `WALG_FILE_PREFIX` / `deploy/.env` / root `.env` archive prefix
  (`PROJECT-STATE.md:87-91`) — these runs have no reason to read or write backup prefixes,
  and `--env-file .env` changes compose behavior for the live `db`.
- `.env` contents: pass DSNs explicitly as environment variables above; do not source `.env`
  or print its contents.
