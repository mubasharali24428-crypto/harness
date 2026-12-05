# Master prompt for hy4, batch 14: close the batch 13 gaps, then UI contracts, notifications and the apply path (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 13: multiplayer BUILD is not authorized (P-D7 deferred).

Reviewer verified batch 13 on 2026-11-29 in a fresh snapshot of `0c5a064b`: the four section4 drafts `50 passed` twice, all section4 drafts together
`373 passed, 8 skipped, 8 xfailed`, the section1 draft `6 passed` twice, and 23 of 27 negative controls rerun with the reviewer's own uniqueness-checked mutations
(all failed as expected and restored byte-identically). What was wrong or thin, and you must carry:
(a) **v3 approval table is not at 0 UNTESTED.** Row `approved | decide deny` is still `UNTESTED`, and the header lines carried from v2 still say "UNTESTED cells left: 8".
(b) **Claim-again tests are vacuous for the state guard.** In `test_mp_executing_recovery.py` the clock is frozen 2 h ahead, past the 3600 s expiry, so claim is refused by `expires_at > now`,
    not by `state = 'approved'`. The reviewer widened the claim CAS to `state IN ('approved','executing')` and all 13 tests still passed. Whenever a state guard and a time guard overlap, test each alone.
(c) **R6's "still counts as open" is only half true.** `pending_approval` (`collab.py:1366-1400`, the engine gate) looks at `state = 'pending'` only, so an `executing` row does NOT hold the engine shut. The queries at
    `collab.py:1324` and `:1518` are for staging requests only (`requester_user_id = 'system:staging'`). What does treat `executing` as open is `retention.py:39,91` (the run is never retained). Fix the table row.
(d) **Session scope has no cross-team ADMIN pin.** The reviewer replaced `ok = row is not None and (admin or row.state != "deleted")` (`discussion.py:~149`) by `ok = True` and all 8 R3 tests passed: for non-admins the
    `session_members` check hides the missing team check, but an admin of another team would pass. R3's "soft-removed member still reads" pin is also moot: real removal deletes the person's sessions
    (`section1/tests/test_member_soft_remove.py:31-66`), so that principal cannot exist. And the workspace scope-pref case was never exercised (404 only because no workspace row was seeded).
(e) **Leaving does not cancel-test the handoff.** Mutating the handoff-cancel statement in `participation.leave` (`participation.py:~179`) to `AND 1=0` left all 13 R2 tests green: nobody tests that leaving cancels a pending handoff addressed to the leaver.
(f) **R1's NONE cell has an explanation:** `control.acquire` calls `collab.join` first (`control.py:380`), which is why a non-participant can acquire; `request` was not tested for non-participants.
(g) **R5 labelled `control.md:32` UNVERIFIABLE** although the default is one grep away: `control.py:121` `_int_env(DISCONNECT_ENV, 60)` (MATCHES). Run one grep before writing UNVERIFIABLE. R5 also covered only 33 sentences.
(h) Mutations that survive because a second guard exists (`_eligible`, the leader check in `leave`) are not gaps; say "redundant guard" and name the other guard.
Keep: uniqueness check before every mutation, states reached through real routes, exact printed lines.
Hand-backs: `docs/briefs/hy4-b14-handback-<id>.md` plus `hy4-b14-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`. You have no Postgres, no Docker, no browser.

---

# ROLE AND RULES

You are hy4, a bounded worker. $0 spend. No deploys, no docker commands, no git writes (no commit, push, reset, stash, branch,
checkout, `worktree add`). Read-only git is fine. No secrets, no `.env` contents, no real home paths. No rulings that belong to a
person (no "approved", "safe", "ready", "pen-tested"). Findings stay in your hand-back only: never in a test docstring beyond a
one-line xfail reason, `STATUS.md`, `PROJECT-STATE.md`, a commit or PR text.

Each task starts with an `Assumptions:` line and a numbered plan in the form `1. step -> verify: check`.

Every new test needs a real negative control: copy the file under test to a `.mine` path with `cp`, mutate it with your edit tool,
run the test (it must fail), restore it with your edit tool, prove the restore with `cmp`. A rejected permission blocks only that
step: mark it `NEEDS-REVIEWER-RUN` and carry on.

# START STATE: PIN THE SNAPSHOT (first, before anything else)

```
REPO="/Users/user/untitled folder 2/harness"
SNAP="/private/tmp/hy4-b14/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 0c5a064b | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 0c5a064b      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t 0c5a064b` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b14-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b14-handback-<id>.md` plus `hy4-b14-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Batches 9 to 13 outputs in `docs/briefs/evidence/mp/` and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`. Decisions you must NOT settle: audit scope for refusals, path normalization,
pilot-flag coverage and fail-open values, lease release at removal, rate-limit coverage, whether `executing` approvals need a recovery path.

# TASKS, IN THIS ORDER

## S1. Close the batch 13 gaps (about 50 min, draft tests plus table fixes)
1. `approved x decide deny`: reach `approved` through real calls, then deny; assert the answer, the unchanged state and the audit row. Update the v3 table to a v4 file
   (`approval-state-table-v4-2026-11-29.md`; keep v3) with the true UNTESTED count and no stale header lines.
2. Claim-again with the clock frozen INSIDE the TTL (for example +10 min) for requester, leader and a third participant: the refusal must now come from the state guard. Do the same for `complete` on a
   `completed` row and for `decide` on a `rejected` row where an expiry could also explain the answer. Run the control that widens the claim CAS to include `executing` and confirm it now FAILS.
3. `participation.leave` by the recipient of a pending handoff cancels it; leave by someone with no handoff does not touch handoffs of others. Control: handoff-cancel statement changed to `AND 1=0` fails a test.
4. `POST /control/request` by a non-participant and by a participant: answers, rows, audit (fill R1's NONE cell). State whether `request` joins like `acquire` does (`control.py:380`).
5. Session scope, cross-team ADMIN: team-A admin on team-B session (comments list, create, notify scope-pref GET/PUT) must be 404 NOT_FOUND today; control: `ok = True` fails a test.
6. Engine gate vs `executing`: with a row `executing`, `collab.pending_approval` returns None (engine not held), while `retention` treats the run as open. Pin both (existing test to adapt:
   `test_engine_blocked_by_pending_approval_and_receives_guidance_once` in `test_collab_backend.py`). Correct the R6 table row into `executing-recovery-table-v2-2026-11-29.md`.
-> verify: updated counts; pass counts twice; every control uniqueness-checked and seen to FAIL.

## S2. What real team removal does to session and workspace membership (about 45 min, review plus pins)
R3 simulated removal with a principal that cannot exist. Use the real removal route and fixtures of `section1/tests/test_member_soft_remove.py` and `test_roster_api.py` (section1 venv, copy your draft into the
snapshot's `section1/tests/`). For one user who is a member of a team, a session (`session_members`), a workspace (`workspace_members`) and an org (`org_members`) and who holds run roles:
1. Remove the user through the real route. Table: for each of `team_members`, `session_members`, `workspace_members`, `org_members`, `auth_sessions`, `run_participants`, `control_leases`, `run_handoffs`,
   `notification_inbox`/`notification_preferences`, `presence_records`: what row state afterwards, with `file:line` of the code that decides it.
2. Then ask the question R3 asked, but in the only form that can happen: after re-seating the same user id (new team seat), what do session comments, session scope-prefs and a workspace scope-pref (seed a real
   workspace row this time, so the 200 path is exercised, and a private one) return?
3. The same table for ACCOUNT ERASURE (`erasure.py`) for the session/workspace/discussion tables.
-> verify: a table table x event with `file:line`; pass counts twice; negative controls for at least four. Open questions only.
Write to `docs/briefs/evidence/mp/removal-membership-matrix-2026-11-29.md`.

## S3. UI contract review for the other multiplayer families (about 50 min, review plus draft vitest)
Batch 9 M5 reviewed only `sharedRunPanel.tsx`/`collabApi.ts`. Do the same for `discussionApi.ts` + `discussionSection.tsx` + `discussionModel.ts`, `controlApi.ts` + `controlSection.tsx`,
`presenceSection.tsx`, `observersSection.tsx` + `ownerSection.tsx` + `intentSection.tsx` (all under `section7/app/projects/[projectId]/runs/[runId]/`).
1. Table: UI call -> backend route found? -> request keys match? -> response keys the UI reads exist? -> error codes the UI handles vs the codes the backend can return (use the denial tables and
   `control-refusal-table-2026-11-28.md` for the backend side). Include `PILOT_NOT_ENABLED` (what does the UI show per family), 429 (the limiter), 409 `LEASE_HELD`, `STALE_INTENT_VERSION`, `SESSION_FULL`.
2. List UI states with no test (`discussion.test.tsx`, `controlPanels.test.tsx`, `observers.test.tsx`, `ownerIntent.test.tsx`, `keyboard.test.tsx`, `approvalRendering.test.tsx`).
3. Draft `collab.gaps2.test.tsx` for 4 of the uncovered states in the static-render style of the existing tests; run it twice with the main checkout's `section7/node_modules` (install nothing; if absent,
   `NEEDS-REVIEWER-RUN`); controls: mutate the component or model in the snapshot copy so each test fails, restore, `cmp`.
-> verify: row counts equal the number of calls and states; vitest counts as printed.
Write to `docs/briefs/evidence/mp/ui-contract-review-v2-2026-11-29.md`.

## S4. Who gets notified about multiplayer events (about 45 min, table plus draft tests)
`collab._notify` (`collab.py:198-213`), `discussion._notify_mentions` (`discussion.py:232-258`) and `notify.emit/_emit` (`notify.py:228-362`) decide who is told. Build the table event x recipient rule:
handoff offered, handoff accepted/rejected, approval requested, approval decided, approval expired, control requested/granted/revoked, mention, lease expired.
1. For each: recipient (who), `kind`, `dedupe_key`, urgent?, and what happens when the recipient is muted (run, kind), has quiet hours, is removed from the team (real `soft_remove_seats`), is the actor
   themself, or the team is outside `HARNESS_PILOT_TEAMS`. `file:line` for every cell.
2. Draft `test_mp_notify_recipients.py` with the fake notify module the discussion fixtures use plus, where possible, the real `notifications.emit` on the section1 migration 0046 SQLite: pin the recipients
   and the dedupe behaviour (same event twice -> one row).
3. List kinds that notify nobody, and recipients computed from `run_participants` with no team-membership check.
-> verify: table rows equal events x rules listed; pass counts twice; negative controls for at least four (uniqueness-checked).

## S5. Docs against code, completed (about 60 min, review only)
R5 classified 33 sentences. Finish the job for `docs/runbooks/pilot.md` (every numbered step and every table cell, not just section 1), `docs/presence.md`, `docs/discussion.md`,
`docs/control.md` and `docs/collaboration-contract.md`: every factual sentence about behaviour, with the class MATCHES (printed `file:line`), STALE (quote both), UNVERIFIABLE (say which one grep you ran).
Re-do the `control.md:32` row. Target at least 120 rows; state the real number. Note sentences that are TRUE only because of a default that the shipped compose never sets (pilot flag).
-> verify: counts per class equal table rows; each MATCHES row's line printed; no doc edited.
Write to `docs/briefs/evidence/mp/docs-vs-code-v2-2026-11-29.md`.

## S6. The apply path and a failed apply (about 50 min, tests plus table)
`POST /runs/{id}/approvals/{approvalId}/apply` = claim, `staging.apply_group`, complete (`api.py:1378-1410`); a `StagingError` completes the row with `ok=False` (state `failed`).
Use the staging fixtures of `test_staging_e2e.py`, `test_staging_digest_binding.py` and `test_isolation_and_staging.py` (read them first; they already build a staging root).
1. Pin: apply of an approved group lands the file and ends `completed`; apply when the staged bytes changed after approval (digest binding) is refused and the row state is ...; apply when the target changed on
   disk (`StagingError`) ends `failed` with the error text in `outcome`; apply twice; apply by a non-executor; apply on a run with no staging root (`409 NO_STAGING`).
2. After `failed`: what can the requester do next (new `POST /approvals`, `amend`, claim again)? Does the staged group get a new approval (`ensure_staged_approvals`, `collab.py:1497+`)? Table state x action x answer.
3. Does a failed apply leave the file partly written? Check the workspace bytes before and after (hash).
-> verify: pass counts twice; negative controls for at least four; table with `file:line`. Open questions only.
Write to `docs/briefs/evidence/mp/apply-path-2026-11-29.md`.

# HAND-BACK FORMAT
Same as batch 13: per task status, duration, files, counts as printed, negative-control evidence (the failing run line and `cmp`, plus "uniqueness: N"), and `Least sure of:`.
Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
