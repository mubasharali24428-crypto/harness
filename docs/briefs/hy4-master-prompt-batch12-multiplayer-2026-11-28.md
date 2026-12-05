# Master prompt for hy4, batch 12: close the batch 11 gaps, then lifecycle and limiter checks (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 11: multiplayer BUILD is not authorized (P-D7 deferred).

Reviewer verified batch 11 on 2026-11-28 by re-running everything: all five drafts `67 passed` twice (153 passed, 8 xfailed with every draft
from batches 9 to 11), and all 17 negative controls were reproduced with the reviewer's own mutations. Findings you must carry:
(a) P2 left out a stored state. `complete_approval(ok=False)` writes `failed` (`collab.py:1210`; `retention._FINAL` also lists it), but the
    table has 8 states and no `failed` row, so 11 cells are missing. 48 of the 88 listed cells are still UNTESTED.
(b) P1 did not say who was calling. The caller `evil` is a team-B ADMIN (`test_presence_support.py:58`), and `put_settings` needs ADMIN
    (`presence.py:421`), so the `settings_put` row only applies to admins of non-pilot teams. Also 5 of 14 notify routes were not truly mapped:
    read, dismiss, snooze and read_all showed no change only because of the fixture's string timestamps, and scope_get/put gave 422.
(c) The batch 11 prompt asked P1 to record that `collab.pilot_allowed` (`collab.py:83-86`) treats a whitespace-only or comma-only
    `HARNESS_PILOT_TEAMS` as empty, which opens collaboration to every team. Neither the P1 doc nor the P6 draft records it. Do it now (Q1).
(d) P6 cites the register as `#p-d7`; the heading is `## P-D7 — multiplayer build go/no-go (Gate 6)` in
    `docs/decisions/2026-11-24-owner-register-defaults.md:80`. Cite the heading text, not an anchor you did not check.
(e) Good practice to keep: honest "Least sure of" lines, `cmp` proof after every restore, NOT FOUND instead of guessing.
Hand-backs: `docs/briefs/hy4-b12-handback-<id>.md` plus `hy4-b12-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`.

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
SNAP="/private/tmp/hy4-b12/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 0c5a064b | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 0c5a064b      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t 0c5a064b` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b12-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b12-handback-<id>.md` plus `hy4-b12-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Outputs of batches 9 to 11 in `docs/briefs/evidence/mp/` and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`; hand-backs
`hy4-b9-*` to `hy4-b11-*`. Read the SUMMARY files first; do not redo them. Decisions you must NOT settle: audit scope for refusals, path
normalization, whether participation/presence/notify honour the pilot flag, whether `/approvals` POST should be rate limited.

# TASKS, IN THIS ORDER

## Q1. Allowlist fail-open and the notify blind spot (about 45 min, pins plus doc edits to your own drafts)
1. Draft `test_mp_flag_failopen_pins.py`: for `HARNESS_PILOT_TEAMS` values `""`, `" "`, `","`, `" , "`, `"team-a,"`, `",team-a"`, `"Team-A"`
   (case), `"team-a team-b"` (space separated), and a 10k-team list, record on the collab route and the discussion route which teams
   get through. Pin current behaviour (docstring: "pins current behaviour, not a ruling"). Include how `collab.pilot_allowed` is called
   in `api._pilot_gate`, `discussion.search`, `exports.py` and `search.py` (list every caller with `file:line`).
2. Find where `HARNESS_PILOT_TEAMS` is set in `deploy/`, compose files, `.env.example` and docs, and what value ships by default
   (`file:line`, never read a real `.env`).
3. Redo the notify rows of the P1 impact map with a fixture that has real timestamps so read, read_all, dismiss, snooze and scope
   preferences actually change rows; state the caller role for every row (ENGINEER, VIEWER and ADMIN, not only `evil`). Update
   `flag-bypass-impact-2026-11-28.md` with a second table instead of rewriting the first.
4. Add the fail-open fact and the role fact to the Question 3 "evidence" of `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`
   without choosing an option and fix the register citation (item d above).
-> verify: pass counts twice; negative control for at least four; a table of value x (collab, discussion) x (gets through?).

## Q2. Approval table repair and the safety-relevant UNTESTED cells (about 50 min, table plus draft tests)
1. Add the `failed` state: 11 new cells, and confirm from the code every state the column `state` can hold (`grep` every
   `state = '...'` write and the migration constraint, if any). If other stored states exist, add them too and restate the cell count.
2. From the UNTESTED cells, draft tests for these first: no re-execution (claim and apply on `completed`, `failed`, `rejected`,
   `expired`, `invalidated`); `decide` on every non-pending state; `complete` with `ok=False` then `claim` again; expiry exactly at
   `expires_at`; `apply` by a non-executor. Use the real routes. Aim for at least 15 new tests.
3. Anything surprising: `xfail(strict=True)` plus a line in the hand-back.
-> verify: updated row count equals states x 11; pass count twice; negative controls for at least five tests.
Write the updated table to `docs/briefs/evidence/mp/approval-state-table-v2-2026-11-28.md` (keep v1 as is).

## Q3. A leader or participant is removed from the team while the run is live (about 45 min, pins plus review)
P4 showed `soft_remove_seats` sets `team_members.user_id = NULL` (`memberships.py:37-52`) while `run_participants`, `control_leases` and
`run_handoffs` keep the old user id. Build the scenario table and pin current behaviour with SQLite tests, in
`test_mp_member_removal_live_run.py`, with the real routes where possible:
a. the removed user holds the leader lease: what do `GET /participants`, `claim_leader` by someone else, `expire_lease_if_due` and
   `sweep_expired_leases` do, and for how long is the run led by a person who cannot call the API?
b. the removed user has a pending approval request, a pending handoff to or from them, a muted pref row, a presence row.
c. the removed user's still-valid session token calls the collab routes: refused? with which code, and is it audited?
d. the removed user is re-added to the team: do they get the old roster row or the old leadership back?
-> verify: a table scenario x (response, rows changed, audit row) with `file:line`; pass counts twice; negative control for at least four.
Write the table to `docs/briefs/evidence/mp/member-removal-live-run-2026-11-28.md`. Open questions as questions only.

## Q4. Run the deployed rate limiter locally (about 40 min, tests, no docker)
P5 left "deployed app limiter" as NEEDS-REVIEWER-RUN. It does not need docker: build a tiny FastAPI app in the test, install
`install_orchestrator_rate_limit(app, session_factory=..., routes=(*DEFAULT_PROTECTED_ROUTES, *MUTATION_ROUTE_LIMITS), route_limits={**ORCHESTRATOR_ROUTE_LIMITS, **MUTATION_ROUTE_LIMITS})`
exactly as `deploy/runners/services.py:462-467` does (read `section1/src/harness_identity/ratelimit.py:189` and
`contracts/src/harness_contracts/ratelimit.py:149` first), mount the real orchestrator collab router if feasible, otherwise stub
handlers on the same path templates. Draft `test_mp_limiter_runtime.py`: 61 handoff requests in one minute from one IP, same from two IPs,
60/120 boundaries, `Retry-After` header value, whether GET `/approvals` polling at 3 s intervals is affected, and what the limiter keys
on (IP only, or user, or path template; check `X-Forwarded-For` handling and say whether a client can spoof it). Pin results.
-> verify: pass counts twice; negative control that changes one limit and fails. If building the app is not possible, say exactly why and mark `NEEDS-REVIEWER-RUN`.

## Q5. Audit log integrity for multiplayer events (about 40 min, review plus draft tests)
`test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency` only runs on Postgres. Read the audit writer used by
`collab._audit` / `discussion._audit` / `presence.audit` (`file:line`), and answer with `file:line`: are `authz.denied` rows part of the
chain, who verifies the chain and when, what a tamper (edit, delete, reorder one row) looks like to the verifier. Draft SQLite tests in
`test_mp_audit_chain_sqlite.py` that write real collab audit rows through the routes and then run the repo's own verifier after (a) no
change, (b) editing one `detail`, (c) deleting a middle row, (d) swapping two rows. If no verifier works on SQLite, say so and list what
it needs. Never edit the verifier.
-> verify: pass counts twice; negative control; table tamper x (detected?) with `file:line`.

## Q6. The multiplayer e2e that was never run (about 35 min, review only)
Read `section7/e2e/multiplayer.e2e.ts` (252 lines) and `deploy/pilot/run_smoke.py`'s multiplayer parts. Table: each step, the API route it
reaches, the assertion, whether the assertion would fail if the feature broke (assertion-failability), any fixed sleeps (the state
file mentions a 30 s wait for peer-offline), what it needs (stack, ports, browser, env vars) and what it writes (do not run it).
List the unit-level drafts from batches 9 to 11 that already cover each step, and the steps only the e2e covers.
-> verify: row count equals the step count; every row has `file:line`.
Write to `docs/briefs/evidence/mp/multiplayer-e2e-review-2026-11-28.md`.

# HAND-BACK FORMAT
Same as batch 11: per task status, duration, files, pytest counts as printed, negative-control evidence (failing run line and `cmp`), and
`Least sure of:`. Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
