# hy4 batch 20 hand-back — Y1 (leak, fix diff, guard, hang)

Assumptions: snapshot of pinned 9fdf62b5; all edits in /private/tmp/hy4-b20/ snapshots only; no production edit, git write, ruling, or process signalled except my own timed-out subprocesses.

## Assumptions
Snapshot of pinned `9fdf62b5` (no new commits); `git log --oneline -1 9fdf62b5` =
`9fdf62b5 test: quiet sqlite datetime and starlette-httpx warnings in section1 and section5`.
All edits in snapshots under `/private/tmp/hy4-b20/`; no production edit, no git write, no
ruling, no process signalled except my own timed-out subprocesses.

Plan: 1. reproduce probe -> verify: per-file counts; 2. fix diff in a second snapshot ->
verify: 0 leaks; 3. failing config unfixed/fixed and all-drafts -> verify: last lines;
4. AST guard -> verify: fails on five, passes on fixed, fails on a removed dispose;
5. hang counts -> verify: N reported.

## Status / duration
DONE for probe, diff, guard, file-alone hang; part-complete for the drafts-config and
560-prefix runs (see below). 2026-11-29 ~18:05–19:15 PKT.

## Files
- `docs/briefs/evidence/mp/flake-root-cause-2026-11-29.md`
- `docs/briefs/evidence/mp/test_every_async_engine_is_disposed.py`
- `docs/briefs/evidence/mp/dispose-engines-5-files.diff.txt` (154 lines, five files)
- `docs/briefs/evidence/mp/runtime-leak-guard-conftest-DRAFT.txt` (draft only, not in any tree)
- Outputs: `/private/tmp/hy4-b20/runs/` (probe, leak logs, suite runs, hang runs, collect list)

## Counts as printed
Unfixed probe (section1 venv, isolated DB_DIR, `-p leakplug`): `1302 passed, 68 skipped,
20 warnings in 128.76s`. Leaked tests: **41** — test_notification_rules 16,
test_notifications 11, test_slim_bus 7, test_scim_envelope 5, test_section1 2. Reviewer
reported 42 (test_notifications 12); the one-test difference is reported, not smoothed.
Static: 79 section1 test files call `create_async_engine`; 74 mention `dispose`; the five
without are exactly those five file names.
Fixed probe: `1302 passed, 68 skipped, 20 warnings in 126.49s`, **0** leak lines.
Guard: unfixed 1 failed naming exactly the five; fixed 1 passed.
Hang: `test_notifications.py` alone, unfixed **4/30** timeouts (runs 3, 12, 19, 30);
with the fix **3/30** (runs 1, 14, 19). Every timeout stops at 22 dots, i.e. the 23rd
test, `test_bus_event_listener_enqueues_outbox_row`. So the hang needs no earlier
tests and the dispose fix does not remove it. Counts are from my own subprocess timeouts
only, under overlapping suite load. 560-prefix (first 560 collected node ids): unfixed
**1/6** (one 180 s timeout, stopped at 85 dots), fixed **0/6**; all completed runs
`520 passed, 40 skipped, 20 warnings`. N=6 and unequal load — not a fix claim; 10+
clean runs were not completed.

Drafts-copied config: unfixed runs 1–2 and fixed runs 1–3 all `1355 passed, 68
skipped` (143.16/149.22 s unfixed; 141.26/128.22/135.56 s fixed), no FAILED/ERROR
lines. Reviewer's `1 failed, 1353 passed, 1 error` did **not** reproduce in my two
unfixed runs. All-drafts config (10 section1 + 40 section4 drafts, 1456 collected): 3 runs, each
`1 failed, 1387 passed, 68 skipped`; the only FAILED is my guard draft, which must fail
on the unfixed tree. No wake-up flake in any of the three.

## Negative-control evidence
1. Guard control (protects: the guard must fail when one dispose is removed): in
   `guard-fixed/section1/tests/test_section1.py` the exact fixture block
   `async def _dispose_engines(): ... await engine.dispose() ...` (exact occurrence 1,
   `grep -cF 'async def _dispose_engines():'` = 1) was replaced with
   `async def _clean_engines(): ... pass  # MUTATION-Y1-GUARD-2 ...`. Guard output:
   `create_async_engine without dispose: test_section1.py`, `1 failed`. Restored:
   `test_section1.py IDENTICAL`. A first vacuous mutation (only the `await` line) left
   the fixture name containing "dispose" and the guard passed; reported and replaced.
2. Probe sensitivity (protects: the 0-leak result is not a dead probe): in
   `probe-fixed/section1/tests/test_section1.py`,
   `        await engine.dispose()` -> `        pass  # MUTATION-Y1-PROBE`,
   `grep -cF` = 1; the probe then wrote 2 leak lines; restore `test_section1.py IDENTICAL`.

## Least sure of
The drafts-copied configuration did not reproduce the reviewer's
`1 failed, 1353 passed, 1 error` in my first run (`1355 passed, 68 skipped, 31 warnings`);
see the evidence doc for all six last lines. Hang counts were taken while other suites
were running; N is small and no fix is claimed from them. The runtime guard was drafted
but not installed.
