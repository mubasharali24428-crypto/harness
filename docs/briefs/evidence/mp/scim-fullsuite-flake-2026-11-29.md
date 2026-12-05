# Full-suite flake hunt — 2026-11-29 (W5)

Snapshot `9fdf62b5`. **Measurement only**: no new permanent test, no control applies — the
unpatched loop is the control. Section1 venv only, `-p no:cacheprovider`, a private basetemp per
run, `-W error::pytest.PytestUnhandledThreadExceptionWarning`. **Environment of every count:**
`/private/tmp/hy4-b18/snap/section1` with **six extra draft test files copied into tests/**
(`test_mp_leftover_caps_real_app.py`, `test_mp_leftover_removal_routes.py`,
`test_mp_notify_urgent_mute.py`, `test_mp_quiet_hours_delivery_job.py`,
`test_mp_quiet_hours_scoped.py`, `test_mp_removal_leftovers.py`); that is why green runs show
**1370 passed / 68 skipped / 20 warnings**, not the reviewer's 1302/68 in a clean checkout. No
production edit, no rulings, no sleep(0) patch applied in this snapshot.

## Loop A — 6 sequential full suites (unpatched)
Printed command: `PYTHONPATH="$PP" "$PY" -m pytest tests/ -q -p no:cacheprovider -W error::pytest.PytestUnhandledThreadExceptionWarning --basetemp=<mktemp>`.

| Run | Last line | Wall |
|-|-|-|
| A-1 | `1370 passed, 68 skipped, 20 warnings in 134.45s (0:02:14)` | 137 s |
| A-2 | `1370 passed, 68 skipped, 20 warnings in 129.56s (0:02:09)` | 134 s |
| A-3 | `1369 passed, 68 skipped, 20 warnings, 1 error in 132.86s (0:02:12)` | 136 s |
| A-4 | `1370 passed, 68 skipped, 20 warnings in 133.52s (0:02:13)` | 137 s |
| A-5 | `1369 passed, 68 skipped, 20 warnings, 1 error in 145.59s (0:02:25)` | 148 s |
| A-6 | `1370 passed, 68 skipped, 20 warnings in 128.84s (0:02:08)` | 132 s |

**Rate A: warning-as-error 0/6.** The loop classified a run as FAIL only on the word `failed`;
A-3 and A-5 had `1 error` each and their full output was **not saved** by that loop, so the
cause of those two errors is not re-printable here. No run produced a
`PytestUnhandledThreadExceptionWarning` as an error.

## Loop B — 3 pairs, two suites started at the same time (unpatched)
| Pair | run 1 last line | run 2 last line | Wall |
|-|-|-|-|
| 1 | `1 failed, 1358 passed, 68 skipped, 20 warnings, 11 errors` | `4 failed, 1359 passed, 68 skipped, 20 warnings, 7 errors` | 144 s |
| 2 | `2 failed, 1360 passed, 68 skipped, 20 warnings, 8 errors` | `5 failed, 1360 passed, 68 skipped, 20 warnings, 5 errors` | 144 s |
| 3 | `3 failed, 1363 passed, 68 skipped, 20 warnings, 4 errors` | `2 failed, 1362 passed, 68 skipped, 20 warnings, 6 errors` | 145 s |

**Rate B: warning-as-error in 3 of 6 suite runs (2 of 3 pairs).** Counts of raised groups per
saved output: `B-1-p1=3`, `B-1-p2=1`, `B-2-p1=0`, `B-2-p2=4`, `B-3-p1=0`, `B-3-p2=0`.

### First failing output (printed verbatim in essence)
`B-1-p1` first block heading: `__________ ERROR at setup of test_admin_mints_a_scim_token_shown_once __________`.
Inside it:
```
File ".../aiosqlite/core.py", line 66, in _connection_worker_thread
  future.get_loop().call_soon_threadsafe(set_result, future, result)
File ".../asyncio/base_events.py", line 878, in call_soon_threadsafe
  self._check_closed()
self = <_UnixSelectorEventLoop running=False closed=True debug=False>
  raise RuntimeError('Event loop is closed')
...
File ".../_pytest/threadexception.py", line 58, in collect_thread_exception
  warnings.warn(pytest.PytestUnhandledThreadExceptionWarning(msg))
pytest.PytestUnhandledThreadExceptionWarning: Exception in thread Thread-717 (_connection_worker_thread)
```
`B-2-p2` has the same `ERROR at setup of test_admin_mints_a_scim_token_shown_once` heading.
`B-1-p2`'s single group is raised in the **call** phase of
`test_batch_survives_one_bad_row_and_sends_the_rest`. The warning is collected at teardown/setup
boundaries and attributed to whichever test is running then; it is **not** evidence that those
tests' own code leaked a thread.

### Confound in Loop B, stated plainly
Both concurrent suites use the module-level `DB_DIR = Path("/tmp/opencode")`
(`tests/test_c5_ws_hygiene.py:38`, `test_ownership.py:23`, `test_ws_auth.py:17`,
`test_ws_fingerprint.py:36`, `test_ws_replay_cap.py:139`). That produced unrelated errors
(`sqlite3.OperationalError: table users already exists`, `attempt to write a readonly database`)
and failures in `test_ws_fingerprint.py`, `test_ws_auth.py`, `test_c5_ws_hygiene.py`,
`test_ownership.py`, `test_notifications.py`. The 3/6 warning rate therefore comes from a
contention condition **also contaminated by shared on-disk DB collisions**; it is not a clean
measurement of CPU contention alone. The 0/6 sequential rate is clean of that collision.

## Patched loops (sleep(0) proposal)
Because a run **did** reproduce the failure, the previously speculative `asyncio.sleep(0)`
proposal was applied in a **third snapshot** `/private/tmp/hy4-b18/snap3` (fresh archive of
9fdf62b5; same six draft files copied in), with the exact diff:
```diff
+import asyncio
 import hashlib
@@
     yield async_sessionmaker(engine, expire_on_commit=False)
+    await asyncio.sleep(0)  # let aiosqlite workers drain before the loop is torn down
     await engine.dispose()
```
### Patched results (INCOMPLETE - job stopped)
| Run | Last line | Wall | Warning-as-error groups |
|-|-|-|-|
| P-A-1 | `1370 passed, 68 skipped, 20 warnings in 136.77s` | 140 s | 0 |
| P-A-2 | `1370 passed, 68 skipped, 20 warnings in 130.30s` | 132 s | 0 |
| P-A-3 | `1368 passed, 68 skipped, 20 warnings, 2 errors in 134.61s` | 137 s | **6** |

Run 4 then hung: after **3 h 12 m** its pytest child (PID 23370, STAT S) had produced no output. I stopped only that child and the job shell (PID 20432); exit was SIGTERM (143). Unrelated pytest processes from the main checkout had themselves been running 3-6 days, and this snapshot's suite shares their `DB_DIR=/tmp/opencode`, the likely cause of the hang and the Loop B DB-collision errors. Those processes were NOT touched.

**Patched rate observed: 1 of 3 completed sequential runs** (0/2 first, then 6 groups in P-A-3). P-A-4..6 and all three patched contention pairs were NOT run; the mandated 6+3 comparison is incomplete and is NEEDS-REVIEWER-RUN. The available data does not support the sleep(0) patch: the warning appeared in a sequential run WITH the patch, while the unpatched sequential loop was 0/6. No patch was applied to `snap`, snap2, or the main checkout.
