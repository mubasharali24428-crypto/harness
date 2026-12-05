# hy4 batch 19 hand-back — X4 (test isolation and flake hunt)

## Assumptions
Snapshot 9fdf62b5, section1 venv; measurement only, no new permanent test and no control applies to the flake loops (the shared-dir pairs are the control for the collision claim); every output saved; no process killed/signalled except my own timed-out subprocesses. No production edit, no rulings.
Plan: 1. print shared resources -> verify: five DB_DIR hits; 2. collision proof 4 runs -> verify: pass/fail; 3. 6 isolated full suites -> verify: rate; 4. per-file hang hunt -> verify: listed; 5. patch loop -> verify: rate.

## Status / duration
PARTIAL: steps 1–3 done; step 4 and the full patch loop NEEDS-REVIEWER-RUN. 2026-11-29 ~16:10–17:35 PKT.

## Files
- `docs/briefs/evidence/mp/test-isolation-and-flake-2026-11-29.md`.
- Outputs: `/private/tmp/hy4-b19/runs/isolated-{1..6}.txt`, `patched-{1,2}.txt`.

## Counts as printed
Five files hard-code `DB_DIR = Path("/tmp/opencode")` (test_ws_auth.py:17, test_ownership.py:23, test_ws_fingerprint.py:36, test_ws_replay_cap.py:139, test_c5_ws_hygiene.py:38). Collision control: two concurrent `test_ws_auth.py` suites on the shared dir both rc=1 (`1 failed, 9 passed, 4 errors`); with distinct private dirs in two fresh snapshot copies both rc=0 `14 passed in 1.74s`.
Isolated unpatched full suites: **2/6** warning-as-error runs (runs 3 and 6), each `1303 passed, 68 skipped, 20 warnings, 1 error`, `ERROR tests/test_scim_envelope.py::test_the_product_envelope_still_wraps_api_v1`, 2 warning groups each. The other four: `1304 passed, 68 skipped, 20 warnings`, 0 groups. This resolves batch 18's open question: the two `1 error` runs were the same flake, not 0/6.
Patched: five completed runs (P-1,2,4,5,6) each `1302 passed, 68 skipped, 20 warnings`, 0 warning groups; P-3 TIMEOUT at 420 s with output stopping at 36%. Rate 0/5 completed (1/6 timeout) vs unpatched 2/6. A timeout and N=6 are not proof of a fix.

## Negative-control evidence
None for the flake loops by design. The collision claim has its control: shared directory (both fail) vs distinct private directories (both 14 passed), with the exact five-file edit printed in the doc. No process was killed, signalled or sampled except my own timed-out subprocess; the three multi-day pytest processes seen in `ps` were left untouched.

## Least sure of
The patched comparison is incomplete; 0/2 cannot be compared against 2/6 as evidence of a fix. The per-file hang sweep was not run. One patched driver crash and one 420 s timeout are reported rather than hidden.
