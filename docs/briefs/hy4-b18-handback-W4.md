# hy4 batch 18 hand-back — W4 (email delivery job with quiet hours)

## Assumptions
Snapshot 9fdf62b5 (section1 imports verified inside it); real deliver_due/run_digests on the 0046 fixture; only the delivery sink is an in-memory double; scoped rows written by SQL as in the reviewer-fixed V2. No production edit; no ruling.
Plan: 1. print signatures + quiet_until call sites -> verify: four lines shown; 2. seven job cells -> verify: 7 passed twice; 3. four controls incl. the "most specific row" mutation -> verify: FAIL + cmp; 4. doc.

## Status / duration
DONE. 2026-11-29 ~11:56–12:10 PKT.

## Files
- `docs/briefs/evidence/mp/test_mp_quiet_hours_delivery_job.py` — **7 passed** twice (0.67 s, 0.69 s), snapshot section1 venv.
- `docs/briefs/evidence/mp/quiet-hours-delivery-job-2026-11-29.md`.

## Counts as printed
`deliver_due(factory, now, *, delivery=None, settings=None, limit=100) -> dict[str,int]` (notifications.py:953) calls quiet_until at :993 using the global row only. `run_digests(factory, now, *, delivery=None, settings=None) -> dict[str,int]` (:1032) calls it at :1062 on the global row queried at :1048-9; no scoped read. Held row: scanned=0 before due, scanned=1/sent=1 at 07:00 (email_state=sent, reason delivered, attempts=1, in-app unread). Switching global quiet on after emit makes the job hold again (held=1, due 07:00). Scoped workspace/session quiet rows are ignored by both jobs. Urgent sends inside the window. Digests: users=0/sent=0 at 23:31; users=1/sent=1 at 08:01, last_digest_at set.

## Negative-control evidence
Four controls, each `grep -cF` = 1 (control 4 counted with Python `str.count`), each seen to FAIL, each restored `cmp IDENTICAL`:
1. notifications.py `glob = next((x for x in prefs if x["scope_kind"] == "global"), None)` → `next((x for x in reversed(prefs) if x["quiet_enabled"]), None)` → W4 `1 failed, 6 passed`, fixed V2 unchanged `15 passed`. This is the reviewer's exact job-side mutation and it fails the test that pins "scoped rows ignored".
2. notify.py global-only selection → most-specific-enabled → fixed V2 `5 failed, 10 passed`, W4 `1 failed, 6 passed`.
3. run_digests quiet check → `if False` → `2 failed, 5 passed`.
4. run_digests global-row query → `scope_kind='workspace'` → `2 failed, 5 passed`.
Exact old/new text in the evidence doc.

## Least sure of
The digest audit row `notification.digest_sent` is written in source (:1110) but not asserted here. No live SMTP was used; `deliver` was an in-memory double. The in-app channel's transition on send was read from `_set_email`, not separately probed beyond the `state=unread` assertion.
