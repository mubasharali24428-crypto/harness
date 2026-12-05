# The multiplayer e2e that was never run — review only, 2026-11-28 (batch 12 Q6)

Snapshot `0c5a064b`. Nothing here was run. `section7/e2e/multiplayer.e2e.ts` (252 lines) is one Playwright test, `P1 shared pilot`, driven by
`deploy/pilot/run_smoke.py`. File:line below refer to `multiplayer.e2e.ts` unless another file is named.

## What running it needs and what it writes

- **Docker, real Postgres, real services.** `run_smoke.py` starts a disposable Postgres container named for the pilot (`docker run` / `docker exec`,
  `run_smoke.py:61-100,221-236`), applies the real migration ledger, seeds two engineers in one team (`deploy/pilot/stack.py` docstring, lines 1-5),
  starts identity (8101), orchestrator (8104), sandbox (8105) and the Next frontend (3107) (`run_smoke.py:39,138-143,176`; "Ports must be
  unused", `:3`), then runs `npm --prefix section7 run e2e -- multiplayer.e2e.ts --retries=0` (`:205-216`).
- **A deterministic Docker worker** runs the engine for the plan steps (`stack.py` docstring), so Docker must be reachable; `P1_DELETE` and `P1_SLOW`
  are goals that worker understands.
- **Environment:** `E2E_BASE_URL` (default 3107), `E2E_ORCH_URL` (default 8104), optional `E2E_OTP_SIGNIN=1` plus `E2E_IDENTITY_LOG` (path of a log with the
  OTP line; read by `readOtpFromLog`, `:62-66`), `E2E_TEST_TIMEOUT_MS` (default 90000, `playwright.config.ts`).
- **Writes:** two screenshots under `section7/test-results/` (`:243,248`), JUnit XML, a copy of `multiplayer-complete.png` into the smoke output
  (`run_smoke.py:286-287`), and per `PROJECT-STATE.md` the smoke run overwrites `docs/briefs/evidence/p1/*`. It removes its own container with
  `docker rm -f -v` (`run_smoke.py:323`). It must not be run while another session is using ports 8101/8104/8105/3107.
- **Fixed sleeps:** none. `grep` for `waitForTimeout|setTimeout|sleep` in the file finds nothing. Waiting is by assertion timeouts: 60 s for the run URL
  (`:73`), 45 s for the start and approval card (`:96,129`), 15 s for header refresh (`:107,242`), 30 s for the peer-offline alert (`:232`; the
  comment at `:231` ties it to the 20 s safety poll, `realtimeCore.ts:159-165`), 20 s for catch-up (`:237`), 30 s for presence avatars (`:246`).
- **Retries:** the config says `retries: 1` (`playwright.config.ts`), the smoke run passes `--retries=0`.
- **Faults:** any page console error, uncaught error, failed request or HTTP status >= 400 seen by either browser page fails the test at the end
  (`:43-55,247`), except the expected OTP 403 and anything while `offlineWindow` is true. Calls made through the `api()` helper use the page's
  request context, so their 4xx answers (`:148,193`) are not counted as faults.

## Step table (22 steps = 22 rows)

Failability: **strong** = the assertion fails if the named behaviour breaks; **weak** = could pass with the feature broken (reason given).
"Drafts" = unit-level tests from batches 9 to 12 or existing tests that exercise the same rule without a browser (ids checked to exist).

| # | Lines | Step | API route reached | Assertion | Failability | Covered below the browser by |
|-|-|-|-|-|-|-|
| 1 | 57-69 | both people sign in through the real form | `POST /auth/login` (403 then OTP legs when ownership is on) | "New run" heading visible | strong for login; OTP leg only with `E2E_OTP_SIGNIN` | section1 auth tests (not re-listed) |
| 2 | 71-77 | composer proposes a plan, run opens, plan approved | `POST /plans`, `POST /plans/{id}/approve` | URL matches the run path, `plan-start` visible | strong | existing plan tests (not opened) |
| 3 | 79-80 | both open the Advanced pane and join | `POST /runs/{id}/join` | button click only; success is implied by later steps | **weak here**, proven by step 5 | `test_single_leader_and_roster` (`test_collab_backend.py:150`) |
| 4 | 81 | p1-a becomes leader | `POST /runs/{id}/leader` | none directly | **weak here**, proven by step 5 | same, plus `test_many_leaders_racing_yield_exactly_one` (live PG, passed 2026-11-28) |
| 5 | 82 | peer sees "Led by p1-a" | `GET /participants`, collab socket | text `p1-a` in `leader-line` | strong | `test_single_leader_and_roster`; `test_removed_leader_is_still_listed_as_leader_until_the_lease_lapses` (Q3 draft) |
| 6 | 83-86 | peer's guidance is queued, not sent | `POST /runs/{id}/redirect` (`sendRedirect`, `sharedRunPanel.tsx:438`; the UI words the `queued` answer at `:441-442`) | notice contains "queued" | strong | `test_non_holder_guidance_is_queued_then_accepted_into_the_agent_stream` (`test_control.py:471`) |
| 7 | 87-90 | leader accepts the suggestion; it reaches the history | `POST /runs/{id}/control/decide` with `decision: accept` (`controlApi.ts:66-69`), `GET /collab-history` | text in the "Suggestions waiting" region, then in the history log | strong | same test |
| 8 | 91-94 | leader offers a handoff, peer accepts, leader line changes | `POST /handoff`, `POST /handoff/{id}` | `leader-line` contains p1-b | strong | `test_handoff_ownership_transfers_only_on_accept` (`test_collab_backend.py:247`); `test_a_leader_handoff_never_changes_an_approval_state` (Q2) |
| 9 | 95-97 | new leader starts the run; approval card shows the proposed delete | `POST /plans/.../start`, `POST /runs/{id}/approvals` (engine) | "Approve this change" visible (45 s), diff text contains `-delete me only after approval` | strong | `test_approvals_carry_plain_sentence_and_grid_beside_technical` |
| 10 | 98,100 | "Done, continue" is disabled while an approval is pending/approved | none (UI rule) | `toBeDisabled` (twice) | strong | UI tests only (`collab.test.tsx`; not opened line by line) |
| 11 | 99 | peer, now leader, approves | `POST /approvals/{id}/decision` | none directly; checked by step 12 | **weak here** | `test_approval_flow_blocks_until_leader_approves_exact_digest` |
| 12 | 101-102 | apply the approved change; panel says "Done" | `POST /approvals/{id}/apply` (claim, apply, complete) | panel contains "Done" | strong | `test_staging_digest_binding.py`, `test_staging_e2e.py` (files exist; not opened), claim/complete refusals in `test_mp_approval_state_v2.py` |
| 13 | 103 | "Done, continue" enabled after apply | none | `toBeEnabled` | strong | UI tests only |
| 14 | 104-107 | stop from the composer; header says finished or stopped | `POST /runs/{id}/stop` | header text regex within 15 s | **weak**: regex accepts both "finished" and "stopped" | `test_repeated_stop_audits_each_request_but_stops_once` (`test_collab_rules_s2.py:315`) |
| 15 | 115-131 | second run created through the API, both join, p1-a leads and starts | `POST /plans`, `/approve`, `/join`, `/leader`, start | status 201/200, run id differs, state "working/executing", leader line | strong | as steps 2-5 |
| 16 | 133-150 | cross-run isolation: run 2 shows none of run 1; run-1 approval id is 404 through run 2 | `GET /approvals` x2, `POST /runs/{run2}/approvals/{run1 id}/decision` | `toEqual([])`, status 404, texts absent | strong for the 404 and for the empty list; the `not.toContainText` lines pass vacuously on an empty panel but are preceded by positive checks (`:135-136,139`) | `test_approval_is_scoped_to_its_run` (`test_collab_backend.py:438`), `test_foreign_approval_reads_are_not_an_oracle` (`:179`) |
| 17 | 153-199 | a changed proposal voids the approval; the old digest is refused; keyboard approve keeps focus | `POST /approvals`, `PUT /approvals/{id}`, `POST .../decision` | 201, 200 `state: pending`, new digest differs, 409 `DIGEST_MISMATCH`, focus, text | strong | `test_amending_an_approved_proposal_voids_the_approval` (`test_collab_backend.py:359`), `test_collab_denial_audit[decision_stale]`, the b9 digest tests, `test_mp_digest_properties.py` |
| 18 | 201-210 | reverse isolation: run 1's page shows none of run 2 | page loads only | positive then negative text checks | strong (positives at `:204-206`) | as step 16 |
| 19 | 212-227 | reload both pages mid-run: leader, roster, state, approval, history identical | `GET /participants`, `/approvals`, `/collab-history` | `expect.poll(rows).toEqual(before)` | strong | `collabStream.test.ts`, `collabSocket.test.tsx` (exist, 68 vitest tests pass with the collab suite on 2026-11-28), `test_realtime.py` resume tests |
| 20 | 228-243 | peer goes offline: alert within 30 s; leader keeps working; peer catches up; alert clears; leader stops | collab socket + `collab-history` poll, `POST /redirect` | alert visible, text in history on both sides, alert count 0 | strong | `collab.gaps.test.tsx` (20 s poll constant), `test_realtime.py:198,302,377` (slow consumer, removal, metrics) |
| 21 | 245-246 | presence avatars visible in the header | `GET /presence`, heartbeat | `presence-avatars` visible (30 s) | **weak**: only visibility, not which people | `test_presence.py`, `test_mp_presence_notify_edges.py` |
| 22 | 247 | no page error, console error, failed request or HTTP >= 400 across the whole run | all | `faults` equals `[]` | strong, but only for the two pages' own traffic | none |

## What only the e2e covers (no unit-level equivalent found)

- The browser round trip of sign-in, composer, plan pin and the Advanced pane wiring (steps 1-4, 10, 13).
- Two real browser contexts seeing each other through the real collab socket and Postgres (steps 5, 8, 19, 20).
- The offline window and recovery timing with the real 20 s safety poll (step 20).
- The cross-cutting "no fault anywhere" check (step 22).

## What the batch drafts cover that the e2e does not

Refusal paths (non-leader, non-executor, every non-pending/approved state, expiry boundary), removal while leading, the allowlist and its fail-open
values, rate limits, audit-chain tamper, and every denial code: none of these appear in the e2e, which only walks the happy path plus one stale digest.

## Questions for a person (questions only)
1. Should steps 3, 4 and 11 assert their own result instead of relying on a later step (steps 3, 4 and 11 are the weak rows)?
2. Should the stop step accept only the word the product promises for a person's stop, not "finished or stopped" (step 14)?
3. Who owns running `run_smoke.py` before B-09 is modelled, given it needs Docker and four free ports (see the Q6 needs list)?
