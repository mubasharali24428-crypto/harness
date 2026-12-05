# Part 55: dashboard imported into Grafana and looked at (2026-11-29)

**State before:** `partial`. **After:** `verified` (directive map below, strict bar). Named limit: "dashboard not imported into Grafana and looked at" (no Grafana image; pulling one not authorised).
**Owner authorisation (2026-11-29, in chat):** use the `grafana/grafana:11.3.0` image already on this Mac, localhost only, throwaway container. Nothing was pulled.

## Directive map (55.001-010), re-audited 2026-11-29

The only earlier map (`evidence/s9/directive-map-and-verification-plan.md`, 2026-10-19) was an initial mapping with every
directive Partial. Re-audited against the current tree:

| # | Directive | Result | Evidence (dated run) |
|---|---|---|---|
| 001 | Correlate requests, sessions, runs, events, agent tasks with safe identifiers | Implemented | Request ids minted/echoed and logged on crash (`test_request_id_echoed_and_minted`, `test_request_id_header_present_on_404_and_logged_on_crash`); access log carries an anonymised user (`test_access_log_single_json_line_with_anonymized_user`); events carry `runId` and `seq`; `GET /sessions?runId=` links a run to its session (row 40); subtasks carry their parent run (`test_agent_tree*.py`). All in the 2026-11-29 suites (section1 1307 passed, section4 2465 passed) |
| 002 | Structured logs, metrics and traces without sensitive payloads | Implemented | JSON logs and secret scrubbing (`test_access_log_single_json_line...`, `test_scrub_drops_secret_shaped_keys`, 2026-11-29); metrics scraped live (7 targets up, 2026-11-29); traces: `packages/telemetry` exports frozen events as OpenTelemetry spans with W3C `traceparent`, scrubbed text at ingest, 31 tests passed 2026-11-21 (`evidence/quality/q0/junit/packages-telemetry.xml`). Limit: span export is not wired into the running backends; it runs over event-store rows |
| 003 | Dashboards for availability, latency, approvals, failures, cancellations | Implemented | This file: imported into Grafana 11.3.0 and looked at, two defects fixed, all six panels live |
| 004 | Alert on stalled runs, repeated failures, event lag, unsafe lifecycle states | Implemented | `scripts/test-alerts.sh` 2026-11-29: 19 rules, promtool unit tests SUCCESS; live email delivery `evidence/s11/alert-delivery.md`; WAL alert fired live `evidence/s12/part28-55.md` |
| 005 | Scoped support diagnostics that respect tenant boundaries | Implemented 2026-11-29 | `docs/runbooks/support.md` section 1: diagnostics only through team-scoped routes (run read with no-oracle 404, audit pack with no team parameter, request-id log lookup, audited emergency access). Invariant: `section4/tests/unit/test_support_runbook.py` (the run read exposes no user-content field; every cited test exists) |
| 006 | User-visible explanations for common errors and blocked actions | Implemented | `evidence/s11/ui-plain-language.md` (all 26 documented codes); `plainErrors.test.ts` 4 passed fresh 2026-11-29 |
| 007 | Reproducible incident evidence without excess private content | Implemented 2026-11-29 | `incident-response.md` section 5 (what to capture) + `support.md` section 2 (ids over content, scrub before sharing, delete raw copies at closure keeping ids and hashes, holds respected); quarterly tabletop `evidence/security/tabletop-2026-11-21.md`. Pinned by `test_support_runbook.py` |
| 008 | Runbooks for recovery, outage, stuck runs | Implemented | `ops.md` (stuck `QUEUED` run), `degraded-mode.md`, `backup-and-pitr.md` (PITR drilled 2026-10-21), `incident-response.md`, `w17-reliability.md` with drills in `evidence/w17/` |
| 009 | Track support issues to product gaps and update acceptance criteria | Implemented 2026-11-29 | `support.md` section 3: each issue is filed against a matrix row; a new gap gets a failing or `xfail` acceptance test before the fix; `pilot.md` section 6 points there. Pinned by `test_support_runbook.py` |
| 010 | Review cost, performance and incident trends before broad rollout | Implemented 2026-11-29 | `support.md` section 4: a cost / performance / incident trend review with hold conditions before every stage widening, on top of the `pilot.md` 5a gate. Pinned by `test_support_runbook.py` |

Every directive is implemented with a dated run, so the strict bar holds. Nothing was relabelled: each "Implemented" cites
the code, test or runbook that does it. Process directives (007, 009, 010) are procedures, proven by the pinned runbook and
not by a live incident.

## Commands (working directory: repo root unless stated)

```
docker run -d --rm --name s13-grafana -p 127.0.0.1:3999:3000 \
  -e GF_AUTH_ANONYMOUS_ENABLED=true -e GF_AUTH_ANONYMOUS_ORG_ROLE=Admin -e GF_AUTH_DISABLE_LOGIN_FORM=true \
  -e GF_ANALYTICS_REPORTING_ENABLED=false -e GF_ANALYTICS_CHECK_FOR_UPDATES=false -e GF_PLUGINS_PREINSTALL_DISABLED=true \
  grafana/grafana:11.3.0
curl -s http://127.0.0.1:3999/api/health            # {"database":"ok","version":"11.3.0",...}
docker exec s13-grafana wget -qO- http://host.docker.internal:9090/-/ready   # Prometheus Server is Ready.
curl -X POST http://127.0.0.1:3999/api/datasources ... '{"type":"prometheus","url":"http://host.docker.internal:9090","isDefault":true,...}'
curl -X POST http://127.0.0.1:3999/api/dashboards/import -d '{"dashboard": <harness-overview.json>, "overwrite": true, "inputs": []}'
# -> {"title":"Harness Operations Overview","imported":true,"importedUrl":"/d/harness-ops-overview/..."}
```

Prometheus was the RC stack's (`harness-rc-prometheus-1`, 127.0.0.1:9090); `up{job="harness-backends"}` = 1 on all seven targets.
The dashboard was opened in the in-app browser at `/d/harness-ops-overview/...?kiosk`, last 6 hours.

## What looking at it found (two defects, both fixed)

1. **Every panel failed: "Data source not found".** Screenshot: `part55-before-fix.jpg`. Grafana's own query API confirmed it:
   `POST /api/ds/query` with `uid: "${DS_PROMETHEUS}"` -> `404 {"message":"Data source not found"}`. Cause: every panel uses
   `${DS_PROMETHEUS}`, but the JSON declared neither `__inputs` nor a template variable (`templating.list` was `[]`).
   `harness-cost-latency.json` had the same defect. Fix: both files now declare
   `{"name": "DS_PROMETHEUS", "type": "datasource", "query": "prometheus"}`, which binds to the default Prometheus data source.
2. **"HTTP 5xx ratio" read "No data" on a healthy stack.** The RC counter has no 5xx series at all
   (`count by (status) (http_requests_total{job="harness-backends"})` -> 5 status series, none 5xx), so the numerator was empty and
   the ratio empty: indistinguishable from a broken metric. Fix: numerator is now
   `(sum by (instance) (rate(...status=~"5.."...)) or 0 * sum by (instance) (rate(...)))`. Queried live: 7 series, all `0`.

## After the fix (re-imported, looked at again)

`part55-overview-live.jpg`: all six panels render live series: scrape health `1`; 5xx ratio 0% for 7 instances; p95 latency per instance
(9-78 ms at the hovered point, spikes to ~250 ms); run backlog 0; event lag and stale claims; approvals/cancellations/safety (15m) at 0.
`part55-cost-latency-live.jpg` (second dashboard, same fix): spend vs cap, spend by model, metered calls and average cost render;
"Budget utilisation" and "Model latency p50/p95" read "No data" because the RC stack exports no `harness_team_budget_usd`
(absent = unlimited, per `docs/runbooks/cost-latency-dashboard.md`) and no `harness_model_latency_*` series (both queried: 0 series).
That is the stack's data, not a dashboard defect.

Observation, not fixed here: the RC stack's `harness_event_bus_lag_seconds` read 199964 s (~2.3 days); the panel shows it faithfully.

## Invariant test

`section1/tests/test_deploy_observability.py::test_every_dashboard_declares_the_variables_its_panels_use`: every `${VAR}` used in any
dashboard under `deploy/observability/dashboards/` must be declared (template variable or `__inputs`), `DS_PROMETHEUS` must be a
`prometheus` data-source variable, and the 5xx ratio must keep its zero fallback.

```
cd section1 && .venv/bin/python -m pytest tests/test_deploy_observability.py -q
29 passed, 20 warnings in 1.24s
```

Fails if the behaviour breaks: with the two dashboard files stashed back to the old JSON
(`git stash push -- deploy/observability/dashboards`) the test fails with
`AssertionError: harness-cost-latency.json uses undeclared ['DS_PROMETHEUS']`.

## Cleanup

`docker rm -f s13-grafana`; `docker ps -a --filter name=s13-grafana` -> 0 rows. No volume was created. No live stack was touched.

## Residual limits

- The repository still does not deploy or provision Grafana; import is a manual operator step (documented).
- One machine, the RC stack's live data; the check was visual plus Grafana's query API, not an automated render test.
- The 5xx ratio and scrape status are not a complete request-based availability SLI (unchanged).

## Docs updated

`docs/runbooks/slo-and-capacity.md` (dashboard paragraph), `docs/runbooks/cost-latency-dashboard.md` (import note).
Matrix row: `docs/briefs/capability-matrix.md` row 55. Also added: `docs/runbooks/support.md`, links from `pilot.md` and `incident-response.md`.

## NEEDS-OWNER / NEEDS-REVIEWER-RUN

None. The processes in `support.md` have not yet been exercised on a real support case (no real users).
