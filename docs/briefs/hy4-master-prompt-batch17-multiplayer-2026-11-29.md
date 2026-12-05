# Master prompt for hy4, batch 17: retry after a partial apply, workspace quiet hours, the leftover cap through the real app, staging with a lease takeover, UI handling of backend error codes, a flaky teardown warning (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 16: multiplayer BUILD is not authorized (P-D7 deferred). **New pin: `9fdf62b5`** (HEAD; it adds the section1/section5 warnings patches on top of `e92fd5a6`; section4 is byte-identical to the old pin).

Reviewer verified batch 16 on 2026-11-29 in a fresh snapshot of HEAD. U1 `43 passed` twice, U6 `10 passed` twice, U2 `31 passed` twice, U3 `10 passed` twice (`15` with the removal-leftovers file). Seven of your negative controls reproduced (restored byte-identically). The U5 checker prints `rows=108 off=36`, v4 row counts equal the stated counts, the compose-unset grep over `deploy/` and the root `.env*` prints nothing, `discussion.md:206`/`CreateBody` is right. U1, U2, U3, U5, U6 stand. What was wrong or thin, and you must carry:
(a) **U4 repeated work already done.** The reviewer had already applied and committed those exact patches (`9fdf62b5`) after proving them. Check `git log` and the diff against HEAD before you build a "proposal"; a patch that is already in HEAD is not a task.
(b) **U4's numbers do not all reproduce.** Clean HEAD snapshot, run by the reviewer: `1302 passed, 68 skipped, 20 warnings` (you said 24), section5 `643 passed, 10 skipped, 9 xfailed` with no warning line (matches you). Your extra 4 are the `PytestUnhandledThreadExceptionWarning` groups from `tests/test_scim_tokens.py`; they did NOT appear in any of the reviewer's three full section1 runs (checkout, snapshot, and with the Postgres gate on), so they are intermittent. You called them part of "the final 24" without saying so. A warning that appears in some runs only is a flake, and needs a rate (task V6).
(c) **The "68 skipped" is 65 + 3.** 65 are `HARNESS_TEST_PG` gates; the other 3 exist only in a `git archive` snapshot (no `.git`: `test_version_pin_conformance`; no pytest on the interpreter: two in `test_examples_are_runnable`). In the real checkout it is 65. The reviewer ran all 65 against a throwaway Postgres: 1369 passed. Say which environment a skip count belongs to.
(d) **Some negative-control counts differ from the reviewer's rerun** (same direction, different size): `tpath.unlink` replaced by `pass`: you said 11 rows fail, the reviewer saw 27 of 43; api `except` widened to `OSError`: you said 16, the reviewer saw 38. Print the exact replacement text you used, so the count can be reproduced.
(e) **Open gaps you named and nobody closed:** retry after a partial apply (U1), workspace quiet hours (U2: you inferred "global-only" from a schema 422, never wrote the row), org leftover through a real team removal (U3 used a SQL stand-in), staging combined with a lease takeover (U6).
(f) `notify.py:337` reads only the `glob` row for quiet hours (`if glob and glob["quiet_enabled"]`); that is the reason V2 matters.
Lessons: (i) check whether a proposal is already in HEAD; (ii) a count that depends on the environment names the environment; (iii) an intermittent result needs a rate over N runs, never one run; (iv) keep: uniqueness check before every mutation, control seen to FAIL, real code under test, print the replacement text.
Hand-backs: `docs/briefs/hy4-b17-handback-<id>.md` plus `hy4-b17-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`. You have no Postgres, no Docker, no browser.

---

# ROLE AND RULES

You are hy4, a bounded worker. $0 spend. No deploys, no docker commands, no git writes (no commit, push, reset, stash, branch,
checkout, `worktree add`). Read-only git is fine. No secrets, no `.env` contents, no real home paths. No rulings that belong to a
person (no "approved", "safe", "ready", "pen-tested"). Findings stay in your hand-back only: never in a test docstring beyond a
one-line xfail reason, `STATUS.md`, `PROJECT-STATE.md`, a commit or PR text.

Each task starts with an `Assumptions:` line and a numbered plan in the form `1. step -> verify: check`.

Every new test needs a real negative control: copy the file under test to a `.mine` path with `cp`, mutate it with your edit tool,
run the test (it must fail), restore it with your edit tool, prove the restore with `cmp`. Print the exact old and new text of each
mutation and the `grep -cF` count of the old text (must be 1). A rejected permission blocks only that step: mark it
`NEEDS-REVIEWER-RUN` and carry on.

# START STATE: PIN THE SNAPSHOT (first, before anything else)

```
REPO="/Users/user/untitled folder 2/harness"
SNAP="/private/tmp/hy4-b17/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 9fdf62b5 | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 9fdf62b5      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src:$SNAP/section8/src"
```

If `git -C "$REPO" cat-file -t 9fdf62b5` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp (section1 tests: `cd "$SNAP/section1"`, `PP1`, `$PY1`):

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b17-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP` (same for `harness_identity` with `PP1`). If not, write `BLOCKED: import path` and stop.
Use each section's own `.venv` python, never the system python (a stray `tests` package in its site-packages breaks collection).

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot first (`section4/tests/unit/` for section4 drafts, `section1/tests/` for section1 drafts).
Drafts that import other drafts need those copied too (`test_mp_apply_path_real.py`, `test_mp_removal_leftovers.py`).
Same table format as batch 8 for hand-backs.

# WHAT EXISTS

Batches 9 to 16 outputs in `docs/briefs/evidence/mp/` and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`. Decisions you must NOT settle: audit scope for refusals, path normalization, pilot-flag coverage and fail-open
values, lease release at removal, rate-limit coverage, whether `executing` approvals need a recovery path, whether presence `off` should affect takeover, whether `apply_group` should be atomic, whether a removed member's leftover row should count toward the 100-seat cap.

# TASKS, IN THIS ORDER

## V1. Retry after a partial apply (about 55 min, tests plus table)
Reuse the injection harness of `test_mp_apply_failure_injection.py` (real `staging.py`, only stdlib disk calls raise). Known: after an injected failure the approval stays `executing` with no HTTP answer (`api.py:1394-1402` catches only `StagingError`), and `complete` with `ok=false` moves it to `failed` for the requester or the leader (`collab.py:1214-1229`, table `executing-recovery-table-v2-2026-11-29.md`). Nobody has run the whole sequence.
For a two-file modify group, for each of these injection points (at least `unlink#2`, `unlink#3`, `mkdir#2`, `write_bytes#1`, `copymode#2`, `copy2#1`): inject, then (1) requester completes `ok=false` -> `failed`; (2) `ensure_staged_approvals` regenerates; (3) the new row is decided and applied with NO injection. Record after each step, with hashes: target a and b, baselines, staged files, manifest, approval rows (id, state, outcome), HTTP answers, and the final bytes of both targets against the intended `a-new`/`b-new`. Say for each point whether the retry ends clean, ends 4xx/5xx, or ends with a mix (half-landed).
Also: leader claims a second time, a second `apply` call on the stuck `executing` row, and a restart-shaped case (new `TestClient` on the same DB and staging dir).
Table: injection point x step x state. Mark every row where the final target is not `a-new`+`b-new`. Open question only: should the retry be possible without a human `complete ok=false`?
-> verify: pass counts twice; at least five negative controls (uniqueness-checked; at least two in `staging.py` or `collab.py`).
Write to `docs/briefs/evidence/mp/partial-apply-retry-2026-11-29.md` and `test_mp_partial_apply_retry.py`.

## V2. Workspace and session quiet hours written straight to the table (about 35 min, tests)
`notify.py:336-342` reads quiet hours only from the global preference row, and the scoped PUT schema refuses `timezone`/`quietHours` (U2). Nobody wrote a workspace or session row with `quiet_enabled=1` to see whether `emit` honours it. Look up the columns in migration `0046` and the section1 `notifications.py` model before writing SQL; print them.
Real `notify.emit`, real preference routes, frozen `db_now` (as in `test_mp_notify_urgent_mute.py`). Cases: (a) workspace row `quiet_enabled=1` covering "now", global row off; (b) the same on a session row; (c) global row on and workspace row with a different window; (d) workspace row on, global row on but outside its window; (e) urgent approval in each; (f) the section1 mirror (`section1/src/harness_identity/notifications.py`, quiet-hours code) gives the same answer for the same rows? Print both functions' decisions side by side for 12 time points around a midnight-wrapping window.
Pin CURRENT behaviour (delivered / pending with `quiet_hours` / `urgent_bypass`). Open question only: should scoped quiet hours exist?
-> verify: pass counts twice; at least four negative controls (uniqueness-checked; at least one in `notify.py`, one in the section1 mirror).
Write to `docs/briefs/evidence/mp/quiet-hours-scoped-2026-11-29.md` and `test_mp_quiet_hours_scoped.py`.

## V3. The 100-seat cap through the real app, no SQL stand-in (about 40 min, tests)
U3's org half simulated a team-seat removal by SQL because only the orgs router was mounted. Build one app that mounts the REAL teams, orgs, workspaces and sessions routers on one SQLite database (look at how `test_mp_removal_leftovers.py` and the existing section1 fixtures assemble routers; print what you reuse). Then, using only routes (raw SQL may only seed agent rows to reach the cap):
(1) remove a team member who sits in a session, a workspace and an org; list the leftover rows in each; (2) re-add them to the team: what role do they have in session, workspace and org? (3) fill a session to 99 active, remove one real member, add 1 new: 201 or 409? Then re-add the removed member: 409 `MEMBER_LIMIT_REACHED` or 200? (4) is there any route that closes a leftover row (a leave route for the removed user, an admin purge)? Print each grep with its pattern and the file list searched. (5) org owner count (`orgs.py:247`) with a removed owner.
Table: scope x step x answer. Open question only (already filed): should leftovers count toward the cap?
-> verify: pass counts twice; at least five negative controls (uniqueness-checked; one each in `sessions.py`, `workspaces.py`, `orgs.py`).
Write to `docs/briefs/evidence/mp/leftover-caps-real-app-2026-11-29.md` and `test_mp_leftover_caps_real_app.py`.

## V4. Staging combined with a lease takeover (about 45 min, tests plus table)
Use the real `ctl` fixture of `test_control.py` together with the real staging approval path of `test_mp_apply_path_real.py` (print how you make one app serve both: control routes, collab routes, apply route, staging dir). Cells, each with real requests:
(1) a staged two-file group is requested, the leader goes quiet, `eng3` takes over after 61 s, `eng3` decides and applies: files, approval states, audit rows (names and order); (2) the OLD leader tries to decide/apply after the takeover: answers; (3) approved by the old leader, applied by the new one; (4) the old leader claims (executing), an OSError is injected into the apply (V1 harness), the lease is taken over, then the new leader and the requester each try `complete ok=false`: which succeeds, what is the state, can the new leader retry; (5) takeover while an apply is in flight in another thread is NOT in scope (mark `NEEDS-REVIEWER-RUN`).
Record also `control.acquired` audit detail and which row ids the takeover touches (it should touch none of the approvals; check).
Table: cell x actor x answer x state. No ruling.
-> verify: pass counts twice; at least five negative controls (uniqueness-checked; at least two in `control.py`/`collab.py`, one in `staging.py`).
Write to `docs/briefs/evidence/mp/staging-with-takeover-2026-11-29.md` and `test_mp_staging_with_takeover.py`.

## V5. Does the shared-run UI handle the backend error codes the previous batches pinned? (about 50 min, review plus vitest)
Backend codes pinned so far include `NOT_LEADER`, `LEASE_HELD`, `SELF_APPROVAL`, `PILOT_NOT_ENABLED`, `MEMBER_LIMIT_REACHED`, `OWNER_CANNOT_LEAVE`, `LAST_OWNER`, `NOT_EXECUTING`, `NOT_APPROVED`, `NOT_PENDING`, `NOT_AMENDABLE`, `NOT_REQUESTER`, `STAGING_MISMATCH` (`api.py:1399-1401`, the only code the apply route maps; an `OSError` escapes with no code at all), and the 429 limiter answer. The reviewer grepped `section7/{app,src,lib,components}` and found `MEMBER_LIMIT_REACHED`, `OWNER_CANNOT_LEAVE` and `LAST_OWNER` nowhere (they may still be shown through a generic fallback; that is what you must find out).
Do this: (1) extract the full code list from the backend by grep of `_err(` / `CollabError(` / `HTTPException` in `collab.py`, `control.py`, `discussion.py`, `presence*.py`, `participation*.py`, `notify*.py`, `sessions.py`, `workspaces.py`, `staging.py`, `api.py`, printing pattern, file list and count; (2) for each code find the frontend place that turns it into text (`plainErrors.ts`, `collabModel.ts`, `controlApi.ts`, `discussionApi.ts`, panel components): file:line or "none"; (3) for each "none", read what the user would see (the generic fallback) and quote the exact string from the source; (4) write a vitest draft `collab.codes.test.tsx` that renders or calls the real mapping function for each backend code and pins CURRENT output (do not change `src`); (5) run it twice with the project's vitest command in a snapshot copy (print the command and the pass counts).
Table: code x HTTP status x backend file:line x UI file:line x user-visible text x "specific / generic fallback / none". No ruling on wording.
-> verify: vitest pass counts twice; at least three negative controls (uniqueness-checked mutation of the mapping in `src`, test must fail, `cmp` restore).
If vitest cannot run (no `node_modules` in the snapshot), symlink the main checkout's `section7/node_modules` into the snapshot copy, say so, and do not install anything.
Write to `docs/briefs/evidence/mp/ui-error-code-coverage-2026-11-29.md` and `collab.codes.test.tsx`.

## V6. The intermittent teardown warning in `test_scim_tokens.py` (about 35 min, measurement plus a tested diff)
Reviewer: 3 full section1 runs printed no `PytestUnhandledThreadExceptionWarning`; your run printed 4. Fixtures: `factory` (`test_scim_tokens.py:32-38`, `engine.dispose()` after the yield) and `client` (`:41-51`).
(1) Measure: run `tests/test_scim_tokens.py` alone 30 times and `tests/test_scim_tokens.py` plus the three test files that run just before it in the full ordering 10 times (print the ordering from `--collect-only -q`), each with `-p no:cacheprovider -W error::pytest.PytestUnhandledThreadExceptionWarning`; count passes and failures. Print the loop. (2) If it reproduces, show the first failing output. If it does not, say so and give the rate (0/40 is a result, not a failure). (3) Propose the smallest fixture change (text diff only, not applied to the main checkout) and apply it in a SECOND snapshot only; rerun the same loops there. (4) The same grep in every other section1 test file that makes `create_async_engine("sqlite+aiosqlite://")` with a `factory`/`client` pair: how many share this fixture shape, printed.
No negative control applies (measurement task); the control is the same loop on the unpatched snapshot.
Write to `docs/briefs/evidence/mp/scim-teardown-flake-2026-11-29.md`.

# HAND-BACK (per task)

Status, duration, files, counts as printed (first and second run), negative-control evidence (exact old/new text, uniqueness count, FAILED line, `cmp` line), and `Least sure of`. `NEEDS-REVIEWER-RUN` for anything you could not run. In the SUMMARY, say which environment each count belongs to (snapshot or checkout) and list every claim you did not re-print the evidence for.
