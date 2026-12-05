# Master prompt for hy4, batch 16: apply failure injection, urgent vs mute, session caps with leftovers, a tested warnings patch, docs hygiene, takeover with approvals (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 15: multiplayer BUILD is not authorized (P-D7 deferred). Pin stays **`e92fd5a6`** (section4 prints no warnings).

Reviewer verified batch 15 on 2026-11-29 in a fresh snapshot of `e92fd5a6`: section4 drafts `19 passed` twice, section1 drafts `13 passed` twice, section1 full suite `1315 passed, 68 skipped, 1820 warnings`
(exactly T6's number), and 19 of 22 reviewer-made negative controls failed as expected (restored byte-identically). T1, T2 (mostly), T3, T4 (mostly), T5 stand. What was wrong or thin, and you must carry:
(a) **T4 said "no session-size cap found" and there is one that counts the leftovers.** `sessions.py:469-472`: `SELECT COUNT(*) FROM session_members WHERE session_id=:s AND status='active'` then
    `MEMBER_LIMIT_REACHED` at `MAX_MEMBERS = 100` (`sessions.py:36`). A removed member's `active` row (kept by removal, batch 14 S2) still counts. A "not found" claim needs the printed grep, including COUNT queries.
(b) **T6's proposed patches are wrong and untested.** (i) The adapter in the proposed `section1/tests/conftest.py` returns `isoformat()` with `T` and adds `+00:00` to naive values; the default adapter, and commit `e92fd5a6`,
    store `isoformat(" ")` unchanged. A different stored text can change SQLite string comparisons. (ii) The proposed filter ends with `:DeprecationWarning`, but `StarletteDeprecationWarning`'s MRO is `UserWarning, Warning` (not a
    `DeprecationWarning`), so that filter matches nothing; `e92fd5a6` uses no category. A patch you did not run is not a proposal.
(c) **T2's `Line` column drifts.** Of 13 rows the reviewer sampled, 4 cite a doc line that does not contain the claim (`pilot.md:16`, `:116`, `:139`, and `discussion.md:206` cites `MAX_EXPORT` for "no attachments", which is
    true for another reason: `CreateBody` has no attachment field). Print the doc line before citing it.
(d) **T3 left holes the reviewer found by mutation.** Changing `if not urgent and await _muted(` to `if await _muted(` (`notify.py`) and `if inapp == "off":` to `if False:` both left all 8 tests green: nobody tests that an
    URGENT event (`approval`) still reaches a muted user, nor the in-app preference `off`.
(e) **T1 left holes:** removing the `manifest.get(p, {}).get("action") != action` guard (`staging.py:266`) left 7 tests green (no test applies a path set staged for another action; say if a later check makes it redundant).
    More important: `apply_group` is not atomic. It validates all paths first (`:283-295`), then for each path does `tpath.unlink()` BEFORE writing (`:298-299`, `:306`). A failure between unlink and write loses the target.
(f) Redundant guards that survive mutation are fine if you name the other guard (`_takeable`'s `lease is None` branch; `control.acquire` handles `leader is None` first).
Lessons: (i) a "none found" claim needs the pattern you grepped, printed. (ii) A patch you propose must be applied in a snapshot and the suite rerun. (iii) Doc line numbers: print the line. (iv) Keep: uniqueness check before every mutation, control seen to FAIL, real code under test.
Hand-backs: `docs/briefs/hy4-b16-handback-<id>.md` plus `hy4-b16-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`. You have no Postgres, no Docker, no browser.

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
SNAP="/private/tmp/hy4-b16/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive e92fd5a6 | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 e92fd5a6      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t e92fd5a6` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b16-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b16-handback-<id>.md` plus `hy4-b16-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Batches 9 to 15 outputs in `docs/briefs/evidence/mp/` and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`. Decisions you must NOT settle: audit scope for refusals, path normalization, pilot-flag coverage and fail-open
values, lease release at removal, rate-limit coverage, whether `executing` approvals need a recovery path, whether presence `off` should affect takeover, whether `apply_group` should be atomic.

# TASKS, IN THIS ORDER

## U1. Failure injection inside the real `apply_group` (about 55 min, tests plus table)
Read `staging.py:259-325` again. Use the REAL module (no stub of `staging`); you may monkeypatch ONLY outside-world calls that stand in for disk errors, each one at a time, and say which: `Path.unlink`, `Path.mkdir`, `Path.write_bytes`, `shutil.copymode`, `os.symlink`, `shutil.copy2` (as raised OSError at the n-th call).
For a modify group of two files (a existing, b new) and a delete group: inject the error at each step for file a, then for file b. For each injection record, with hashes: target bytes (a and b), baseline bytes, staged bytes, manifest entries, approval state/outcome, HTTP answer, and whether `ensure_staged_approvals` would regenerate an approval.
Table: injection point x file x state of (target, baseline, staged, manifest, approval). Mark every row where the TARGET is lost or half written. Also: add the missing test for the action-mismatch guard (`staging.py:266`) and say which later check, if any, makes it redundant.
-> verify: pass counts twice; negative controls for at least five (uniqueness-checked; at least two in `staging.py`). Open question only: should apply be atomic?
Write to `docs/briefs/evidence/mp/apply-failure-injection-2026-11-29.md` and `test_mp_apply_failure_injection.py`.

## U2. Urgent versus muted, preferences and quiet hours, on real emit (about 50 min, draft tests in section1)
Same fixture as `test_mp_notify_rows.py`. Pin with the real `notify._emit`: (a) an urgent event for a user who muted the run, the kind, the session and the workspace (four cases): row created? (`notify.py` says urgent bypasses mute); (b) a non-urgent one: suppressed, with `reason`;
(c) in-app preference `off` globally, per workspace, per session, and the override order (session over workspace over global); (d) email modes `off|urgent|immediate|digest` with `email_state` and `email_due_at` set for `approval` (urgent) and `mention`; (e) quiet hours around `email_due_at`
(`quiet_until`, `notify.py:111-135`), with the user's time zone; (f) `count`/`group_key` growth when 3 approvals arrive in one group window.
-> verify: a table case x row result with `file:line`; pass counts twice; negative controls for at least six (include the two the reviewer found surviving: `if not urgent and await _muted(` and `if inapp == "off":`).
Write to `docs/briefs/evidence/mp/notify-urgent-mute-2026-11-29.md`.

## U3. Caps and ownership with leftover rows (about 50 min, tests in section1)
Fix T4's "no cap found": with the real routes of `test_roster_api.py` and the session tests, create a session with 99 active members including 2 users whose team seats are then really removed (leftover `active` rows).
1. Does an add of the 100th and 101st member refuse with `MEMBER_LIMIT_REACHED` while two of the 100 are removed people? Does the session owner see which rows are dead (`has_access` in `sessions.py:448-456`)? Can an admin remove the dead rows (route, role)?
2. The same for the workspace members list and any workspace seat cap (grep the pattern and print it, say "none" only with the grep shown); org members.
3. Ownership: the removed person is the sole owner of a session and of a workspace: what do owner-only routes answer for the remaining members (rename, add member, delete, transfer)? Is there a last-owner guard like `LAST_ADMIN` (`teams_api.py:152-155`)? Pin what exists.
4. Re-seating the same person: does the old `active` row restore their old session role with no invitation (T4 pinned only that the row survives)? Use the real session routes with a newly seated principal.
-> verify: table leftover x question with `file:line` (every "none" backed by the printed grep); pass counts twice; negative controls for at least five.
Write to `docs/briefs/evidence/mp/leftover-caps-ownership-2026-11-29.md`.

## U4. Make the warnings proposals real (about 45 min, tested in snapshots, nothing applied)
Take T6's proposals for `section1` and `section5`, correct them, and PROVE them. In a snapshot of `e92fd5a6`:
1. `section1/tests/conftest.py`: register the same adapter as `section4/tests/conftest.py` (`datetime` -> `v.isoformat(" ")`, `date` -> `v.isoformat()`). If `section1/tests/conftest.py` already exists, add to it; show the diff.
2. `section1/pyproject.toml` and `section5/pyproject.toml`: a scoped `filterwarnings` entry WITHOUT a category (copy `section4/pyproject.toml` at `e92fd5a6`); confirm with `python -c "import starlette.exceptions as e; print(e.StarletteDeprecationWarning.__mro__)"` and show it.
3. Rerun the FULL section1 and section5 suites and report `passed/skipped/xfailed/warnings` before and after; the pass/skip counts must be identical and only the intended groups may disappear. Group what remains (the `on_event` group and the thread-exception group) with `file:line` for each source, and for the thread-exception group name the fixtures and the exact teardown order.
4. Write the two diffs to `docs/briefs/evidence/mp/warnings-patches-tested-2026-11-29.md` as text. Do not apply them to the main checkout.
-> verify: before/after counts printed from real runs (full suites; if one takes more than 10 minutes, run it in the background and say so); a negative probe: a deliberate `warnings.warn("probe", UserWarning)` test still shows.

## U5. Docs hygiene and the three docs S5 botched (about 70 min, review only)
1. Mechanical re-check of `docs-vs-code-v3-2026-11-29.md`: write a tiny script (stdlib) that, for every row, prints the doc line it cites; for each row where that line does not contain the claim's key words, correct the line number (search the doc for the claim). Report how many rows were off and by how much. Fix the evidence labels that cite the wrong code (`discussion.md:206`).
2. Audit `docs/control.md`, `docs/collaboration-contract.md` and `docs/realtime.md` with the SAME method as T2 (read, extract factual claims, printed deciding code, at most 10 percent UNVERIFIABLE with the named grep), at least 40 rows per doc where the doc has that many factual claims; state the real count. Cross-check the earlier tables first.
3. List every place where a doc statement is true only because the shipped compose does not set a variable (the pilot flag, the trusted-proxy variable, anything else you find in these docs), with the compose file and line that shows the variable is not passed.
-> verify: counts per class equal rows; every MATCHES line printed.
Write to `docs/briefs/evidence/mp/docs-vs-code-v4-2026-11-29.md`.

## U6. Takeover and approvals together (about 45 min, draft tests)
T5 left open: takeover while the holder has a pending approval and an `executing` approval. Using the `ctl` fixture and the approval helpers of `test_mp_batch13_gaps.py`:
1. The holder (leader) has: (a) a pending approval from another participant; (b) an approved, unclaimed one; (c) an `executing` one; (d) a pending handoff to someone. Another engineer takes the lease over after the 60 s grace with no presence. For each: the approval state afterwards, who can decide/claim/complete, whether the pending handoff is cancelled, the audit and event rows.
2. The takeover happens between `claim` and `complete`: can the old leader still `complete` (they are the requester or not)? Can the new leader? (`_require_executor`, `collab.py:1170-1173`).
3. Takeover when presence mode is `off` is refused (T5); with mode `off`, how does a stuck lease ever free up other than expiry (900 s)? Pin the time at which a second engineer CAN acquire.
-> verify: a table scenario x result with `file:line`; pass counts twice; negative controls for at least five (uniqueness-checked).
Write to `docs/briefs/evidence/mp/takeover-with-approvals-2026-11-29.md`.

# HAND-BACK FORMAT
Same as batch 15: per task status, duration, files, counts as printed, negative-control evidence (the failing run line and `cmp`, plus "uniqueness: N"), and `Least sure of:`.
Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
