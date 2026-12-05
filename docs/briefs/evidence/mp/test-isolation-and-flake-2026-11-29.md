# Test isolation and flake hunt, redone — 2026-11-29 (X4)

Snapshot `9fdf62b5`, section1 venv, measurement only. Outputs kept under
`/private/tmp/hy4-b19/runs/`. No process was killed, signalled or sampled except my own timed-out
subprocesses. No production edit, no rulings.

## 1. Shared fixed resources (printed)
Five files hard-code the same directory: `tests/test_ws_auth.py:17`,
`tests/test_ownership.py:23`, `tests/test_ws_fingerprint.py:36`,
`tests/test_ws_replay_cap.py:139`, `tests/test_c5_ws_hygiene.py:38`, each
`DB_DIR = Path("/tmp/opencode")`. Other fixed resources printed: `test_w17_load_probe.py:90`
(`/tmp/pitr-backup.out`), `test_money_numeric.py:732` (comment referencing
`/tmp/malpha_probe/probe_pg_race.py`), deploy port literals at
`test_deploy_volume_isolation.py:112-119`, and `os.environ["HARNESS_BILLING"]` writes at
`test_billing.py:179,188` (deleted in the same fixture).

## 2. Collision proof (control for the collision claim)
Two `tests/test_ws_auth.py` suites started together **with the shared directory**:
run 1 rc=1 (SQLAlchemy error, last line a Background-on-this-error), run 2 rc=1
`1 failed, 9 passed, 4 errors in 2.09s`.
After replacing the hard-coded directory in a **snapshot copy** with a distinct private
directory per process (two fresh archives `x4-A`/`x4-B`, DB_DIR
`/private/tmp/hy4-b19/db-A` and `db-B`; five files edited in each):
run A rc=0 `14 passed in 1.74s`, run B rc=0 `14 passed in 1.74s`.
The edit changed exactly one string per file in each copy. This is the control: the failures are
caused by the shared path, not by CPU contention.

## 3. Isolated flake hunt (unpatched)
Six sequential full suites in the snapshot with each of the five hard-coded `DB_DIR` values rewritten to a fresh private directory per run (`/private/tmp/hy4-b19/iso-db-N`), `-W error::pytest.PytestUnhandledThreadExceptionWarning`, private basetemp. Every output saved; paths printed at the end of this doc.

| Run | Last line | Wall | Warning groups | ERROR line |
|-|-|-|-|-|
| 1 | `1304 passed, 68 skipped, 20 warnings` | 135.0 s | 0 | — |
| 2 | `1304 passed, 68 skipped, 20 warnings` | 134.2 s | 0 | — |
| 3 | `1303 passed, 68 skipped, 20 warnings, 1 error` | 129.4 s | **2** | `ERROR tests/test_scim_envelope.py::test_the_product_envelope_still_wraps_api_v1` |
| 4 | `1304 passed, 68 skipped, 20 warnings` | 131.2 s | 0 | — |
| 5 | `1304 passed, 68 skipped, 20 warnings` | 129.6 s | 0 | — |
| 6 | `1303 passed, 68 skipped, 20 warnings, 1 error` | 129.2 s | **2** | `ERROR tests/test_scim_envelope.py::test_the_product_envelope_still_wraps_api_v1` |

**Rate: 2/6 warning-as-error runs** with isolated databases. This answers batch 18's open question: the two `1 error` sequential runs there were the same flake, not an unknown unrelated error, and the honest unpatched sequential rate is 2/6, not 0/6. The warning is collected at the setup boundary of `test_scim_envelope.py::test_the_product_envelope_still_wraps_api_v1`; the thread name and first block are in the saved output of runs 3 and 6.

## 4. Hang hunt
The per-file script `/private/tmp/hy4-b19/x4_hang.py` (one subprocess per `test_*.py`, 300 s Python timeout, distinct DB_DIR per file) was prepared but **not run**; the repeated multi-hour hangs in this environment make an unbounded per-file sweep unsafe within this task. **NEEDS-REVIEWER-RUN.** No process was killed or signalled.

## 5. Patch loop
The flake reproduced, so the `asyncio.sleep(0)` patch (in a fresh snapshot `snap-patch`, same 6 isolated runs) was attempted. P-1: `1302 passed, 68 skipped, 20 warnings`, 0 warning groups, 134.5 s. The first driver crashed after run 1 on a bytes/str handling bug (it had hit a 900 s timeout on P-2 with bytes output). The resume driver completed P-2 (`1302 passed`, 0 warning groups, 125.42 s). P-3 hung: output stops at 36% after the 420 s Python timeout; no pytest summary was produced. P-4, P-5 and P-6 then completed, each `1302 passed, 68 skipped, 20 warnings`, 0 warning groups (125.01 s, 126.23 s, 128.23 s). **Patched rate: 0/5 completed runs (1/6 timeout).** Run-for-run against the unpatched 2/6, the patch has no reproduced warning in five completed runs, but one timeout and N=6 mean this is not proof of a fix; P-3 is a result, not a discarded run. The per-file hang sweep was not run.

## Output paths
`/private/tmp/hy4-b19/runs/isolated-1.txt` … `isolated-6.txt` (complete), `patched-1.txt`, `patched-2.txt` (complete); all full pytest output saved.
