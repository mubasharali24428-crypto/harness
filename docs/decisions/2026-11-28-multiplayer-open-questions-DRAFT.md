# Open multiplayer questions — DRAFT (unsigned)

- **Status:** DRAFT — engineering input, **not an owner decision**. Design-only remains in force; multiplayer BUILD is not authorized (P-D7 deferred).
- **Date:** 2026-11-28 · **§17 register:** `docs/decisions/2026-11-24-owner-register-defaults.md`, heading "P-D7 — multiplayer build go/no-go (Gate 6)" (line 80; register entry unchanged)
- **Evidence:** batches 9–11 outputs under `docs/briefs/evidence/mp/` and their hand-backs in `docs/briefs/`.

## Context

Batches 9–11 produced tests and reviews only. Three questions recur across those outputs. Each is
presented below with options and the evidence; **no option is selected**. A person must decide.

## Question 1 — audit scope for race refusals and heartbeat refusals

What should the audit policy say about (a) `ROLE_CHANGED` refusals in participation and
(b) `NOT_PARTICIPANT` / `PRESENCE_DISABLED` refusals in presence heartbeats?

Evidence: `docs/briefs/evidence/mp/xfail-triage-2026-11-28.md` (5-row triage: heartbeat
documented as unaudited at `docs/presence.md:77`; the two race rows UNKNOWN),
`docs/briefs/evidence/mp/denial-gap-table-2026-11-28.md` (three strict-xfail rows),
`docs/briefs/evidence/mp/test_mp_denial_gaps.py` (the xfail tests),
`docs/briefs/collab-denial-audit-matrix.md` (policy text and its collab-only route table),
`docs/briefs/security-review-collab.md` ("15 collab routes"), and hand-backs
`docs/briefs/hy4-b9-handback-M1.md`, `docs/briefs/hy4-b10-handback-N1.md`.

Options:
1. Extend the policy sentence to participation and presence and require one `authz.denied` row per refusal; the three xfails become actionable work items.
2. Keep the policy scoped to collab and document heartbeat/race refusals as unaudited by design; convert the strict xfails to pins of current behavior.
3. Split the difference: audit race refusals (they indicate contention worth evidence) but keep heartbeat refusals unaudited (high-volume, documented).

## Question 2 — duplicate and case-variant path handling

Should `validate_paths` reject or normalize duplicate paths and case variants?

Evidence: `docs/briefs/evidence/mp/xfail-triage-2026-11-28.md` (symlink case reclassified as
lexical-by-design; duplicates/case variants left UNKNOWN),
`docs/briefs/evidence/mp/test_mp_approval_adversarial.py` (the `dupes_case` strict xfail),
`docs/briefs/evidence/mp/test_mp_digest_properties.py` (paths are sorted for the digest but
duplicates remain distinct), `docs/collaboration-contract.md` (lexical `BAD_PATHS` rules), and
hand-backs `docs/briefs/hy4-b10-handback-N1.md`, `docs/briefs/hy4-b11-handback-P3.md`.

Options:
1. Reject duplicates and case variants at validation time with a stable code, making the digest input canonical.
2. Normalize (dedupe + casefold) before hashing, keeping the original paths for display.
3. Keep current behavior and document that each path string is a distinct digest input, with case-insensitive filesystems left to the sandbox layer.

## Question 3 — pilot flag coverage of participation, presence and notify

Should participation, presence and notify honour `HARNESS_PILOT_TEAMS`?

Evidence: `docs/briefs/evidence/mp/flag-bypass-impact-2026-11-28.md` (route-by-route status and
row deltas with the excluding allowlist),
`docs/briefs/evidence/mp/test_mp_flag_bypass_pins.py` (pins of current behavior),
`docs/briefs/evidence/mp/test_mp_pilot_flag_all_families.py` (5 families × 4 cases; three
xfailed observation cells),
`docs/briefs/evidence/mp/ui-contract-review-2026-11-28.md` (UI states under the pilot flag), and
hand-backs `docs/briefs/hy4-b10-handback-N5.md`, `docs/briefs/hy4-b11-handback-P1.md`.

Added facts (batch 12 Q1, no option chosen; pins in `docs/briefs/evidence/mp/test_mp_flag_failopen_pins.py`):
- Which values open the pilot: `collab.pilot_allowed` (`collab.py:83-86`) treats an unset, empty, whitespace-only or comma-only
  `HARNESS_PILOT_TEAMS` as "no list", which lets every team through. `docs/runbooks/pilot.md:16-17` documents "unset, empty or only commas".
  A mis-cased id (`Team-A`) or a space-separated list (`team-a team-b`) lets NO team through, because ids are compared case-sensitively
  and only commas split.
- Where the flag is set: no file under `deploy/` mentions `HARNESS_PILOT_TEAMS` and the orchestrator service's `environment:` block
  (`deploy/docker-compose.yml:420-445`) lists variables one by one, so the shipped compose file does not pass it on. Whether an operator
  override file sets it is not visible in the repository (question for a person).
- The gate reaches further than the pilot runbook says ("the 15 collaboration routes", `pilot.md:14-15`): `api._pilot_gate` is also called
  from `control.py` (1058, 1064, 1119, 1137), `artifacts.py:179`, `plans.py:194`, `execution.py` (188, 193, 199) and `adapters.py` (72, 107);
  `collab.pilot_allowed` is also read by `discussion.py:967`, `exports.py:269,550` and `search.py:898`.
- Notify routes with real rows (`docs/briefs/evidence/mp/flag-bypass-impact-2026-11-28.md`, second table): read, dismiss, snooze, read-all,
  preference and mute routes change the caller's own rows for ENGINEER, VIEWER and ADMIN alike while the allowlist excludes the team.
  They only ever touch rows of the calling user (`notifications.py:297-304`).
- The earlier `settings_put` row of the impact map was made by a team ADMIN (`evil` in `test_presence_support.py:58`); `put_settings`
  refuses non-admins with 403 (`presence.py:421-422`).

Options:
1. Add `_pilot_gate` to those route families so a team off the allowlist is refused consistently.
2. Keep the flag limited to collab (and discussion, which calls it) and document that roster/presence/inbox controls are not pilot-gated.
3. Add a distinct, separately named flag for the non-collab families so their rollout can be staged independently.

## Consequences of the default

No option is selected here. Until a person decides, the current behavior stands: race/heartbeat
refusals remain as pinned by strict xfails, duplicate/case-variant paths remain distinct digest
inputs, and the pilot flag is honoured only by collab and discussion routes.

## Still missing

- An owner decision on each of the three questions.
- An independent reviewer for B-09 (P-D7 §Still missing).
- Reviewer runs for the live-PG cells listed in `docs/briefs/evidence/mp/live-pg-reviewer-runbook-2026-11-28.md`.

## Sign-off (owner only — leave blank)

- Decision: ______________________________________
- Signature: ____________________________________  Date: ______________
- Independent reviewer / date: _______________________________________
- ACCEPTED record to be created at: `docs/decisions/______________________`
