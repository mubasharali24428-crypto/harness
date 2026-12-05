# Carry-forwards from W2 and W4 — 2026-11-29 (X5)

Snapshot `9fdf62b5`, section1 venv. Draft `test_mp_leftover_digest_followups.py`: **2 passed twice** (0.42 s, 0.38 s). Real routes; no production edit, no ruling.

## (1) Owner transfer on an org-linked team
The V3 scratch app lacked `policy_documents` and `policy_stepup`. This draft builds `org_app` from V3's `app_ctx` and adds both tables (via `policy._md.create_all` and an explicit DDL), deletes the seeded policy documents so no step-up rule applies, and inserts a fresh `policy_stepup` row for the boss token. Then the same W2 cell runs on a team linked to a real org:
1. `POST /sessions/{sid}/owner` boss→eng: **200** (no STEPUP_REQUIRED once the step-up row is fresh).
2. `DELETE /teams/{tid}/members/{eng}`: **204**; the session row is still `owner/removed`.
3. Manager `DELETE /sessions/{sid}/members/{eng}`: **409 OWNER_CANNOT_LEAVE**.
4. `POST /sessions/{sid}/owner` eng→boss: **200**; then the same DELETE: **204**, row `removed`.
This closes W2's NEEDS-REVIEWER-RUN item for the org-linked case, with the caveat that the step-up was satisfied by a direct DB insert into `policy_stepup`, not by the real OTP route.

## (3) Digest audit assertion
`run_digests` at 2030-01-02 08:01 sends 1 digest. The audit row is asserted exactly once:
`{'seq':2, 'actor_member_id':<system id>, 'actor_kind':'system', 'action':'notification.digest_sent', 'target_type':'notification', 'target_id':<notification id>, 'detail':'{"teamId":..., "channel":"email", "count":1, "kinds":["approval"]}', 'chain_pos':None, ...}`.
The row carries the **team** and the count in `detail`; it does **not** carry the user id (the actor is `system`). A second `run_digests` in the same window sends 0 and adds no audit row.

## (2) Re-seat with a new UI token — NOT RUN
The V3 scratch app does not include the auth router. `tests/test_auth_verification.py` has a reusable `otp_app` fixture with `/auth/request-login` and `/auth/verify-otp`, but building a two-member team removal/re-add through those routes was not completed here; no sequential substitute was faked. **NEEDS-REVIEWER-RUN.** The reviewer's two-team `verify-otp` 409-after-consuming-code observation (auth.py:300) is carried, not re-tested.

## Negative controls (snapshot copy, restored byte-identically)
| # | file | old → new | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | sessions.py | `        if current != body.expectedOwnerUserId:` → `        if True:  # MUTATION-X5-1` | 1 | `1 failed, 1 passed` | the owner-transfer route must free the leftover |
| 2 | notifications.py | `                audits.append(("notification.digest_sent", team, user, ids[0], {` → `... "notification.mutated", ...  # MUTATION-X5-2b` | 1 | `1 failed, 1 passed` | the audit row is named `notification.digest_sent` |
| 3 | sessions.py | OWNER_CANNOT_LEAVE raise → `pass  # MUTATION-X5-3` | 1 | `1 failed, 1 passed` | the owner leftover cannot be closed before transfer |
| 4 | notifications.py | `                 " WHERE email_state='digest'"))).all()` → `... 'none' ...  # MUTATION-X5-4b` | 1 | `1 failed, 1 passed` | the digest job reads digest-state rows |
A first partial-string edit for control 2 caused a syntax error and was replaced by the full line; a first control 4 (changing the reason text) was vacuous and was replaced. All restores printed `IDENTICAL` via `cmp`.
