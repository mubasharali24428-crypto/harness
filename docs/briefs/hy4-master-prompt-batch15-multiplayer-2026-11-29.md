# Master prompt for hy4, batch 15: real staging apply, a real docs audit, removal leftovers, takeover boundaries, warnings (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 14: multiplayer BUILD is not authorized (P-D7 deferred).
**New pin: commit `e92fd5a6`** (master plus one commit that registers the sqlite datetime adapter in `section4/tests/conftest.py` and filters one third-party notice in
`section4/pyproject.toml`, so section4 test runs now print NO warnings; anything that still warns is new and must be explained). Use `git archive e92fd5a6`, not `0c5a064b`.

Reviewer verified batch 14 on 2026-11-29 in a fresh snapshot of `e92fd5a6`: section4 drafts `26 passed` twice, section1 `4 passed` (plus the batch 13 socket draft, `10 passed`),
vitest `4 passed` twice, and 24 of 25 negative controls rerun with the reviewer's own uniqueness-checked mutations (all failed as expected, restored byte-identically).
S1, S2, S3 and S4 stand. Two tasks do NOT stand, and you must carry why:
(a) **S6 stubbed the module under test.** `test_mp_apply_path.py` replaces `staging.apply_group` with a fake that writes `b"applied"` (`ok_apply`) and a fake that raises `StagingError`.
    So "the file lands", "bytes identical after a failed apply" and "digest binding" are statements about the stub, not about `staging.py`. Batch 14 told you to use the staging fixtures of
    `test_staging_e2e.py`, `test_staging_digest_binding.py` and `test_isolation_and_staging.py`. Use the REAL `staging` module; inject only a temp directory root.
    Also: `api.py:1396-1402` catches only `staging.StagingError`. Any other exception from `apply_group` (OSError mid-write, a bug) would leave the row `executing` with no `complete`: nobody tested it.
(b) **S5 is not an audit.** 107 of 130 rows are UNVERIFIABLE, enumerated "26 per doc mechanically", including headings and half sentences ("Part 32 of the master prompt"), and
    `pilot.md:17-18` is marked UNVERIFIABLE although batch 13 R5 already classified it MATCHES (`collab.py:80-86`). A row you cannot decide after one grep means you have not read the code. Redo it (task T2).
(c) Smaller: S4 never exercised row-level dedupe with the real `notifications.emit` (section1 migration 0046); S6's partial-write question is unanswered for a real failure mid-write;
    S1's control-request pin does not separate "non-participant" from "no holder" (the route is `request_control`, `control.py:330-339`; `join` first, then 409 `CONTROL_FREE` when nobody leads).
Lessons to apply: (i) never stub the code under test; a double is allowed only for the OUTSIDE world (clock, directory, model). (ii) Never mechanically enumerate; read, then classify.
(iii) Before you classify, cross-check earlier tables in `evidence/mp/` so you do not contradict a finding you already made. (iv) A row UNVERIFIABLE after one grep is a task not done.
Keep: uniqueness check before every mutation, control seen to FAIL, states reached through real routes, exact printed lines.
Hand-backs: `docs/briefs/hy4-b15-handback-<id>.md` plus `hy4-b15-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`. You have no Postgres, no Docker, no browser.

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
SNAP="/private/tmp/hy4-b15/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive e92fd5a6 | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 e92fd5a6      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t e92fd5a6` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b15-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b15-handback-<id>.md` plus `hy4-b15-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Batches 9 to 14 outputs in `docs/briefs/evidence/mp/` and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`. Decisions you must NOT settle: audit scope for refusals, path
normalization, pilot-flag coverage and fail-open values, lease release at removal, rate-limit coverage, whether `executing` approvals need a recovery path.

# TASKS, IN THIS ORDER

## T1. The apply path on the REAL staging module (about 60 min, tests plus table)
Read first: `section4/src/harness_orchestrator/staging.py` (whole file), `api.py:1378-1410`, `tests/unit/test_staging_e2e.py`, `test_staging_digest_binding.py`, `test_isolation_and_staging.py`.
Redo S6 with the real `staging.stage_*`/`pending_groups`/`apply_group` and a temp staging root and workspace (no monkeypatch of `staging`; you may monkeypatch only `api._staging_root` to hand the temp paths over).
1. Pin: a staged modify, create and delete group each land (bytes, mode, hash before/after) and the approval ends `completed` with the outcome text; the digest the leader approved is the one over the real staged bytes
   (change the staged file after approval: refused where, with which code, state afterwards); the target file changed on disk after staging (what does `apply_group` raise, state `failed`, bytes unchanged?);
   a path that escapes the workspace; an existing symlink target; a read-only target; apply twice.
2. A failure that is NOT `StagingError` (make the temp directory unwritable after the claim, or fill the disk quota by pointing at a read-only mount; if you cannot produce a real OSError, say so): what happens to the approval row,
   to the HTTP answer (500?), and to the bytes? Pin it. Expected by the reviewer from reading `api.py:1396-1402`: the row stays `executing`. Prove or refute.
3. Multi-file group: first file written, second fails: is the first file left written? (answer for the real `apply_group`, with hashes).
4. After `failed`: new `POST /approvals` for the same paths, `ensure_staged_approvals` (`collab.py:1497+`) -- does the staged group get a fresh approval?
-> verify: pass counts twice; negative controls for at least five tests (uniqueness-checked; mutate `staging.py` itself for at least two); table state x action x answer with `file:line`.
Write to `docs/briefs/evidence/mp/apply-path-real-2026-11-29.md` and `test_mp_apply_path_real.py` (keep the stubbed draft as is; say in the doc which stub-based claims of batch 14 are now confirmed, changed or refuted).

## T2. Docs against code, done properly (about 75 min, review only)
Scope is SMALLER than S5 on purpose: `docs/runbooks/pilot.md` (all of it), `docs/presence.md`, `docs/discussion.md`. Read each doc top to bottom. Extract only FACTUAL claims about behaviour (a number, a code, a route, a default, a role, "never", "always", a step that says what the system does);
skip headings, purpose statements and prose that decides nothing. For every claim: the deciding code or test with a PRINTED `file:line`, class MATCHES / STALE (quote both) / UNVERIFIABLE (name the exact grep run and what you would need).
Cross-check `evidence/mp/docs-vs-code-2026-11-28.md` and `-v2-2026-11-29.md` first: your classes must not contradict them without saying why. Known: `pilot.md:14-15` and `:19` are STALE; `pilot.md:16-18` MATCHES.
Also verify the RUNBOOK STEPS in `pilot.md` sections 5 to 8 (rollback, stop conditions, stages): each command or env name they tell an operator to use must exist (`grep`), including `scripts/test-alerts.sh`, the metrics names and the ports.
Acceptance: UNVERIFIABLE at most 10 percent of rows, each with the named grep; a row count you did not pad. Report the real number.
-> verify: counts per class equal rows; every MATCHES line printed; no doc edited.
Write to `docs/briefs/evidence/mp/docs-vs-code-v3-2026-11-29.md`.

## T3. Real notification rows for multiplayer events (about 50 min, draft tests in section1)
S4 pinned recipients with a fake notify module. Use the REAL `harness_identity`-side `notify.emit` path of section4 (`notify.py:228-362`) on the real section1 migration 0046 SQLite fixture (see `test_notify.py` for how it is built; the S4 attempt lacked collateral tables: add them from migrations after `PRAGMA table_info`).
1. Row-level dedupe: the same `approval:{aid}` request emitted twice -> one inbox row, `count` and `updated_at`; handoff offer twice; a mention twice.
2. A recipient who is soft-removed (real `soft_remove_seats`) or never a team member: `_emit` refuses (`notify.py:265-269`); what does `collab._notify` do (logged warning, no raise)? Is the approval still created?
3. Muted run, muted kind, quiet hours, and `urgent` for `approval` kind: which rows are created, which have `email_state` set.
4. The three events that notify nobody (approval decided, approval expired, control events, lease expired): does anything else tell the requester (a collab event, the history)? Table event x channel (inbox, collab event, audit, UI poll) with `file:line`.
-> verify: pass counts twice; negative controls for at least five (uniqueness-checked). Open questions only (for example: should the requester be told when the leader decides?).
Write to `docs/briefs/evidence/mp/notify-rows-2026-11-29.md`.

## T4. Leftover rows of a removed member (about 50 min, tests in section1)
S2 found that real removal keeps `session_members`, `workspace_members` and `org_members` rows. Find what those leftovers do, with the real routes and fixtures of `test_roster_api.py`, `test_workspaces_support.py` and the session tests:
1. After removal, what do the session members list, the workspace members list, and the org members list return for the removed user (listed? name shown? status?), and who can still see that.
2. Capacity: do leftover rows count toward any member cap (`maxParticipants`, session size, workspace seats)?
3. Ownership: the removed person owned a session or a workspace. Who is the owner now? Can the sole owner be removed (is there a guard like `LAST_ADMIN`)? (see `test_session_owner_transfer_pg.py` for the Postgres half; SQLite half only.)
4. Mentions and notification targets: `discussion._valid_mentions` (session branch joins `team_members`) and `notify` for a removed user with a leftover `session_members` row.
5. Re-seating: does the person get the old session/workspace role back with no invitation? (S2 pinned the fresh seat; pin the effect on session access with the real session routes.)
-> verify: table leftover row x question with `file:line`; pass counts twice; negative controls for at least four. Open questions only.
Write to `docs/briefs/evidence/mp/removal-leftovers-2026-11-29.md`.

## T5. Control takeover: grace and presence boundaries (about 45 min, draft tests)
`control.md:32` and `control.py:120-135` (`_grace`, `_takeable`) let another engineer take a lease from a holder who has no live presence for `HARNESS_CONTROL_DISCONNECT_SECONDS` (default 60).
Using the `ctl` fixture (`test_control.py`, frozen clock, real migration 0043, presence tables) pin: (a) boundary at 59, 60 and 61 seconds since the holder's last renewal with no presence rows; (b) the holder has a live presence row (online, idle, expired) at each boundary;
(c) team presence mode `off` and `limited` (does the holder ever have presence rows? then is every lease takeable after 60 s even though the holder is working?); (d) presence tables absent (the "unknown" branch in `control.md`); (e) `takeover` audit detail `holder_disconnected`;
(f) takeover while the holder has a pending approval and an `executing` approval; (g) takeover by a viewer (refused), by a non-participant engineer (auto-join) and by someone at the participant cap.
-> verify: a table condition x result with `file:line`; pass counts twice; negative controls for at least five (uniqueness-checked; change `_grace`, the presence query and the `takeover` branch). Open questions only (for example: should presence `off` disable takeover?).
Write to `docs/briefs/evidence/mp/control-takeover-2026-11-29.md`.

## T6. Warnings audit of the other sections (about 30 min, review only, patches proposed not applied)
Section4 now runs with no warnings (see the pin). Run, WITHOUT changing anything in the snapshot, `section1`, `section5` and `section7` (`npx vitest run`, using the main checkout's `node_modules`) and group their warnings by category, source file and test count
(`-p no:cacheprovider -rw` and `-W default`). The reviewer saw 4 warnings in section1 draft runs. For each group: where it comes from (our code, a test fixture, a dependency), whether a fix like section4's (an explicit adapter, a scoped filter) would remove it, and a
proposed diff written to `docs/briefs/evidence/mp/warnings-proposals-2026-11-29.md` (diff text only; do not apply, do not edit `pyproject.toml` or `conftest.py` in the main checkout).
-> verify: a table of warning groups with counts that add up to each run's printed total.

# HAND-BACK FORMAT
Same as batch 14: per task status, duration, files, counts as printed, negative-control evidence (the failing run line and `cmp`, plus "uniqueness: N"), and `Least sure of:`.
Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
