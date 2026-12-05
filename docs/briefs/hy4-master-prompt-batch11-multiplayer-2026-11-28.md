# Master prompt for hy4, batch 11: multiplayer isolation and lifecycle follow-ups (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batches 9 and 10: multiplayer BUILD is not authorized (P-D7 deferred).
Reviewer verified batch 10 on 2026-11-28: all new python drafts `86 passed, 8 xfailed` together, N2 vitest `68 passed` (4 new), N5 flag finding
reproduced from source: `api._pilot_gate` guards only the collab routes, while participation, presence and notify never call it.
Reviewer corrections to batch 10 you must carry (found while re-verifying every claim): (a) N1 row 3 labelled the heartbeat
`NOT_PARTICIPANT` gap DELIBERATE, but `docs/presence.md:77` only says "Heartbeats are not audited" and does not say whether refusals
count; treat it as UNKNOWN, leaning deliberate. (b) Several line cites were off by one or two (N1: `presence.md:79` should be `:80`;
N6 claim 5: waker is `app.py:1426`; N6 claim 17: the poll re-read is `collabStream.ts:118-130`, not `:85-93`). Cite exact lines.
(c) N3's runbook says "what I saw here: skipped" although you ran nothing; claim only what you ran.
(d) `collab.pilot_allowed` (`collab.py:83-86`) treats a whitespace-only or comma-only `HARNESS_PILOT_TEAMS` as EMPTY, so it opens
collaboration to every team (fails open). N5 pinned this as a pass; P1 must record it as a fact for the reviewer, with no ruling.
Hand-backs: `docs/briefs/hy4-b11-handback-<id>.md` plus `hy4-b11-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`.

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
SNAP="/private/tmp/hy4-b11/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 0c5a064b | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 0c5a064b      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t 0c5a064b` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b11-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b11-handback-<id>.md` plus `hy4-b11-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Batch 9 and 10 outputs in `docs/briefs/evidence/mp/` (tables, drafts, runbook, realtime review) and hand-backs `hy4-b9-*`, `hy4-b10-*`. Read
the SUMMARY files first; do not redo them. Open reviewer decisions you must NOT settle: audit scope for race refusals, duplicate/case path
normalization, whether participation/presence/notify should honour the pilot flag.

# TASKS, IN THIS ORDER

## P1. Flag-bypass impact map (about 45 min, draft pin tests, no rulings)
Batch 10 found participation, presence and notify ignore `HARNESS_PILOT_TEAMS`. Map the reach, do not judge it.
1. With an allowlist that EXCLUDES team B, drive each participation, presence-settings, presence and notify route as a team-B member on a
   team-B run. Record for each: status, whether rows were written (roster, presence, notification, audit), whether any collab-only
   state is created that the pilot gate was meant to prevent.
2. Same calls on a team-A run as a team-B member (cross-team): must stay 404; confirm and cite the denial test or draft one.
3. Draft `docs/briefs/evidence/mp/test_mp_flag_bypass_pins.py` that PINS current behaviour (named `..._pin`, each docstring states "pins
   current behaviour, not a ruling"). Negative control for at least four.
-> verify: a table of every route x (status, rows written) with the pytest ids; pass count twice.
Write the table to `docs/briefs/evidence/mp/flag-bypass-impact-2026-11-28.md`.

## P2. Approval state machine table and gap tests (about 45 min, draft tests)
Like the lease table from batch 9 M3, for approvals: states (pending, approved, denied, expired, executing, completed, invalidated,
amended) x events (request, amend, decide approve/deny, claim, complete, apply, expire sweep, `_invalidate`, leader change,
participant leave). Cell = next state or refusal code, audit row, existing test id, or `UNTESTED`. Draft SQLite tests for untested
cells in `test_mp_approval_state_gaps.py`; list any live-PG-only cells for the reviewer.
-> verify: pass count; negative controls for at least four; cell count stated and equal to rows in the table.
Write the table to `docs/briefs/evidence/mp/approval-state-table-2026-11-28.md`.

## P3. Digest injectivity and field-boundary tests (about 35 min, draft tests)
`collab.proposal_digest` (`collab.py:95`) is the safety claim. Without installing anything (check if `hypothesis` is already in the venv;
if not, use `random.Random(seed)`), draft `test_mp_digest_properties.py`:
a. different (action, paths, diff, content) tuples never collide over 5000 seeded random tuples, including ones that shuffle text
   across field boundaries (`"a\0b"`, trailing newline moves, a path text appended to diff).
b. path order does not change the digest, duplicates do (state what the code does, pin it).
c. `content` default `""` equals omitting it; unicode normalization forms differ (NFC vs NFD) and say whether the digest differs.
d. the digest changes when any single field changes by one character.
-> verify: pass count; negative control that breaks the field separator or drops `content` from the hash input and fails.

## P4. Erasure and removal effects on multiplayer data (about 45 min, review plus draft tests)
Read `section1/src/harness_identity/erasure.py`, `workspaces.py`, `sessions.py`, migration `0035_run_collaboration.sql` and the section4
retention code. For each multiplayer table (participants, leases, handoffs, approvals, comments, reactions, presence, notifications,
audit rows), say what happens when (a) a member is removed from a team, (b) a user is erased, (c) a run is deleted, (d) retention
purges. Cite `file:line`. Draft SQLite tests for the cases the existing `test_retention*.py` and `test_exports_deletion.py` do not
cover, pinning current behaviour. Open questions only as questions.
-> verify: a table of 9 tables x 4 events; each cell has `file:line` or `NOT FOUND`; pass count for the drafts and negative controls for at least three.
Write to `docs/briefs/evidence/mp/erasure-removal-matrix-2026-11-28.md`.

## P5. Flood and rate-limit behaviour (about 40 min, draft tests)
`docs/presence.md` says heartbeats are not throttled beyond a device cap. M6 listed rate-limit facts. Find every limiter the multiplayer
routes sit behind (`file:line`) and draft `test_mp_rate_limits.py`: N rapid approval requests, N comments, N handoff requests, N
heartbeats from one user and from many devices, N mentions in one comment (`MAX_MENTIONS`-style cap if any), maximum participants.
Pin what happens at the cap (status, code, audit). Anything unbounded is listed as `UNBOUNDED` with the route and the missing cap, never fixed.
-> verify: table route x cap x tested?; pass count; negative controls for at least three.

## P6. Decision-record draft for the three open multiplayer questions (about 30 min, doc only)
Write ONE unsigned draft `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md` in the format of
`2026-11-24-p-d7-multiplayer-build-gate6-DRAFT.md` (Status DRAFT, Context, Options, Consequences of the default, Still missing, blank
Sign-off). Three questions: (1) audit scope for race refusals and heartbeat refusals, (2) duplicate/case-variant path handling,
(3) pilot flag coverage of participation/presence/notify. For each give 2 or 3 options with the evidence from batches 9 to 11 (cite the
evidence files). Do NOT pick an option, do NOT write "recommended", leave Sign-off blank.
-> verify: every evidence cite points at a file that exists (`test -e`; paste the output).

# HAND-BACK FORMAT
Same as batch 10: per task status, duration, files, pytest counts as printed, negative-control evidence (failing run line and `cmp`),
and `Least sure of:`. Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
