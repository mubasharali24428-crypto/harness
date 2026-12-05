# hy4 batch 14 hand-back — S4 (notification recipients)

## Assumptions

Snapshot `0c5a064b`; fake notify capture plus a small section1 0046 fixture attempt. Only three `_notify` call sites exist in collab.py (746, 809, 932), verified by grep. No production edit.

Plan: 1. read call sites -> verify: table rows. 2. draft recipient pins -> verify: pass twice. 3. four negative controls -> verify: uniqueness + FAIL.

## Status / duration

DONE. 2026-11-29 08:27–08:31 PKT (~00:04).

## Files written

- `docs/briefs/evidence/mp/test_mp_notify_recipients.py`
- `docs/briefs/evidence/mp/notify-recipients-2026-11-29.md`

## Counts as printed

`7 passed, 100 warnings in 1.31s` first; `7 passed, 100 warnings in 1.32s` second; combined second run `26 passed, 536 warnings in 3.29s`.

Findings: approval.requested → leader (urgent, `approval:{aid}`); handoff offered → recipient; handoff decided → proposer; mentions → valid visible users; **approval decided, approval expired, control requested/granted/revoked and lease expired notify nobody**. Recipients are computed from run data without a team check at the call site; `notify._emit` rejects non-members (`notify.py:265-269`). Real row-level dedupe was not re-exercised (section1 fixture lacked collateral tables); the draft pins dedupe-key determinism/one-offer-one-notification, and the doc says so.

## Negative-control evidence

`collab.py` and `discussion.py` backed up with cp; targets uniqueness-checked (`grep -c`: 1, 1, 1, 1 — the handoff notify call was located via its unique `to_user_id` argument after an earlier dedupe-key mutation proved vacuous) and confirmed FAIL:

1. `_notify` no longer short-circuits None: `FAILED ...test_kind_with_no_recipient_is_never_emitted`; `S4 NC1 cmp: IDENTICAL`.
2. handoff offer recipient changed to `p.userId`: `FAILED ...test_handoff_offer_and_decision_notify_the_other_party`; `S4 NC2 cmp: IDENTICAL`.
3. approval dedupe prefix changed: `FAILED` both approval-request pins; `S4 NC3 cmp: IDENTICAL`.
4. `_notify_mentions` early return inverted: `FAILED ...test_mentions_notify_only_valid_users_and_not_the_author`; `S4 NC4 cmp: IDENTICAL`.

## Least sure of

The "kinds that notify nobody" claim is based on grep of `_notify` call sites and the purge decision functions, not on a runtime sweep of every event kind.
