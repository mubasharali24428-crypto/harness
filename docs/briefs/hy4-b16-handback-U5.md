# hy4 batch 16 hand-back — U5 (docs hygiene and three new docs)

## Assumptions
Snapshot e92fd5a6; read-only. v3b treated as prior work, not proof; v4 rebuilt with a stdlib checker and printed deciding code. No doc edited.
Plan: 1. write checker -> verify: every v3 cited line printed and scored; 2. audit three docs -> verify: 40+ rows each where claims exist; 3. grep compose -> verify: unset variables listed; 4. v4 -> verify: counts equal rows.

## Status / duration
DONE. 2026-11-29 ~10:18–10:21 PKT (~00:03).

## Files
- `docs/briefs/evidence/mp/check_doc_lines.py` (stdlib checker).
- `docs/briefs/evidence/mp/docs-vs-code-v4-2026-11-29.md` (108 corrected v3 rows + 48 control + 52 contract + 40 realtime).

## Counts as printed
Checker: `rows=108 off=36 (33.3%)`; 23 re-located to a line scoring >=0.6, 13 marked `? (was N, not located)`. Deltas printed: -5/-6 (5 each), -2 (4), -1 (3), -3/-4 (2 each), -7 (2), plus larger outliers. Classes unchanged (103 MATCHES, 2 STALE, 3 UNVERIFIABLE = 2.8%). `docs/discussion.md:206` now cites `discussion.py:1090-1100` (CreateBody has no attachment field), not MAX_EXPORT.
New docs: control 48 MATCHES, contract 52 MATCHES, realtime 38 MATCHES + 2 UNVERIFIABLE (5%). Counts equal rows in every section. 224 citation groups / 3531 source lines printed to /private/tmp/hy4-b16/u5-citations.txt; all 138 new-doc rows had their evidence printed, except the two UNVERIFIABLE rows. `grep -rnE` for the three variables in deploy/ printed nothing; orchestrator environment block deploy/docker-compose.yml:420-445 printed.

## Negative-control evidence
Review only; no tests or mutations. The stdlib checker is the mechanical control against line drift; the citation printer is the control against unprinted evidence.

## Least sure of
Carried-over v3 rows citing `test_pilot_flag_rollback.py` were printed in batch 9 and are not present in this snapshot; they were not re-printed and are marked as earlier-batch evidence.
