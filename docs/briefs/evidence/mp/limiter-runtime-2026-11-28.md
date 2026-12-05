# The deployed per-IP rate limiter, run locally — 2026-11-28 (batch 12 Q4)

Snapshot `0c5a064b`. Draft `test_mp_limiter_runtime.py` (19 tests, `19 passed` twice, 8 negative controls) builds the real orchestrator router with the
limiter installed exactly as `deploy/runners/services.py:462-467`, on SQLite with the real `rate_buckets` migration (`section1/migrations/0011`),
a frozen window clock and a shim that sets the peer address. No docker. **Pins current behaviour. No ruling.**

| Fact | Evidence |
|-|-|
| Budget per template: leader 60, handoff 60, redirect 120 (and the other 60s in `MUTATION_ROUTE_LIMITS`); request N passes, N+1 is `429 RATE_LIMITED` | `delivery.py:207-217`, `ratelimit.py` `_check` (`contracts/src/harness_contracts/ratelimit.py:531-573`); test `test_budget_boundary_is_exact_per_template` |
| `Retry-After` = window length minus seconds elapsed (55 at 5 s into the window); window is a fixed 60 s | same; `current_window` `:284-289` |
| The key is `normalized IP | route TEMPLATE`: one budget across every run id and every user behind one address | `bucket_key` `:404`; tests `..._shared_across_run_ids...`, `..._shared_by_every_user_behind_one_ip` |
| Different addresses do not share a budget; the window rolling over resets the count | tests `test_a_second_address_has_its_own_budget`, `test_window_rollover_resets_the_budget` |
| IPv6 peers in one /64 share one budget | `normalize_client_ip` `:334-361`; test `..._one_64_block...` |
| From a PUBLIC peer, `X-Forwarded-For` is ignored | `effective_client_ip` `:364-401`; test `test_a_public_peer_cannot_steer_its_key_with_x_forwarded_for` |
| From a peer in loopback or RFC1918 space (the DEFAULT trusted ranges, `:312-321`) the rightmost untrusted `X-Forwarded-For` entry becomes the key, so such a client can spend one budget per header value | test `test_a_private_range_peer_can_choose_its_key_with_x_forwarded_for` |
| `HARNESS_TRUSTED_PROXY_CIDRS` is read only by section1 settings (`config.py:32`); the orchestrator install passes no CIDRs and the middleware never reads the variable, so it has no effect here | test `test_trusted_proxy_env_var_has_no_effect_on_the_orchestrator_limiter` |
| `GET /approvals` (the 3 s poll) and `POST /approvals` are not protected: 150 polls and 130 POSTs in one window create no bucket and no 429; participation, presence and discussion paths also have no entry | `delivery.py:203-205` explains the omission; tests `..._polling_...`, `..._posting_approvals_...`, `..._other_multiplayer_families_...` |
| A failing counter store fails OPEN (all requests allowed, warning logged) | `ratelimit.py:563-568`; test `test_a_broken_counter_store_fails_open` |

The orchestrator also publishes port 8004 (`deploy/docker-compose.yml:459`); a client on the same private network can reach it directly, which is the case the
private-range row describes.

## Questions for a person (questions only)
1. Should the orchestrator install pass `trusted_proxy_cidrs` explicitly, so that private-range peers are not all treated as proxies?
2. Is it intended that `POST /approvals` and the participation, presence and discussion writes have no per-IP budget (flood is bounded only by caps in code)?
3. Should the limiter key include the user id for authenticated mutation routes (one noisy user behind a shared NAT consumes the team's budget)?
