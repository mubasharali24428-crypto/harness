Assumptions: all execution happened in a private snapshot at PIN `9fdf62b5`; MAIN-checkout writes are limited to three files under `docs/briefs/`; control mutations were made with the edit tool on snapshot copies only and restored byte-for-byte.

# hy4-b20 handback — Y4

Plan:
1. snapshot PIN + probe twice -> verify: three printed lines and 1 passed twice
2. reseat + two-team tests twice -> verify: cells print and 3 passed twice
3. controls (i)-(iii) -> verify: count=1, FAIL, cmp identical after restore
4. docs + guard -> verify: Assumptions present, guard grep empty

## Status

DONE (findings only; no rulings, no production edits). Probe and new evidence test are green; all three negative controls failed when required and were restored. One earlier vacuous probe attempt and two vacuous control-(iii) attempts were found, reported, and replaced.

## Duration

Approximately 8 minutes wall clock (snapshot created 2026-11-29 18:15:17 PKT; final check 18:23:12 PKT). pytest-reported durations are listed below.

## Files written (MAIN checkout only)

- `docs/briefs/evidence/mp/test_mp_otp_reseat.py` — 3 tests; assertions in every test; no docstrings beyond none at all.
- `docs/briefs/evidence/mp/otp-reseat-and-two-team-2026-11-29.md` — Assumptions, plan, environments, full printed statuses/bodies, controls, NEEDS-REVIEWER-RUN.
- `docs/briefs/hy4-b20-handback-Y4.md` — this file.

No writes to `section*/src`, `section*/tests`, `contracts`, or `deploy` in MAIN. No git writes, docker, postgres, browser, deploys, secret reads, or process signalling.

## Counts as printed

Probe alone, copied to `$SNAP/section1/tests/`, `-q -s -p no:cacheprovider`:
- first run: `1 passed in 0.27s`
- second run: `1 passed in 0.27s`

New reseat file alone:
- first run: `3 passed in 0.95s`
- second run: `3 passed in 0.73s`

Final combined clean run (probe + reseat file), after every control restore:
- first run: `4 passed in 0.93s`
- second run: `4 passed in 0.93s`

## Exact printed statuses

Probe (identical both runs):
- `verify-otp multi-team -> 409 {"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"},"detail":{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"}}}`
- `same code again -> 401 {"error":{"code":"INVALID_CODE","message":"no active code"},"detail":{"error":{"code":"INVALID_CODE","message":"no active code"}}}`
- `legacy /auth/login -> 403 {"error":{"code":"OWNERSHIP_REQUIRED","message":"prove inbox ownership via /auth/request-login + /auth/verify-otp"},"det`

Re-seat cells (run 1 / run 2, only random ids differ):
- `tok1=<8 chars>` — `UWR5yDcP` / `1sBp3B8J`
- (a) token1 `GET /api/v1/me` -> `401` / `401`
- (b) token2 `GET /api/v1/me` -> `200`, same userId as token 1 (`same_as_token1=True`) both runs
- (c) re-add same session with token2 -> `200` `changed:false`; old row id = returned row id, `state=active` both runs (no new row)
- (d) session roster -> `total=2 target_entries=1` both runs
- supporting: invite add-back `200 alreadyMember:false`; both team DELETEs `204`; session add `201`; single-team login `200`

Two-team attempts (both runs): fresh OTP `409`, replay `401`, legacy with teamId `403`, OTP again `409`, legacy without teamId `403`, SSO start `404 SSO_NOT_CONFIGURED`, SSO complete `400 SSO_STATE_INVALID`, pre-existing token `GET /me` `200` (context only, not a new token). No route produced a new token.

409 body: `{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"},"detail":{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"}}}` — no teams named; `grep` confirms `auth.py:78`.

## Negative-control evidence

- (i) protects "409 consumes the code -> replay 401". `auth.py` old text `    return await login_or_register(session, email)` (grep -cF = 1) replaced with a try/except that resets `consumed_at=None` on 409. Result: replay `409`, `FAILED ...test_mp_two_team_token_attempts`, `1 failed in 0.50s`, `assert 409 == 401`. Restored: `CMP_IDENTICAL=YES`. First attempt against the probe was vacuous (`1 passed`) and was replaced.
- (ii) protects cell (a). `teams_api.py` old block (session DELETE + `soft_remove_seats`, count = 1) replaced with a no-op comment. Result: `(a) ... -> 200`, `FAILED ...test_mp_otp_reseat_route_only`, `1 failed in 0.59s`, `assert 200 == 401`. Restored: `CMP_IDENTICAL=YES`.
- (iii) protects single-team login 200. `auth.py` old text `    token = secrets.token_urlsafe(32)` (count = 1) prefixed with a 401 raise. Result: `single-team verify-otp -> 401`, `FAILED ...test_mp_single_team_login_still_200`, `1 failed in 0.40s`, `assert 401 == 200`. Restored: `CMP_IDENTICAL=YES`. Two earlier variants (changing `elif len(memberships) > 1` to `>= 1`, then replacing the whole `if/elif`) were vacuous (`1 passed`) and replaced; both restored with `cmp`.
- Post-control checks: `AUTH_RESTORED=YES`, `TEAMS_RESTORED=YES`.

## Least sure of

- Whether the SQLite-only results hold on PostgreSQL: `get_principal` does not filter `removed_at`, and seat removal nulls `user_id`; on Postgres the audit FK / triggers could change the delete path. Needs reviewer run.
- Whether the intended add-back semantics are `alreadyMember:false` (fresh seat) or reactivation; this evidence reports only what the routes did.
- The sequence had to redeem the add-back invite with token 1 before revoking it, because redeem requires a bearer token; reviewer may want a different ordering on a fuller fixture.
- SSO attempts prove only that the scratch app has no configured IdP (404/400), not that a configured SSO login could or could not mint a token for a two-team user.

## Final guard

`
git -C "$REPO" status --porcelain | grep -E '/src/|section[0-9]+/tests/'
` returned empty (no output).
