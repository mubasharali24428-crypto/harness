# hy4 batch 19 hand-back — SUMMARY

Pinned commit (read-only git): `9fdf62b5 test: quiet sqlite datetime and starlette-httpx warnings in section1 and section5`. Imports verified inside `/private/tmp/hy4-b19/snap` for both packages. Other snapshots: `snap2` (W1 diff), `snap3` (alternative diff), `x4-A`/`x4-B` (isolation pair), `snap-patch` (sleep(0)). No Postgres, Docker, browser, installs, deploys, git writes, secrets, .env reads, or production edits. No multiplayer decision was settled.

**Environment of every count:** X1 = snapshot **section4 venv**; diff counts in snap2/snap3 section4 venv. X2 = snapshot **section4 venv**. X3 extractor checks = snapshot **section1 venv**; vitest = snapshot **section7** with node_modules symlinked from the main checkout (no install). X4 = snapshot **section1 venv**, clean section1 suite (1302/68 in `snap-patch`, 1304/68 in `snap` which had two extra draft tests copied in). X5 = snapshot **section1 venv**. No count was re-run in the main checkout.

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| X1 — applied vs lost staged copy | DONE | ~00:25 | Case D is synthetic; both diffs are text-only proposals, not recommendations. |
| X2 — takeover mid-apply aftermath | DONE | ~00:20 | Step 3 (second apply) not reachable; audit-chain verifier needs Postgres/0036. |
| X3 — UI codes, third attempt | DONE | ~00:30 | 438 is still a floor; helper→caller routing resolved for a sample, not all 915 sites. |
| X4 — isolation and flake hunt | DONE (patch loop 5/6 + 1 timeout) | ~01:50 | Patch loop has a timeout and N=6; per-file hang sweep not run. |
| X5 — carry-forwards | PARTIAL | ~00:20 | OTP re-seat NEEDS-REVIEWER-RUN; step-up satisfied by DB insert. |

## Files
Hand-backs `docs/briefs/hy4-b19-handback-X1.md` … `-X5.md` plus this summary. Drafts/evidence in `docs/briefs/evidence/mp/`: `test_mp_staged_copy_cases.py`, `test_mp_staged_copy_cases_diff.py`, `staged-copy-applied-or-lost-2026-11-29.md`; `test_mp_takeover_aftermath.py`, `takeover-mid-apply-aftermath-2026-11-29.md`; `extract_codes_ast_v3.py`, `test_extract_codes_v3_checks.py`, five `*.codes3.test.tsx`, `ui-error-code-reachability-v3-2026-11-29.md`; `test-isolation-and-flake-2026-11-29.md`; `test_mp_leftover_digest_followups.py`, `leftover-and-digest-followups-2026-11-29.md`.
No assert-free test was written; no previous assert-free test was carried.

## Negative controls
X1 5, X2 5, X3 4, X5 4 — each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`. X4's flake loops have no control by design; the shared-vs-private directory pairs are the control for the collision claim. X1 control 5 protects the healthy two-file stage the fix must not change. X2 control 1 makes the old leader's completion succeed; X5 control 1 stops owner transfer freeing the leftover and control 2 removes the digest audit row. Vacuous or malformed first attempts were reported and replaced in X2 (takeover flag, partial string), X3 (discovery-file quoting), and X5 (partial string, reason-text control).

## Claims NOT re-printed with evidence here
1. X1 — case D's unreachability argument is read from `stage()`/`apply_group()` source, not probed through a route; the alternative diff's "landed" test is my interpretation, not a ruling.
2. X2 — step 3 (second apply on already-matching bytes) never occurs; `verify_chain` on SQLite raised `no such column: chain_pos`; Postgres chain verification is NEEDS-REVIEWER-RUN. The requester `system:staging` actor was not given its own TestClient override.
3. X3 — 339 loose-only candidates were counted but not individually adjudicated; helper→caller routes were resolved only for BAD_BRIEF, BAD_BODY, DIGEST_MISMATCH and LAST_OWNER; the 438-row table prints all sites but not every caller. No live UI/429 response.
4. X4 — the five completed patched runs show 0 warning groups but P-3 timed out at 420 s; 0/5 against 2/6 is suggestive, not proof; the per-file hang sweep was not run; the three multi-day pytest processes were observed via `ps` only, not touched.
5. X5 — OTP re-seat with a new token (NEEDS-REVIEWER-RUN); the two-team `verify-otp` 409 is carried from the reviewer; the digest audit row has no user id (actor `system`).
6. Reviewer's batch 18 verdict and the 1302/68 count are carried as context, not re-verified here.

## Classifications made from fewer than all sites
- X3: the route-family reachability printed in the hand-back (BAD_BRIEF, LAST_OWNER, ALREADY_MEMBER, ADAPTER_REGISTERED, agent routes, presence heartbeat) was decided from the specific sites named there and their UI path-string hits, not from all 915 sites. The full table prints every site per code; codes with multiple routes are marked `…` where the printer truncated to 8.
- X1: "landed vs lost" was decided from four constructed states, not from all interruption points in `apply_group`.

## NEEDS-REVIEWER-RUN
Postgres audit-chain verification (0036), live SMTP, the OTP re-seat with a new token and the two-team case, browser/e2e, the full per-file hang sweep, a larger patched flake sample (P-3 timed out), and any ruling on the open multiplayer decisions.
