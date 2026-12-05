# hy4 batch 11 hand-back — P6 (decision-record draft)

## Assumptions

Snapshot `0c5a064b`. Document only. The draft follows the format of `docs/decisions/2026-11-24-p-d7-multiplayer-build-gate6-DRAFT.md`; it is unsigned, picks no option, writes no "recommended", and leaves Sign-off blank. No test run and no negative control apply.

Plan: 1. read the reference format -> verify: sections match. 2. write three questions with 2–3 options each -> verify: no selection. 3. verify evidence paths -> verify: `test -e` output pasted below.

## Status / duration

DONE. 2026-11-28 22:35–22:37 PKT (~00:02).

## Files written

- `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`

## Verification (`test -e` for every cited evidence file, output pasted)

```
OK docs/briefs/evidence/mp/xfail-triage-2026-11-28.md
OK docs/briefs/evidence/mp/denial-gap-table-2026-11-28.md
OK docs/briefs/evidence/mp/test_mp_denial_gaps.py
OK docs/briefs/evidence/mp/test_mp_approval_adversarial.py
OK docs/briefs/evidence/mp/flag-bypass-impact-2026-11-28.md
OK docs/briefs/evidence/mp/test_mp_flag_bypass_pins.py
OK docs/briefs/evidence/mp/test_mp_pilot_flag_all_families.py
OK docs/briefs/evidence/mp/test_mp_digest_properties.py
OK docs/briefs/evidence/mp/ui-contract-review-2026-11-28.md
OK docs/briefs/evidence/mp/live-pg-reviewer-runbook-2026-11-28.md
OK docs/briefs/collab-denial-audit-matrix.md
OK docs/briefs/security-review-collab.md
OK docs/collaboration-contract.md
OK docs/briefs/hy4-b9-handback-M1.md
OK docs/briefs/hy4-b10-handback-N1.md
OK docs/briefs/hy4-b10-handback-N5.md
OK docs/briefs/hy4-b11-handback-P1.md
OK docs/briefs/hy4-b11-handback-P3.md
```

## Result

Three questions, each with three options: (1) audit scope for race/heartbeat refusals, (2) duplicate/case-variant path handling, (3) pilot flag coverage of participation/presence/notify. No option is selected; "Consequences of the default" describes only the behavior pinned by the drafts. Still missing names owner decisions, an independent reviewer for B-09, and the live-PG reviewer runs.

## Least sure of

Whether the register anchor `#p-d7` in the new draft is the right cross-reference; I copied it from the reference draft without checking that the register file still contains that anchor.
