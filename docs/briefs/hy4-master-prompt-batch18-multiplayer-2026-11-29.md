# Master prompt for hy4, batch 18: the wedged retry through the real route, leftover-removal routes, UI error-code coverage redone, the email delivery job with quiet hours, a full-suite flake hunt, takeover during an in-flight apply (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 17: multiplayer BUILD is not authorized (P-D7 deferred). Pin stays **`9fdf62b5`**.

Reviewer verified batch 17 on 2026-11-29 in a fresh snapshot of `9fdf62b5`: V1 `7 passed` twice, V4 `5 passed` twice, V2 `15 passed` twice, V3 `7 passed` twice, V5 vitest `2 passed` twice, and 8 of your negative controls reproduced (restored byte-identically). V1 and V4 stand. What was wrong or thin, and you must carry:
(a) **V2's central pin was vacuous.** `one()` calls `emit` without `workspace_id` or `session_id`, so `notify.py` never queries the scoped rows (it adds the workspace/session conditions only when those ids are given, `notify.py:272-278`). "A scoped quiet row is inert" passed because the row was never read. The reviewer made `emit` choose `next(r for r in reversed(rows) if r["quiet_enabled"])` (a global row replaced by the most specific enabled one): all 15 tests stayed green. After passing the scope ids, the same mutation fails 5 tests, and the real code still passes 15 (the conclusion was true; the proof was not). The reviewer replaced your file with that fix and kept yours as `test_mp_quiet_hours_scoped.py.hy4-original`. Lesson: **when a mutation that should change behaviour leaves everything green, the test is not reaching it. Try that mutation yourself before you hand back.** Your 4 controls all hit the GLOBAL code path.
(b) **V3's "no route closes a leftover" is wrong, and the test that backs it asserts nothing.** `test_grep_for_a_route_that_closes_a_leftover` only prints. `sessions.py:574-598` (`DELETE /sessions/{sid}/members/{ref}`) lets a manager set an active leftover row to `removed`: reviewer probe, real routes, 99 active including the removed member's row: manager DELETE answered **204**, active count went **99 -> 98**; `DELETE /workspaces/{wid}/members/{uid}` answered 204 too. The "least sure" note was honest, the finding line was not. A test with no `assert` is not a test.
(c) **V5's count does not reproduce with your own printed regex.** Same regex, same ten files: the reviewer got **72 codes / 167 sites**, your table has 68 / 160. Missing from the table: `BAD_PERMISSIONS`, `EMPTY_EDIT` (both `control.py`), `NOT_APPROVED`, `SELF_APPROVAL` (both `collab.py`), two of which the batch 17 prompt named. Also the class "generic fallback" for sessions/workspaces codes is unfounded: section7 calls the sessions API only from `controlApi.ts:120-131ff` (read session by run, list members, owner-transfer area); nothing in the UI adds or removes a session member, so `MEMBER_LIMIT_REACHED`, `OWNER_CANNOT_LEAVE`, `LAST_OWNER` can never reach `sharedRunPanel.tsx:366`. Those rows should say "no UI action reaches this route". And your vitest loops over all codes in one `it`, so the first failing code hides the rest.
(d) **V1's stuck case was tested one layer too low.** After `copymode#2` you call `staging.pending_groups` directly. The reviewer called the real route `POST /runs/r1/staged/approvals` (`api.py:1366-1373`, no try/except around `pending_groups`) in that state: the `FileNotFoundError` escaped the TestClient (a 500 in production); `GET /runs/r1/approvals` still answers 200.
(e) **V6 measured nothing and proposed a fix anyway.** 0/40 unpatched, 0/40 patched; the reviewer got 0/15 more. The `asyncio.sleep(0)` patch is a guess with no evidence, and your batch 16 observation (4 groups in one full-suite run) is a FULL-suite phenomenon, not a one-file one. Ran only the file alone and in a 4-file prefix.
(f) V4's `_takeable` control was vacuous and you reported it: good. Keep doing that.
Lessons: (i) a "none found" claim from a grep over four modules is not a claim about routes: read the route list (`@router.delete`) and probe it; (ii) a test must assert; (iii) a count you print must reproduce from the regex you print; (iv) mutate the behaviour you claim to pin, not a nearby line; (v) test through the route the user or operator would call.
Hand-backs: `docs/briefs/hy4-b18-handback-<id>.md` plus `hy4-b18-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`. You have no Postgres, no Docker, no browser.

---

# ROLE AND RULES

You are hy4, a bounded worker. $0 spend. No deploys, no docker commands, no git writes (no commit, push, reset, stash, branch,
checkout, `worktree add`). Read-only git is fine. No secrets, no `.env` contents, no real home paths. No rulings that belong to a
person (no "approved", "safe", "ready", "pen-tested"). Findings stay in your hand-back only: never in a test docstring beyond a
one-line xfail reason, `STATUS.md`, `PROJECT-STATE.md`, a commit or PR text.

Each task starts with an `Assumptions:` line and a numbered plan in the form `1. step -> verify: check`.

Every new test needs a real negative control: copy the file under test to a `.mine` path with `cp`, mutate it with your edit tool,
run the test (it must fail), restore it with your edit tool, prove the restore with `cmp`. Print the exact old and new text of each
mutation and the `grep -cF` count of the old text (must be 1). **At least one control per task must change the behaviour the task
claims to pin (not a neighbouring line), and you must say which claim it protects.** A rejected permission blocks only that step:
mark it `NEEDS-REVIEWER-RUN` and carry on.

# START STATE: PIN THE SNAPSHOT (first, before anything else)

```
REPO="/Users/user/untitled folder 2/harness"
SNAP="/private/tmp/hy4-b18/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 9fdf62b5 | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 9fdf62b5      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src:$SNAP/section8/src"
```

If `git -C "$REPO" cat-file -t 9fdf62b5` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp (`cd "$SNAP/section4"` with `PP4`/`$PY4`, or `cd "$SNAP/section1"` with `PP1`/`$PY1`):

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b18-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP` (same for `harness_identity` with `PP1`). If not, write `BLOCKED: import path` and stop.
Use each section's own `.venv` python, never the system python.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` or `*.test.tsx` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot first (`section4/tests/unit/`, `section1/tests/`, or the section7 run folder). Drafts that import other
drafts need those copied too (`test_mp_apply_path_real.py`, `test_mp_apply_failure_injection.py`, `test_mp_partial_apply_retry.py`,
`test_mp_notify_urgent_mute.py`, `test_mp_removal_leftovers.py`, `test_mp_leftover_caps_real_app.py`).
Same table format as batch 8 for hand-backs.

# WHAT EXISTS

Batches 9 to 17 outputs in `docs/briefs/evidence/mp/` and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`. Decisions you must NOT settle: audit scope for refusals, path normalization, pilot-flag coverage and fail-open
values, lease release at removal, rate-limit coverage, whether `executing` approvals need a recovery path, whether presence `off` should affect takeover, whether `apply_group` should be atomic, whether a removed member's leftover row should count toward the 100-seat cap, whether scoped quiet hours should exist.

# TASKS, IN THIS ORDER

## W1. The wedged state through the real route (about 50 min, tests plus a tested diff proposal)
State: `copymode#2` leaves the on-disk manifest stale (`staging.py:320` writes it once, at the end) with `staged a` consumed, so `staging.pending_groups` raises `FileNotFoundError` (`staging.py:177,197,213`). Callers: `api.py:1371` (the route, no guard) and `service.py:2205` (via `staging.stage`; read it and say whether it passes through `pending_groups`).
(1) With the V1 harness reach that state, then call, through the REAL app: `POST /runs/r1/staged/approvals`, `GET /runs/r1/approvals`, `GET /runs/r1/participants`, run-level routes that read staging (`grep -n "staging\." api.py service.py` printed), the apply route for the failed row, and a second run id in the same workspace. Record status or the raised exception for each.
(2) What clears the state? Try, one at a time and in fresh states: calling `staging.stage` again for the run (what `service.py:2205` does when the worker is confirmed dead), deleting `manifest.json` by hand, restarting-shape client, `complete ok=false` on the failed row again. Table: action x state after x does the route work again.
(3) Does the same wedge happen at the other points where `staged a` becomes MISSING (`unlink#4`, `unlink#5`, `unlink#6`, `mkdir#3`, `write_bytes#2`, `copy2#2`; the V1 table covers only `copymode#2`)? One line each.
(4) Propose the smallest diff (text only; apply it ONLY in a second snapshot) that makes `pending_groups` skip a manifest entry whose staged file is missing, rerun the same states there and the full section4 staging and collab test files before and after. Say what the diff changes for a legitimately half-staged run. Do not say it should be applied.
-> verify: pass counts twice; at least five controls (uniqueness-checked; at least one that makes the route stop raising, in a SNAPSHOT copy, to prove the test sees it).
Write to `docs/briefs/evidence/mp/wedged-staging-route-2026-11-29.md` and `test_mp_wedged_staging_route.py`.

## W2. Routes that remove a leftover (about 45 min, tests)
Read the route lists first and print them: `grep -n '@router\.\(delete\|post\|put\|patch\)' sessions.py workspaces.py orgs.py teams_api.py` (section1 `harness_identity`), with the line of each handler. Reuse the V3 app (`test_mp_leftover_caps_real_app.py`); fix its `test_grep_for_a_route_that_closes_a_leftover` so it asserts something or delete it.
Cells, real routes only (raw SQL only to seed agent rows): after a real team removal of a member who sits in a session, a workspace and an org:
(1) manager `DELETE /sessions/{sid}/members/{uid}`: status, resulting row (`status`, `left_at`), roster output (listed? `accessLost`?), the 99 -> 98 active count, audit rows (`session.member_removed` with `leaderCleared`); (2) the same for an ALREADY removed row (idempotent 204?); (3) DELETE of a leftover who is the session OWNER (`OWNER_CANNOT_LEAVE`, `sessions.py:589-591`): can anyone close that row, and does an owner-transfer route exist that could (read `session_owner_transfer` tests; probe it); (4) workspace `DELETE .../members/{uid}`: answer, row, and the `LAST_OWNER` guard (`workspaces.py:715-720`) when the leftover is the last owner; (5) org `DELETE` routes (`orgs.py`, print which): can the org owner remove a leftover; (6) the cap: with the leftover closed by (1), is the next add 201 and does a later re-add of the removed user get 201 or 409 at 100 active; (7) the leftover is closed, THEN the user is re-added to the team: which row do they end on.
Table: scope x action x actor x answer x row afterwards. Open question only: should team removal close these rows itself?
-> verify: pass counts twice; at least five controls (uniqueness-checked; at least one in `sessions.py` that makes the DELETE no longer free the seat).
Write to `docs/briefs/evidence/mp/leftover-removal-routes-2026-11-29.md` and `test_mp_leftover_removal_routes.py`.

## W3. UI error-code coverage, redone (about 45 min, review plus vitest)
(1) Extract backend codes with an `ast`-based script (stdlib `ast`, walk `Call` nodes whose callee name is `_err`, `CollabError`, `ControlError`, `HTTPException`, `Refusal`/`_Refused` if they exist, and read the second positional or `code=` keyword; also `detail={"error": {"code": ...}}` literals), over `section4/src/harness_orchestrator/*.py` and `section1/src/harness_identity/*.py`. Print the script, the file list and the count per file. Reconcile with the regex's 72/167 from the reviewer and with your 68/160: name every code the regex and `ast` disagree on.
(2) For each code classify by REACHABILITY first: list every URL the section7 UI calls (grep `IDENTITY_BASE`, `ORCH_BASE` or equivalents, `fetch(`, `call<`; print the list), map each URL to a backend route, then to the codes that route can raise. A code whose route no UI call reaches is "no UI action reaches this route". Only for reachable codes ask: specific text in `PLAIN_ERRORS` (`collabModel.ts:190-216`) / `MESSAGES` (`controlApi.ts:11-30`) or the raw-message fallback (`sharedRunPanel.tsx:366,408`)?
(3) A new vitest draft `collab.codes2.test.tsx` that uses `it.each(CODES)` so each code is its own test. Run twice; the real counts are the number of codes (print them).
Table: code x HTTP x backend file:line x route x UI call that reaches it (file:line or none) x user-visible text x class. No ruling on wording.
-> verify: vitest counts twice; at least three controls (uniqueness-checked, in `src`, symlinked `node_modules`, no install), at least one that DELETES a code from `PLAIN_ERRORS` and must fail only that code's test.
Write to `docs/briefs/evidence/mp/ui-error-code-reachability-2026-11-29.md` and `collab.codes2.test.tsx`.

## W4. The email delivery job with scoped quiet hours (about 40 min, tests)
V2 read but did not run the section1 job that sends held email (`section1/src/harness_identity/notifications.py`: find the delivery/sweep function and the digest function; print their signatures and the lines that call `quiet_until`). Run them for real on the 0046 fixture: rows `pending` with reason `quiet_hours` due 07:00, a frozen clock before and after 07:00, a global quiet window plus a DIFFERENT workspace row and a session row (written by SQL as in V2, with the scope ids passed to emit), an urgent approval, a digest-mode user. Pin: which rows are sent when, whether the job re-checks the global window at send time, whether it ever reads a scoped quiet row, and the state of `notification_inbox`/delivery rows after.
Use the fixed `test_mp_quiet_hours_scoped.py` (scope ids passed) as the base. Do NOT trust a green test: apply the mutation "the job reads the most specific enabled quiet row" and show it fails something.
-> verify: pass counts twice; at least four controls (one in the section1 delivery code, one in `notify.py`).
Write to `docs/briefs/evidence/mp/quiet-hours-delivery-job-2026-11-29.md` and `test_mp_quiet_hours_delivery_job.py`.

## W5. The full-suite flake hunt (about 40 min, measurement only; the suite takes about 2 minutes per run)
`PytestUnhandledThreadExceptionWarning` from `tests/test_scim_tokens.py::test_admin_mints_a_scim_token_shown_once` appeared in one full section1 run of yours and in none of the reviewer's three. It is a full-suite phenomenon, so measure the full suite: (1) 6 sequential full section1 runs on the unpatched snapshot with `-W error::pytest.PytestUnhandledThreadExceptionWarning` (a run that hits it prints a failure naming the test), `-p no:cacheprovider`, a private basetemp each; print the loop and one line per run (passed/failed/warnings and wall time); (2) 3 runs with two suites started at the same time (CPU contention); (3) if any run fails, print the first failing output and the test ids before it; (4) rate = failing runs / runs, per condition. Use the section1 venv only. Do not apply your `sleep(0)` patch anywhere unless a run reproduced the failure; if it did, test the patch with the same loops in a second snapshot, 6 + 3 runs.
Report honestly if nothing reproduces (0/9 is a result). No control applies; the unpatched loop is the control.
Write to `docs/briefs/evidence/mp/scim-fullsuite-flake-2026-11-29.md`.

## W6. A takeover while an apply is in flight (about 55 min, tests plus table)
The apply route runs `staging.apply_group` in `asyncio.to_thread` (`api.py:1395`). V4 covered takeover before and after an apply, never during. Build it with real code: a double that wraps `Path.write_bytes` (as the V1/V4 `Injector` does) but BLOCKS on a `threading.Event` at the first call, so the apply is paused after `tpath.unlink()` of file a; run the apply request in a second thread with its own TestClient on the same app and DB (print how you share the app); in the main thread advance the frozen clock 61 s and let `eng3` acquire the lease (takeover); then release the Event.
Record: HTTP answer of the apply request, the final bytes of a and b, the approval row (state, outcome) after, whether the old leader's own `complete_approval` inside the apply path succeeded (the staged approval's requester is `system:staging`, V4; read `api.py:1394-1410` and `collab.py:1170-1173`), audit rows in order, and what each of old leader, new leader and requester can then do to the row. Variant: the takeover happens before the apply request's claim step (thread paused at the start) and the claim already ran as the old leader.
If a frozen clock or SQLite file locking makes this impossible, say exactly why with the printed error and mark `NEEDS-REVIEWER-RUN`; do not fake it with sequential calls.
Table: pause point x actor x answer x final state. No ruling.
-> verify: pass counts twice; at least five controls (uniqueness-checked; at least one that makes the post-takeover completion succeed for the old leader, to show the test sees it).
Write to `docs/briefs/evidence/mp/apply-during-takeover-2026-11-29.md` and `test_mp_apply_during_takeover.py`.

# HAND-BACK (per task)

Status, duration, files, counts as printed (first and second run), negative-control evidence (exact old/new text, uniqueness count, which claim it protects, FAILED line, `cmp` line), and `Least sure of`. `NEEDS-REVIEWER-RUN` for anything you could not run. In the SUMMARY, say which environment each count belongs to (snapshot or checkout), list every claim you did not re-print the evidence for, and list every test you wrote that has no `assert`.
