# Master prompt for hy4, batch 13: remaining multiplayer gaps (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 to 12: multiplayer BUILD is not authorized (P-D7 deferred).

Reviewer ran batch 12 (Q1 to Q6) itself on 2026-11-28. Result: all drafts of batches 9 to 12 together `331 passed, 8 xfailed` with a throwaway
Postgres (`323 passed, 8 skipped, 8 xfailed` without), 68 vitest tests in the collab suite. Read `docs/briefs/evidence/mp/*-2026-11-28.md` first; do not redo them.
You have NO Postgres and no Docker: anything that needs them is `NEEDS-REVIEWER-RUN` and goes into a runbook line, never a claim.

Lessons from batch 12 you must apply (each cost the reviewer a rerun):
(a) A negative control must change code that actually runs in the test. Before trusting one, check the old text is UNIQUE (`grep -c`), or you hit the first
    occurrence in a sibling function; and confirm the control FAILS. A control that passes proves nothing: say so and redo it.
(b) Reach every state through the real routes, never by writing the state column, unless the task says a state is unreachable.
(c) Print the cited line before writing `file:line`. Off-by-one cites were found in every earlier batch.
(d) Do not use `sed -i` without `''` on macOS; use your edit tool.
(e) Where a fixture lacks a column or table, add it in the test (`PRAGMA table_info` first) rather than skipping.
Findings stay open questions, never answers. Do not write "recommended", "safe", "secure" or "compliant".
Hand-backs: `docs/briefs/hy4-b13-handback-<id>.md` plus `hy4-b13-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`.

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
SNAP="/private/tmp/hy4-b13/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 0c5a064b | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 0c5a064b      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t 0c5a064b` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b13-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b13-handback-<id>.md` plus `hy4-b13-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Batches 9 to 12 outputs in `docs/briefs/evidence/mp/` (tables, drafts, reviews) and `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`.
Decisions you must NOT settle: audit scope for refusals, path normalization, pilot-flag coverage and its fail-open values, lease release at removal,
rate-limit coverage, whether `executing` approvals need a recovery path.

# TASKS, IN THIS ORDER

## R1. Control and intent routes: refusal table and gap tests (about 50 min, table plus draft tests)
The denial matrix of 2026-10-18 covers the 15 collab routes only. `control.py` (acquire, renew, release, transfer, revoke, decide, view, intent,
conflicts; renew route at `control.py:1081`) is also pilot-gated (batch 12 Q1) and has no matrix.
1. Enumerate every route in `control.py` from `app.openapi()["paths"]` (FastAPI nests routers: not `app.routes`); state the count and print the list.
2. Table: route x refusal (cross-team 404, viewer or role 403, non-holder, non-participant, stale version, expired lease, pilot off) -> HTTP/code, audited?
   (yes/no/n.a.), existing test id or `NONE`. Use `test_control.py` (`ctl` fixture, real migration 0043, frozen clock) to find existing tests.
3. Draft `test_mp_control_refusals.py` for the `NONE` cells reachable on SQLite; same pattern as `test_collab_denial_audit.py` (exactly one audit row per refusal).
-> verify: route count equals table rows; pass counts twice; negative controls for at least five tests (apply lesson a).

## R2. The 8 untested approval cells: participant leave, and a lease that lapses mid-approval (about 40 min, draft tests)
v2 table (`approval-state-table-v2-2026-11-28.md`) leaves `participant leave` x 8 states UNTESTED, because the leave route is in `participation.py:157-185`
and was not mounted in the collab fixture.
1. Mount `participation.router` next to the collab router (see `test_presence_support.py` for how presence mounts) and, for each of the 8 stored states, reach the
   state through real calls, then have the requester call `POST /runs/{id}/participation/leave`: assert the approval state and rows do not change, what audit rows appear,
   and what the requester's own later `claim`/`complete` answer (the requester left the roster).
2. Same for the LEADER leaving: what happens to the lease and to open handoffs (`participation.py:170-185`), then who can decide a pending approval.
3. A lease that lapses (`control_leases.expires_at` passes on the frozen clock) while an approval is `pending`, `approved` and `executing`: who can decide, claim, complete.
-> verify: updated count of UNTESTED cells (target 0, or list what is still missing and why); pass counts twice; negative controls for at least four tests.
Write to `docs/briefs/evidence/mp/approval-state-table-v3-2026-11-28.md` (keep v2).

## R3. Session-scope and workspace-scope discussion and notify (about 45 min, review plus draft tests)
Batches 9 to 12 tested run-scope comments and run-scope notify. `discussion.py` also serves `session` scope (`_session_access` `:137`, `_scope_runs` `:315`) and notify has
workspace and session scopes (`notifications.py:249-270`, `_can_see` `:227`); batch 12 could not map the notify scope-preference routes because the fixture lacked the
workspaces schema.
1. Build a SQLite fixture with the real migrations 0040 (workspaces) and 0041 (sessions) (see `test_discussion_support.py` and `test_session4_*`/section1 session tests for what exists).
2. Pin, for session scope: cross-team 404, non-member, removed member (use the real soft-removal like `test_mp_member_removal_live_run.py`), private workspace, mention of a non-member,
   and the notify scope-preference GET/PUT (`/preferences/scopes/{kind}/{id}`) for kinds `workspace` and `session`, with `run` refused as 422 (as found in batch 12).
3. Record which of these are pilot-gated (only `discussion.py:967` and `search.py:898` read `collab.pilot_allowed` for run scope; check session scope).
-> verify: a table scope x scenario x (status, code, rows changed) with `file:line`; pass counts twice; negative controls for at least five tests.

## R4. Cross-team isolation of the PROJECT socket, at bus level (about 40 min, draft tests in section1)
Batch 10's N6 review said project-socket isolation is inferred from "a project has one team owner" and that no test subscribes across teams at bus level
(`eventbus.py:433-451` fan-out is keyed by project id only; `app.py:1188-1198` checks project access at upgrade; `:1332-1335` rechecks).
Using the existing section1 websocket tests as the pattern (`tests/ws_driver.py`, `test_ws_auth.py:195`, `test_audit_export_and_collab_push.py:247`, `test_realtime.py`), draft
`test_mp_ws_project_isolation.py` in `docs/briefs/evidence/mp/` (copy it to the snapshot's `section1/tests/` to run it with the section1 venv):
a. team-A user subscribes to team-B's project: closes with 4404 (and the same code as an unknown project);
b. team-A and team-B sockets open at once; an event published for B's project reaches only B; the A socket stays silent for a full poll interval;
c. a project moved to another team while a socket is open: the next revalidation closes it (use `quick_recheck` as `test_realtime.py:302` does);
d. a run id of team B on a collab socket of a project of team A: 4404;
e. a user in two teams: each socket sees only the events of its own team.
-> verify: pass counts twice; negative controls for at least four (mutate the `team_id` filter in `eventbus.py:616-693`, the project check, the fan-out key).

## R5. Docs against code: the multiplayer runbooks and contracts (about 45 min, review only)
Read, sentence by sentence, `docs/runbooks/pilot.md`, `docs/presence.md`, `docs/discussion.md`, `docs/control.md`, `docs/collaboration-contract.md`, `docs/realtime.md`
and `docs/runbooks/alerting.md` section 7. For every FACTUAL sentence about behaviour (a number, a code, a route, a default, a role, "never", "always") find the code that decides it
and classify: MATCHES (with `file:line`), STALE (the code says something else; quote both), UNVERIFIABLE (no code found). Batch 12 already found two: `pilot.md:14-15`
("the 15 collaboration routes") understates where the gate is called, and the `HARNESS_TRUSTED_PROXY_CIDRS` comments claim an override the orchestrator does not read.
-> verify: a table doc x sentence x class; counts per class stated; every MATCHES row has a `file:line` you printed.
Write to `docs/briefs/evidence/mp/docs-vs-code-2026-11-28.md`. No doc edits.

## R6. Executing approvals and crash recovery (about 35 min, draft tests plus a short table)
Batch 12 pinned that the expiry sweep and scope change both skip `executing` rows, so a row stays `executing` if the process dies between claim and complete.
1. Find every place that writes or reads `executing` (`grep`), including `staging.py`, the apply route (`api.py:1378-1400`), `retention.py:132-140` and any startup sweep.
2. Draft `test_mp_executing_recovery.py`: a row left `executing` for 2 hours (frozen clock): what can the requester, the leader, a third participant and a new leader do (claim, complete ok and not ok, amend,
   decide), does `GET /approvals` still show it as blocking the run (`pending_approval`, `collab.py:1366-1400`), and does the run's engine stay blocked (see
   `test_engine_blocked_by_pending_approval_and_receives_guidance_once`).
3. Table: actor x action x answer, with `file:line`. Open question only: is a recovery path intended?
-> verify: pass counts twice; negative controls for at least three.

# HAND-BACK FORMAT
Same as batch 12: per task status, duration, files, pytest or vitest counts as printed, negative-control evidence (the failing run line and `cmp`), and `Least sure of:`.
Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
