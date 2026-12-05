# Master prompt for hy4, batch 10: multiplayer follow-ups from batch 9 (tests and review only, no production change)

Copy everything below the line into hy4 as its first message. Same scope rule as batch 9: multiplayer BUILD is not authorized (P-D7 deferred).
Reviewer verified batch 9 on 2026-11-28 (54 passed, 5 xfailed reproduced; own negative control on `validate_paths` failed as expected).
Corrections you must carry: (a) `validate_paths` is lexical, so "symlink segment" cannot be detected there and is NOT a defect; only
duplicates and case variants are an open design question. (b) The three audit-gap xfails are real findings to follow up.
Hand-backs: `docs/briefs/hy4-b10-handback-<id>.md` plus `hy4-b10-handback-SUMMARY.md`. Drafts go in `docs/briefs/evidence/mp/`.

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
SNAP="/private/tmp/hy4-b10/snap"
mkdir -p "$SNAP" && git -C "$REPO" archive 0c5a064b | tar -x -C "$SNAP"
git -C "$REPO" log --oneline -1 0c5a064b      # save this line in your hand-back
PY4="$REPO/section4/.venv/bin/python"; PY1="$REPO/section1/.venv/bin/python"
PP4="$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src"
PP1="$SNAP/contracts/src:$SNAP/section1/src"
```

If `git -C "$REPO" cat-file -t 0c5a064b` does not print `commit`, write `BLOCKED: pinned commit missing` and stop.
Run tests from the snapshot with a private basetemp:

```
cd "$SNAP/section4" && PYTHONPATH="$PP4" "$PY4" -m pytest tests/unit/<file>.py -q -p no:cacheprovider --basetemp="$(mktemp -d /private/tmp/hy4-b10-tmp.XXXX)"
```

Before trusting any result, run `PYTHONPATH="$PP4" "$PY4" -c "import harness_orchestrator; print(harness_orchestrator.__file__)"` and
confirm the path starts with `$SNAP`. If not, write `BLOCKED: import path` and stop.

New test files go in the MAIN checkout only under `docs/briefs/evidence/mp/` (as `test_*.py` drafts), never in `section*/tests/`.
To run a draft, `cp` it into the snapshot's `section4/tests/unit/` first. The reviewer decides what moves into the real tests tree.
Hand-backs: `docs/briefs/hy4-b10-handback-<id>.md` plus `hy4-b10-handback-SUMMARY.md`, same table format as batch 8.

# WHAT EXISTS

Batch 9 outputs in `docs/briefs/evidence/mp/`: `denial-gap-table`, `lease-transition-table` (7 live-PG-only cells),
`ui-contract-review` (12 UI calls, 7 states, 4 uncovered), `threat-model-inputs` (7 open questions), and the four `test_mp_*.py`
drafts. Read the hand-backs `hy4-b9-handback-M*.md` first; do not redo them.

# TASKS, IN THIS ORDER

## N1. Triage the five xfails (about 40 min, read and classify)
1. For each of the 5 strict xfails, read the code at the cited `file:line` and the commit history (`git log -L` or `git blame`, read only)
   to say whether the missing behaviour looks deliberate (comment, doc, decision record) or accidental.
2. For the three missing-audit-row findings, compare with the stated policy in `collab-denial-audit-matrix.md` ("every refused collaboration
   request by an authenticated principal writes exactly one audit row") and say whether the policy text covers participation and presence.
3. Table: xfail id, code location, deliberate/accidental/UNKNOWN with the evidence, what a person must decide. No fixes, no rulings.
   -> verify: 5 rows; every evidence cell has a `file:line` or a commit hash you opened.
Write to `docs/briefs/evidence/mp/xfail-triage-2026-11-28.md`.

## N2. Cover the four uncovered UI states (about 45 min, draft vitest tests)
From `ui-contract-review-2026-11-28.md`, take the 4 uncovered states of `sharedRunPanel.tsx`. Draft tests in
`docs/briefs/evidence/mp/collab.gaps.test.tsx`, copied next to `collab.test.tsx` in the snapshot to run (use the main checkout's
`section7/node_modules`, install nothing; if absent, `NEEDS-REVIEWER-RUN`). Follow the mocking pattern of `collab.test.tsx`.
Negative control: mutate `sharedRunPanel.tsx` or `collabApi.ts` in the snapshot copy so each test fails, then restore and `cmp`.
-> verify: pass count, run twice, negative control for every test.

## N3. Reviewer runbook for the live-PG cells (about 30 min, doc only)
Write the exact, copy-pasteable commands a reviewer runs to execute the 7 live-PG-only lease cells and the existing
`test_collab_race_codes_live_pg.py` and `test_collab_chaos_live_pg.py` against a throwaway Postgres. Read how those files get their
DSN and skip conditions (`file:line`). Say what to expect on pass and on skip, and what must NEVER be pointed at (the live compose
database, any `WALG`/`deploy/.env` prefix; see PROJECT-STATE). You run nothing and touch no docker.
-> verify: each env var you name appears at a `file:line` you cite.
Write to `docs/briefs/evidence/mp/live-pg-reviewer-runbook-2026-11-28.md`.

## N4. Discussion and mentions: leakage and moderation tests (about 45 min, draft tests)
M6 listed where mentions reveal a user's existence. In `discussion.py`, draft tests in `docs/briefs/evidence/mp/test_mp_discussion_edges.py` for:
a. mention of a user in another team, of a viewer without access to the scope, of a deleted/removed member: what does the response
   and the notification reveal? (assert the current behaviour and name it in the test; do not decide it is right).
b. tombstone then edit, tombstone then react, tombstone then promote.
c. moderation by non-moderator, moderation of own comment, double moderation.
d. retention `purge_expired` on the cutoff boundary and with `batch` smaller than the row count.
e. `search` with `%`, `_`, quotes and a 10k-character query (see `_like`).
-> verify: pass count; negative controls for at least four; anything surprising as `xfail(strict=True)`.

## N5. Pilot allowlist on every multiplayer route family (about 40 min, draft tests)
`HARNESS_PILOT_TEAMS` unset or empty opens collaboration to every team. Using `test_pilot_flag_rollback.py` as the pattern, draft
tests in `docs/briefs/evidence/mp/test_mp_pilot_flag_all_families.py` that, for one representative route of each family (collab,
participation, presence, discussion, notify), check four cases: team on the allowlist, team off it, allowlist unset, allowlist set
to whitespace or a trailing comma. Record which families honour the flag and which ignore it.
-> verify: 5 families x 4 cases table with pass/xfail per cell; negative control on `pilot_allowed`.

## N6. Realtime push and event bus review (about 40 min, review only)
Multiplayer depends on the push socket and `section1/src/harness_identity/eventbus.py` and `realtime_metrics.py`. Review, with
`file:line` for every claim: how a client subscribes and what authorizes the subscription; whether a subscriber of team A can ever
receive an event of team B; event ordering and the reconnect/resume story; what the 20 s UI safety poll covers when the socket drops;
what happens to a subscription when a member is removed. List the existing tests for each and the missing ones.
-> verify: every claim has a `file:line` you opened; state the count. Open questions as questions only.
Write to `docs/briefs/evidence/mp/realtime-review-2026-11-28.md`.

# HAND-BACK FORMAT
Same as batch 9: per task status, duration, files, pytest/vitest counts as printed, negative-control evidence (failing run line and
`cmp`), and `Least sure of:`. Never claim a result you did not run; use `NEEDS-REVIEWER-RUN` for anything needing Postgres, Docker or a browser.
