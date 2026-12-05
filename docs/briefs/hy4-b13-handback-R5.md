# hy4 batch 13 hand-back — R5 (docs against code)

## Assumptions

Snapshot `0c5a064b`. Read-only review; no doc edited. Every MATCHES row's file:line was printed with `sed`/`grep` before writing (batch 12 lesson c). No test run and no negative control apply.

Plan: 1. read 7 docs -> verify: factual sentences listed. 2. find deciding code -> verify: printed lines. 3. classify -> verify: counts match table rows.

## Status / duration

DONE. 2026-11-29 00:43–00:50 PKT (~00:07).

## Files written

- `docs/briefs/evidence/mp/docs-vs-code-2026-11-28.md`

## Result

33 sentences: **MATCHES 27, STALE 2, UNVERIFIABLE 4** (counts recomputed from the table with `grep -c`). The two STALE rows are the batch 12 findings (pilot.md:14-15 and :19 understating where the gate is called); both quote doc and code. UNVERIFIABLE rows are alertmanager template/runtime claims not decidable without Docker and files I did not open.

## Least sure of

Some "never"/"always" sentences were abbreviated in the table; a reviewer wanting a line-by-line audit may need the full sentence text from the docs rather than my abbreviation.
