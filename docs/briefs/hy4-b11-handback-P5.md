# hy4 batch 11 hand-back — P5 (flood and rate limits)

## Assumptions

Snapshot `0c5a064b`. The per-IP limiter is installed only in the deploy assembly (`deploy/runners/services.py:462-467`); these SQLite fixtures exercise route-level/structural caps and pin the limiter registry itself. No production edit.

Plan: 1. find every limiter -> verify: file:line notes. 2. draft tests -> verify: pass count. 3. three negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-28 22:33–22:35 PKT (~00:02).

## Files written

- `docs/briefs/evidence/mp/test_mp_rate_limits.py`

## Counts as printed

`8 passed, 361 warnings in 1.62s`; post-restore same; second combined run `67 passed, 622 warnings in 4.24s`.

## Route × cap × tested table

| Route | Cap | Tested? |
|-|-|-|
| 9 collab mutation templates (`delivery.py:207-217`) | per-IP per-minute 60 or 120, installed at `services.py:462-467` | registry pinned; runtime limiter NEEDS-REVIEWER-RUN (deploy app) |
| POST /approvals | **UNBOUNDED** at route level — absent from registry (`delivery.py:203-205`, shares polled GET path) | yes — 30 requests all 201 |
| POST /comments | **UNBOUNDED** — no participation in any limiter registry | yes — 20 comments all 201 |
| POST /handoff | structural: one pending handoff (`collab.py:750-751`) | yes — 1×200 then 19×409 HANDOFF_PENDING |
| POST /comments with mentions | MAX_MENTIONS=10 (`discussion.py:38,1094,1105`) | yes — 10→201, 11→422 |
| POST /presence/heartbeat (many devices) | MAX_DEVICES=10 (`presence.py:41,345-360`) | yes — 10×200, 11th 429 TOO_MANY_DEVICES |
| POST /participation/rejoin | maxParticipants=20 default (`participation.py:8,45-63`) | yes — 21st 409 SESSION_FULL |
| participation, presence-settings, discussion, notify routes | **UNBOUNDED** — no entry in `delivery.py:206-217` or `DEFAULT_PROTECTED_ROUTES` (`ratelimit.py:149-158`) | registry pinned; no flood test drafted |

## Negative-control evidence

`delivery.py`, `discussion.py`, `presence.py` backed up with cp; mutations/reverts via edit tool; cmp after each.

1. Add a participation template to `MUTATION_ROUTE_LIMITS`: `FAILED test_limiter_registry_pin` with `assert 10 == 9`; cmp `P5 NC1 cmp: IDENTICAL`.
2. `MAX_MENTIONS` 10→1: `FAILED test_mentions_are_capped_at_ten_pin[at_cap]` with `assert 422 == 201`; cmp `P5 NC2 cmp: IDENTICAL`.
3. `MAX_DEVICES` 10→11: `FAILED test_eleventh_device_is_rate_limited_pin` with `assert (200 == 429)`; cmp `P5 NC3 cmp: IDENTICAL`.

## Least sure of

Whether "UNBOUNDED" should also cover the deployed per-IP middleware's behavior for `/approvals` (path shared with the GET poll); the registry deliberately omits it, but I did not run the deployed app, so the runtime claim is NEEDS-REVIEWER-RUN.
