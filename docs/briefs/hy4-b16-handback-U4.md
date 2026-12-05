# hy4 batch 16 hand-back — U4 (tested warnings patches)

## Assumptions
Clean second snapshot /private/tmp/hy4-b16/u4snap at e92fd5a6; patches applied there only, never to the main checkout. MRO printed to confirm StarletteDeprecationWarning is a UserWarning, not a DeprecationWarning.
Plan: 1. read section4 pin -> verify: exact adapter/filter text; 2. patch snapshot -> verify: diffs; 3. full suites before/after -> verify: identical pass/skip; 4. warn probe -> verify: still visible; 5. doc -> verify: text-only diffs.

## Status / duration
DONE. 2026-11-29 ~10:11–10:18 PKT (~00:07).

## Files
- `docs/briefs/evidence/mp/warnings-patches-tested-2026-11-29.md` (diffs as text, before/after, remaining groups).

## Counts as printed
section1 before `1302 passed, 68 skipped, 1780 warnings in 126.79s`; after `1302 passed, 68 skipped, 24 warnings in 125.24s`. The 1769 file-grouped aiosqlite warnings, the Starlette notice and the aiosqlite source warning disappeared; pass/skip counts identical. section5 before `643 passed, 10 skipped, 9 xfailed, 1 warning in 62.31s`; after `643 passed, 10 skipped, 9 xfailed in 64.09s`.
MRO: `(StarletteDeprecationWarning, UserWarning, Warning, Exception, BaseException, object)` — the batch 15 `:DeprecationWarning` filter matched nothing. Remaining section1 groups: on_event (deploy/runners/services.py:303,309; observability.py:945,954; fastapi/applications.py:4681; tests/test_deploy_observability.py:10 warnings) and four PytestUnhandledThreadExceptionWarning groups at _pytest/threadexception.py:58 from tests/test_scim_tokens.py::test_admin_mints_a_scim_token_shown_once; fixtures event_loop (conftest.py:11-15), client (test_scim_tokens.py:41-51), factory (`:32-38`, dispose at :38), finalized client then factory, aiosqlite thread sees a closed loop.
Negative probe: a deliberate `warnings.warn("U4-PROBE-USERWARNING", UserWarning)` test still printed `1 passed, 1 warning` after the filters; the probe file was removed before the after-run.

## Negative-control evidence
Review/patch task: no new permanent test, so no mutation control applies. The negative probe above is the control against over-broad filtering. No file in the main checkout was edited; the two diffs are text only.

## Least sure of
The exact arithmetic split of pytest's final "24 warnings" between the on_event group and the unread thread-exception groups; every source line is printed but pytest grouped some counts without a category line.
