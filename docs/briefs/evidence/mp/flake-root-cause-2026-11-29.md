# Flake root cause, test-only fix, guard and hang — batch 20 Y1 (2026-11-29)

## Assumptions
Snapshot of pinned commit `9fdf62b5` (read-only git; `git log --oneline -1 9fdf62b5`
= `9fdf62b5 test: quiet sqlite datetime and starlette-httpx warnings in section1 and section5`).
All changes are in snapshots under `/private/tmp/hy4-b20/` only; no file under
`*/src/*` or any repository `section*/tests/` was edited. No production diff, no ruling,
no git write, no process signalled except my own subprocess timeouts.

Plan:
1. reproduce the leak probe -> verify: per-file counts printed (unfixed).
2. apply the five-file test-only diff in a second snapshot -> verify: 0 leaked tests.
3. run the failing configuration unfixed/fixed and the all-drafts configuration -> verify: six last lines.
4. run the AST guard on both trees and control it -> verify: fails on five, passes on fixed, fails on a removed dispose.
5. measure the hang at 558 / file-alone / 560-prefix -> verify: hang counts with N.

## Environment of every count
Every count below is from a snapshot of `9fdf62b5` run with the **section1 venv**
(`/Users/user/untitled folder 2/harness/section1/.venv/bin/python`) and
`PYTHONPATH=<snapshot>/contracts/src:<snapshot>/section1/src:<snapshot>/section4/src:<snapshot>/section1`.
The five `DB_DIR = Path("/tmp/opencode")` hard-codes were rewritten to
`Path(os.environ.get("HY4_DB_DIR", "/tmp/opencode"))` in **every** snapshot used for
a full-suite run and `HY4_DB_DIR` was set to a private `mktemp -d` per run. Import paths
were confirmed to start with `/private/tmp/hy4-b20/snap` before any run:
`harness_orchestrator.__file__ = /private/tmp/hy4-b20/snap/section4/src/harness_orchestrator/__init__.py`,
`harness_identity.__file__ = /private/tmp/hy4-b20/snap/section1/src/harness_identity/__init__.py`.
No count was re-run in the main checkout.

## (1) Probe on unfixed HEAD
Snapshot `probe-unfixed`, `-p leakplug`, `LEAK_OUT=/private/tmp/hy4-b20/runs/leak-unfixed-1.txt`,
private DB_DIR and basetemp. Last line: `1302 passed, 68 skipped, 20 warnings in 128.76s (0:02:08)`.
`leak-unfixed-1.txt` has **41** lines:

| file | leaked tests (mine) | reviewer |
|-|-|-|
| test_notification_rules.py | 16 | 16 |
| test_notifications.py | 11 | 12 |
| test_slim_bus.py | 7 | 7 |
| test_scim_envelope.py | 5 | 5 |
| test_section1.py | 2 | 2 |
| **total** | **41** | **42** |

The one-test difference is in `test_notifications.py`; I did not smooth it over. The
probe is timing/GC sensitive (a thread can be reaped before the teardown check), and this
run had the file-alone hang driver running concurrently. Both runs agree on WHICH five
files leak; the exact test count differs by one.

Static cross-check (Python scan, equivalent to `grep -L dispose` over files containing
`create_async_engine`): `probe-unfixed` has 79 such files, 5 without `dispose`, and they
are exactly `test_notification_rules.py, test_notifications.py, test_scim_envelope.py,
test_section1.py, test_slim_bus.py`. Reviewer's 79/74/5 matches.

Each helper returns only a `sessionmaker`, so nothing can dispose the engine:
`_make_factory` at `test_notifications.py:62` and `test_notification_rules.py:37`,
`make_factory` at `test_section1.py:17` and `test_slim_bus.py:39`, and fixture
`app_client` at `test_scim_envelope.py:31-54`.

## (2) The fix, as a text-only diff
Files touched (all five, all under `section1/tests/`):
`test_notifications.py`, `test_notification_rules.py`, `test_slim_bus.py`,
`test_section1.py`, `test_scim_envelope.py`.
Full unified diff: `docs/briefs/evidence/mp/dispose-engines-5-files.diff.txt`
(154 lines; generated with `diff -u` between `probe-unfixed` and `probe-fixed`).
It was applied ONLY in snapshots `probe-fixed`, `drafts-fixed`, `hang-fixed`, `guard-fixed`.
The checkout's five files are untouched.

Shape: four helpers get a module-level `_ENGINES = []`, register each engine, and an
autouse fixture disposes them at teardown; the `app_client` fixture wraps its `yield`
in `try/finally: await engine.dispose()`. It is a TEST-ONLY change and is not a
recommendation to ship.

Probe on fixed snapshot `probe-fixed`: `1302 passed, 68 skipped, 20 warnings in
126.49s (0:02:06)`; **no `leak-fixed-1.txt` was created — 0 leaked tests**.

Probe sensitivity control: in `probe-fixed`, one `await engine.dispose()` line in
`test_section1.py` was changed to `pass  # MUTATION-Y1-PROBE` (`grep -cF` = 1), the
probe on that file alone wrote **2** leak lines, then the line was restored and
`cmp` printed `test_section1.py IDENTICAL`. So the 0-leak result is not a dead probe.

## (3) Failing configuration
Snapshot `drafts-unfixed` = HEAD + `test_mp_notify_urgent_mute.py`,
`test_mp_quiet_hours_scoped.py`, `test_mp_leftover_caps_real_app.py`,
`test_mp_leftover_digest_followups.py`, `test_extract_codes_v3_checks.py` plus
`extract_codes_ast_v3.py`, five DB_DIR values isolated. Snapshot `drafts-fixed` is the
same tree with the five-file dispose diff. Last lines, in run order:

| run | snapshot | last line | FAILED / ERROR lines |
|-|-|-|-|
| 1 | drafts-unfixed | `1355 passed, 68 skipped, 31 warnings in 143.16s (0:02:23)` | none |
| 2 | drafts-unfixed | `1355 passed, 68 skipped, 20 warnings in 149.22s (0:02:29)` | none |
| 3 | drafts-fixed | `1355 passed, 68 skipped, 20 warnings in 141.26s (0:02:21)` | none |
| 4 | drafts-fixed | `1355 passed, 68 skipped, 20 warnings in 128.22s (0:02:08)` | none |
| 5 | drafts-fixed | `1355 passed, 68 skipped, 20 warnings in 135.56s (0:02:15)` | none |

The reviewer's `1 failed, 1353 passed, 68 skipped, 1 error` (FAILED
`test_notifications.py::test_retry_path_fails_honestly_with_last_error_after_three_attempts`,
ERROR `test_scim_tokens.py::test_admin_mints_a_scim_token_shown_once`) **did not
reproduce** in my two unfixed runs: both are 1355 passed with no FAILED/ERROR lines.
The collected total is the same (1355), so the difference is which tests the leaked
thread is charged to, not a different tree.

All-drafts snapshot `all43`: 10 section1-compatible drafts (`test_mp_*` + extractor
check) copied into `section1/tests/` and 40 section4 drafts into `section4/tests/unit/`;
section1 collects **1456** tests. (The prompt's "43 drafts" partition is not exactly
the 47 `test_mp_*.py` drafts present now; the exact copied counts are printed here
rather than assumed.) Three runs: `1 failed, 1387 passed, 68 skipped` in each
(138.09 s, 132.95 s, 144.61 s). The single FAILED is
`tests/test_every_async_engine_is_disposed.py::test_every_async_engine_is_disposed` —
the guard draft I copied into that unfixed tree, which is supposed to fail there. No
FAILED/ERROR line from the wake-up flake appeared in any of the three runs.

## (4) Durable guard
`docs/briefs/evidence/mp/test_every_async_engine_is_disposed.py` AST-scans
`tests/test_*.py` next to itself and fails for any file that calls
`create_async_engine` and never mentions `dispose`.
- `guard-unfixed`: **FAILED** with
  `create_async_engine without dispose: test_notification_rules.py, test_notifications.py, test_scim_envelope.py, test_section1.py, test_slim_bus.py`
  (exactly the five).
- `guard-fixed`: **1 passed**.
- Control: in `guard-fixed`, the exact block
  `@pytest.fixture(autouse=True)\nasync def _dispose_engines():\n    yield\n    for engine in _ENGINES:\n        await engine.dispose()\n    _ENGINES.clear()`
  in `test_section1.py` (occurrence count 1; `grep -cF 'async def _dispose_engines():'` = 1)
  was replaced with `async def _clean_engines(): ... pass  # MUTATION-Y1-GUARD-2 ...`.
  The guard then **FAILED** naming `test_section1.py` only; `cmp` printed
  `test_section1.py IDENTICAL` after restore. A first, vacuous attempt that changed
  only `await engine.dispose()` to `pass` left the fixture name containing the word
  "dispose" and the guard passed (1 passed); it was reported and replaced.
Runtime guard draft (NOT added to any tree):
`docs/briefs/evidence/mp/runtime-leak-guard-conftest-DRAFT.txt` — an autouse
conftest fixture that asserts no new connection_worker thread is alive at teardown.
It would have caught all five files (the probe already catches their tests with the
same predicate); it was not installed because no conftest is edited in this batch.

## (5) Hang
The 558th collected test is `tests/test_notifications.py::test_bus_event_listener_enqueues_outbox_row`;
in the file alone it is the **23rd** test (after 22 dots). A hang is a Python
`subprocess.run(timeout=60)` timeout of **my own** child only; no other process was
signalled. Every timeout output stops at exactly `......................`.

| configuration | N | hangs | completed | environment |
|-|-|-|-|-|
| `test_notifications.py` alone, unfixed, drafts-free | 30 | **4/30** (runs 3, 12, 19, 30) | 26 `28 passed` | `hang-unfixed`, section1 venv |
| `test_notifications.py` alone, fixed | 30 | **3/30** (runs 1, 14, 19) | 27 `28 passed` | `hang-fixed`, section1 venv |

The hang therefore **reproduces with the file alone**; it does not need the earlier 557
tests. The dispose fix removes the leaked worker threads but not the hang: 4/30 vs 3/30
is not evidence of an improvement (N=30, overlapping load — see below). These hang runs
overlapped with the drafts/full-suite runs, so the rates are for a contended machine,
not an idle one. No fix is claimed.

560-prefix (explicit node ids from `--collect-only -q`, first 560; `-k` was not used),
Python subprocess timeout 180 s, nothing else changed between the two trees:

| configuration | N | hangs | completed | environment |
|-|-|-|-|-|
| first 560, unfixed, drafts-free | 6 | **1/6** (run 6, stopped at 85 dots) | 5 `520 passed, 40 skipped, 20 warnings` (50.73/54.63/45.29/51.48/48.30 s) | `hang-unfixed`, section1 venv |
| first 560, fixed | 6 | **0/6** | 6 `520 passed, 40 skipped, 20 warnings` (42.62/44.27/43.91/42.73/44.51/42.25 s) | `hang-fixed`, section1 venv |

1/6 vs 0/6 with N=6 is not a fix claim; 10+ hang-free runs of the 560-prefix were not
completed. The unfixed prefix runs overlapped with the drafts/full-suite runs; the fixed
prefix runs started after the file-alone driver finished, so the two rates are not
load-matched.
