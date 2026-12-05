# hy4 batch 18 hand-back — W2 (routes that remove a leftover)

## Assumptions
Snapshot 9fdf62b5 (section1 imports verified inside it); V3 scratch app with the real identity routers; all asserted actions are real routes, raw SQL only to seed agent rows and read rows back. No production edit; no ruling on whether team removal should close the rows.
Plan: 1. print route lists -> verify: four lists shown; 2. probe seven cells -> verify: 7 passed twice; 3. delete the assert-less grep test -> verify: count 0; 4. five controls -> verify: FAIL + cmp.

## Status / duration
DONE. 2026-11-29 ~11:27–11:41 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_leftover_removal_routes.py` — **7 passed** twice (1.33 s, 1.24 s), snapshot section1 venv.
- `docs/briefs/evidence/mp/leftover-removal-routes-2026-11-29.md`.
- `docs/briefs/evidence/mp/test_mp_leftover_caps_real_app.py` — assert-less `test_grep_for_a_route_that_closes_a_leftover` deleted (now 3 tests (the deleted test had 4 parametrized cases)).

## Counts as printed
Session manager DELETE 204 (row `removed`+`left_at`, active 99→98, roster `accessLost`, one `session.member_removed` with `leaderCleared=false`); second DELETE 204 idempotent. Owner leftover: manager 409 OWNER_CANNOT_LEAVE, self 409, `POST /{sid}/owner` 200 then DELETE 204. Workspace DELETE 204 (row gone), last-owner DELETE 409 LAST_OWNER. Org DELETE 204 (row gone), last-owner DELETE 409 LAST_OWNER. Cap: 99→98→100 active, re-add at 100 → 409 MEMBER_LIMIT_REACHED. Re-seat then session add 201, **same row** reactivated (one row, `active`).

## Negative-control evidence
Five controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. sessions.py `new = "left" if selfie else "removed"` → `new = "active"` → `5 failed, 2 passed` (protects: the DELETE frees the seat).
2. sessions.py OWNER_CANNOT_LEAVE raise → `pass` → `1 failed, 6 passed`.
3. workspaces.py DELETE-member block → `pass` → `1 failed, 6 passed`.
4. orgs.py `UPDATE org_members SET removed_at` block → `pass` → `1 failed, 6 passed`.
5. sessions.py cap guard → `if False:` → `1 failed, 6 passed`.
Exact old/new text is in the evidence doc.

## Least sure of
Owner transfer on the org-linked team is **NEEDS-REVIEWER-RUN**: the scratch app lacks `policy_documents` and the route raised `sqlite3.OperationalError: no such table: policy_documents`. The successful owner-transfer probe used a second team with no org link. Fixture-level team re-seat is substituted for a route-only re-login (NEEDS-REVIEWER-RUN). `leaderCleared=false` is a fixture property, not a collab-table reading.
