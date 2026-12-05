# hy4 batch 15 hand-back — T2 (docs audit, done properly)

## Assumptions

Snapshot `e92fd5a6`. Read-only review of pilot.md (all), presence.md, discussion.md; headings and purpose prose skipped. Cross-checked `docs-vs-code-2026-11-28.md` and `-v2-2026-11-29.md` before classifying. No doc edited.

Plan: 1. read the three docs top to bottom -> verify: curated factual claims only. 2. print deciding code for each MATCHES -> verify: file:line. 3. check runbook commands/env/ports -> verify: test -e/grep output. 4. classify -> verify: counts equal rows, UNVERIFIABLE ≤10%.

## Status / duration

DONE. 2026-11-29 09:04–09:08 PKT (~00:04).

## Files written

- `docs/briefs/evidence/mp/docs-vs-code-v3-2026-11-29.md`

## Counts as printed

**108 rows**: MATCHES 103, STALE 2, UNVERIFIABLE 3 (2.8%, under the 10% cap). Counts equal table rows. Every MATCHES row has a file:line printed in this or an earlier batch.

Corrections to earlier work: pilot.md:17-18 is MATCHES here (`collab.py:80-86` printed; v2 had marked it UNVERIFIABLE without reading); pilot.md:14-15 and :19 remain STALE (gate is also called in `control.py:1058,1064,1119,1137` and `discussion.py:174`). Runbook verification: `scripts/test-alerts.sh` and `deploy/observability/alerts_test.yml` EXIST; `harness_isolation_violation_total`, `harness-pilot`, `pilot_metrics`, `run.cancel_confirmed`, `HARNESS_PILOT_TEAMS` found by grep; orchestrator port 8004 (`deploy/runners/services.py:469-470`) and UI/alert port 9090 (`deploy/docker-compose.yml:1260`) printed. Three UNVERIFIABLE rows are human-policy/runtime facts (disk-pressure threshold, historical "29 series", "five observations").

No test run and no negative control apply (review only).

## Least sure of

Some MATCHES citations rely on file:lines printed in earlier batches rather than re-printed here; the hand-back and doc name those batches.
