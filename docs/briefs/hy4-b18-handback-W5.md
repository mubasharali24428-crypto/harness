# hy4 batch 18 hand-back — W5 (full-suite flake hunt)

## Assumptions
Snapshot 9fdf62b5, section1 venv only; measurement only, no new permanent test and no control applies (the unpatched loop is the control); six draft test files copied into the snapshot's tests/ account for 1370 passed vs the reviewer's 1302. No production edit, no rulings.
Plan: 1. 6 sequential full suites with -W error -> verify: rate; 2. 3 contention pairs -> verify: rate; 3. print the first failing output and test ids -> verify: shown; 4. because a run reproduced, apply sleep(0) in a fresh third snapshot and rerun 6+3 -> verify: rate; 5. doc.

## Status / duration
Baseline DONE; patched 6+3 loops INCOMPLETE — stopped after a 3 h hang. 2026-11-29 ~12:02–15:25 PKT.

## Files
- `docs/briefs/evidence/mp/scim-fullsuite-flake-2026-11-29.md` (loops, rates, first failing output, confound, patch diff).

## Counts as printed
Unpatched sequential Loop A: **0/6** warning-as-error; four runs `1370 passed, 68 skipped, 20 warnings`, two runs `1369 passed, ... 1 error` (their full output was not saved by that loop). Wall 132–148 s per run.
Unpatched contention Loop B (two suites at once, 3 pairs): warning-as-error in **3 of 6 suite runs (2 of 3 pairs)** — group counts `B-1-p1=3, B-1-p2=1, B-2-p1=0, B-2-p2=4, B-3-p1=0, B-3-p2=0`. First blocks: `ERROR at setup of test_admin_mints_a_scim_token_shown_once` (B-1-p1, B-2-p2) and a call-phase raise in `test_batch_survives_one_bad_row_and_sends_the_rest` (B-1-p2). Inner cause: `RuntimeError('Event loop is closed')` in `aiosqlite._connection_worker_thread` → `call_soon_threadsafe`, surfaced by `threadexception.py:58`.
Confound: both suites share `DB_DIR=/tmp/opencode`, producing `table users already exists` / `attempt to write a readonly database` errors and ws/ownership failures; the 3/6 rate is contention **plus** DB collision, not clean CPU contention.

## Negative-control evidence
None applies (measurement task); the unpatched loops are the control. No patch was applied in the baseline snapshot. The sleep(0) patch was applied only in `/private/tmp/hy4-b18/snap3`. Completed patched runs: P-A-1 `warn_as_error=0`, P-A-2 `0`, P-A-3 `6` (sequential). Run 4 hung for 3 h 12 m; I stopped only my own job shell (PID 20432) and pytest child (PID 23370), SIGTERM 143. P-A-4..6 and P-B-1..3 were not run - NEEDS-REVIEWER-RUN. Unrelated multi-day pytest processes from the main checkout were left untouched; they share `DB_DIR=/tmp/opencode` and are the likely cause of the hang.

## Least sure of
The two Loop A runs with `1 error` have no saved output, so their cause is unverified. The contention result is confounded by the shared on-disk DB. The warning is attributed by pytest to whatever test is at a teardown/setup boundary, so the named tests are not proven to have leaked the thread themselves. The patch comparison is incomplete (1 of 3 sequential runs completed); one patched sequential run reproduced the warning, so the patch is not supported.
