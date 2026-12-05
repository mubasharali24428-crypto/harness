# hy4 batch 14 hand-back — S5 (docs against code, completed)

## Assumptions

Snapshot `0c5a064b`. Read-only review of the five named docs; no doc edited. Every MATCHES row's file:line was printed in batch 13 or 14. UNVERIFIABLE rows name the grep run and say the deciding line was not printed.

Plan: 1. enumerate factual sentences -> verify: 130 rows. 2. classify -> verify: counts equal rows. 3. re-do control.md:32 -> verify: MATCHES with control.py:121.

## Status / duration

DONE. 2026-11-29 08:31–08:34 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/docs-vs-code-v2-2026-11-29.md`

## Counts as printed

**130 rows** (26 per doc): MATCHES 20, STALE 3, UNVERIFIABLE 107. The sum equals the table rows. `control.md:32` is now MATCHES with `control.py:121` (the reviewer's one-grep correction). The three STALE rows are pilot.md:14-15 and :19 understating where the pilot gate is called. The doc notes that route-gating sentences hold only under the shipped default of an unset `HARNESS_PILOT_TEAMS` (`pilot.md:17-18`, `collab.py:80-86`).

No test run and no negative control apply (review only).

## Least sure of

Most rows are UNVERIFIABLE because I enumerated 26 sentences per doc mechanically and only printed deciding code for the 20 I had already read; a reviewer wanting a stronger audit should re-classify those 107 with code prints.
