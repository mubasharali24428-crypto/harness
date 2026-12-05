# Retry after a partial apply — 2026-11-29 (V1)

Snapshot `9fdf62b5` (section4 byte-identical to e92fd5a6). Draft `test_mp_partial_apply_retry.py`:
**7 passed** twice. Real `staging.py`, real collab/api routes; only stdlib disk calls raise, one at a
time. Hash legend: `50395184`=a-old, `f30115c0`=b-old, `d9087670`=a-new, `f4fd4c7a`=b-new.

The stuck `executing` row cannot be claimed or applied again (both 409 `NOT_APPROVED`) but the
leader can complete it `ok=false` → `failed` (`collab.py:1207-1229`). `ensure_staged_approvals`
then files a NEW pending row (`collab.py:1497-1566`), which decides and applies cleanly for five of
the six points. The exception is `copymode#2`: file a was fully applied (staged a consumed) before
the injection, but the on-disk manifest is written only at `staging.py:320`, so it still lists a and
`pending_groups()` raises `FileNotFoundError` from `_read_staged` (`staging.py:177,197,213`). No new
approval exists and there is no retry; the target bytes are nevertheless a-new+b-new while baseline b
and the manifest stay stale. A fresh TestClient on the same DB and staging dir sees the executing row
and can complete and retry it (`new_client()` in the draft).

## Table: injection point x step x state

| Injection | Step | target a | target b | baseline a | baseline b | staged a | staged b | manifest | approval rows (state/outcome) | HTTP |
|-|-|-|-|-|-|-|-|-|-|-|
| unlink#2 | injected OSError | a-new | b-old | a-old | b-old | a-new | b-new | a,b |  | none (OSError escapes TestClient) |
| unlink#2 | second claim |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| unlink#2 | second apply |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| unlink#2 | complete ok=false | a-new | b-old | a-old | b-old | a-new | b-new | a,b | executing/None | 200 failed |
| unlink#2 | regenerate |  |  |  |  |  |  |  |  | pending row created |
| unlink#2 | decide new |  |  |  |  |  |  |  |  | 200 |
| unlink#2 | apply new |  |  |  |  |  |  |  |  | 200 |
| unlink#2 | restart read |  |  |  |  |  |  |  |  | 200 (1 approval row) |
| unlink#2 | FINAL | a-new | b-new | a-new | b-new | MISSING | MISSING |  | failed/partial; completed/applied 2 file(s) |  |
| unlink#3 | injected OSError | a-new | b-old | a-new | b-old | a-new | b-new | a,b |  | none (OSError escapes TestClient) |
| unlink#3 | second claim |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| unlink#3 | second apply |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| unlink#3 | complete ok=false | a-new | b-old | a-new | b-old | a-new | b-new | a,b | executing/None | 200 failed |
| unlink#3 | regenerate |  |  |  |  |  |  |  |  | pending row created |
| unlink#3 | decide new |  |  |  |  |  |  |  |  | 200 |
| unlink#3 | apply new |  |  |  |  |  |  |  |  | 200 |
| unlink#3 | restart read |  |  |  |  |  |  |  |  | 200 (1 approval row) |
| unlink#3 | FINAL | a-new | b-new | a-new | b-new | MISSING | MISSING |  | failed/partial; completed/applied 2 file(s) |  |
| mkdir#2 | injected OSError | a-new | b-old | MISSING | b-old | a-new | b-new | a,b |  | none (OSError escapes TestClient) |
| mkdir#2 | second claim |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| mkdir#2 | second apply |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| mkdir#2 | complete ok=false | a-new | b-old | MISSING | b-old | a-new | b-new | a,b | executing/None | 200 failed |
| mkdir#2 | regenerate |  |  |  |  |  |  |  |  | pending row created |
| mkdir#2 | decide new |  |  |  |  |  |  |  |  | 200 |
| mkdir#2 | apply new |  |  |  |  |  |  |  |  | 200 |
| mkdir#2 | restart read |  |  |  |  |  |  |  |  | 200 (1 approval row) |
| mkdir#2 | FINAL | a-new | b-new | a-new | b-new | MISSING | MISSING |  | failed/partial; completed/applied 2 file(s) |  |
| write_bytes#1 | injected OSError | MISSING | b-old | a-old | b-old | a-new | b-new | a,b |  | none (OSError escapes TestClient) |
| write_bytes#1 | second claim |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| write_bytes#1 | second apply |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| write_bytes#1 | complete ok=false | MISSING | b-old | a-old | b-old | a-new | b-new | a,b | executing/None | 200 failed |
| write_bytes#1 | regenerate |  |  |  |  |  |  |  |  | pending row created |
| write_bytes#1 | decide new |  |  |  |  |  |  |  |  | 200 |
| write_bytes#1 | apply new |  |  |  |  |  |  |  |  | 200 |
| write_bytes#1 | restart read |  |  |  |  |  |  |  |  | 200 (1 approval row) |
| write_bytes#1 | FINAL | a-new | b-new | a-new | b-new | MISSING | MISSING |  | failed/partial; completed/applied 2 file(s) |  |
| copymode#2 | injected OSError | a-new | b-new | a-new | b-old | MISSING | b-new | a,b |  | none (OSError escapes TestClient) |
| copymode#2 | second claim |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| copymode#2 | second apply |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| copymode#2 | complete ok=false | a-new | b-new | a-new | b-old | MISSING | b-new | a,b | executing/None | 200 failed |
| copymode#2 | regenerate |  |  |  |  |  |  |  |  | exception |
| copymode#2 | decide new |  |  |  |  |  |  |  |  | n/a |
| copymode#2 | apply new |  |  |  |  |  |  |  |  | n/a |
| copymode#2 | restart read |  |  |  |  |  |  |  |  | 200 (1 approval row) |
| copymode#2 | FINAL | a-new | b-new | a-new | b-old | MISSING | b-new | a,b | failed/partial |  |
| copy2#1 | injected OSError | a-new | b-old | MISSING | b-old | a-new | b-new | a,b |  | none (OSError escapes TestClient) |
| copy2#1 | second claim |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| copy2#1 | second apply |  |  |  |  |  |  |  |  | 409 NOT_APPROVED |
| copy2#1 | complete ok=false | a-new | b-old | MISSING | b-old | a-new | b-new | a,b | executing/None | 200 failed |
| copy2#1 | regenerate |  |  |  |  |  |  |  |  | pending row created |
| copy2#1 | decide new |  |  |  |  |  |  |  |  | 200 |
| copy2#1 | apply new |  |  |  |  |  |  |  |  | 200 |
| copy2#1 | restart read |  |  |  |  |  |  |  |  | 200 (1 approval row) |
| copy2#1 | FINAL | a-new | b-new | a-new | b-new | MISSING | MISSING |  | failed/partial; completed/applied 2 file(s) |  |

Rows where the FINAL target is not a-new+b-new: none of the six — five clean retries end with
a-new+b-new and empty staged/manifest; `copymode#2` also ends a-new+b-new but with a stale baseline b
(b-old), a missing staged a and a stale manifest (a,b), so it is a **mix**, not a clean retry.

## Open question only

Should a retry be possible without a human `complete(ok=false)`, e.g. should the next
`ensure_staged_approvals` call invalidate a stuck `executing` row? No ruling here.
