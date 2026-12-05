# hy4 batch 19 hand-back — X5 (carry-forwards from W2 and W4)

## Assumptions
Snapshot 9fdf62b5 (section1 imports verified inside it); V3 app extended in a snapshot fixture with policy tables; real routes; no production edit, no ruling.
Plan: 1. org-linked owner transfer -> verify: 2 passed twice; 2. OTP re-seat probe -> verify: reported; 3. digest audit assertion -> verify: passed; 4. four controls -> verify: FAIL + cmp; 5. doc.

## Status / duration
DONE for cells 1 and 3; cell 2 NEEDS-REVIEWER-RUN. 2026-11-29 ~17:05–17:25 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_leftover_digest_followups.py` — **2 passed** twice (0.42 s, 0.38 s), snapshot section1 venv.
- `docs/briefs/evidence/mp/leftover-and-digest-followups-2026-11-29.md`.

## Counts as printed
Org-linked team (policy_documents + policy_stepup present, fresh step-up for boss): transfer boss→eng 200, team removal 204, manager DELETE 409 OWNER_CANNOT_LEAVE, transfer back 200, DELETE 204, row `removed`. Digest: `users=1, sent=1`, exactly one `notification.digest_sent` audit row with team and `count=1` in detail; a second run writes none. The row has no user id (actor is `system`).

## Negative-control evidence
Four controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. sessions.py stale-owner check → `if True:` → `1 failed, 1 passed` (protects: owner transfer must free the leftover).
2. notifications.py audit action → `notification.mutated` → `1 failed, 1 passed` (protects: audit row name).
3. sessions.py OWNER_CANNOT_LEAVE raise → `pass` → `1 failed, 1 passed`.
4. notifications.py digest-state query → `'none'` → `1 failed, 1 passed`.
Exact old/new text in the evidence doc. One malformed and one vacuous first attempt were reported and replaced.

## Least sure of
The org-linked step-up was satisfied by a direct `policy_stepup` insert, not by the OTP route. OTP re-seat with a new token is NEEDS-REVIEWER-RUN. The digest audit row carries team and count but no user id; no live SMTP.
