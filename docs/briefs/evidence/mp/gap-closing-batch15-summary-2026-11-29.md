# Batch 15 gaps, closed — summary — 2026-11-29

Run by the reviewer (not HY4) in a snapshot of `e92fd5a6`; nothing in `section1`, `section4` or `section7` of the main checkout was changed. Every draft is under `docs/briefs/evidence/mp/`.

| Gap found while verifying batch 15 | Closed by | Result |
|-|-|-|
| T3: urgent vs mute and in-app `off` untested (two surviving mutations) | `test_mp_notify_urgent_mute.py` (19 tests) + `notify-urgent-mute-2026-11-29.md` | 9 controls fail as they should; urgent bypasses a mute, but NOT the in-app `off` |
| T1: `apply_group` not atomic, action-mismatch guard untested, failed-apply regeneration unanswered | `test_mp_apply_failure_injection.py` (33 tests incl. 12 added by another writer and 1 added by the reviewer) + `apply-failure-injection-2026-11-29.md` | target file LOST in 4 of 16 injection points; baseline lost in 4; a crash can leave staging unable to list its groups |
| T4: "no session cap found" was wrong | `test_mp_session_cap_leftovers.py` (5 tests) + `leftover-caps-ownership-2026-11-29.md` | cap is 100 active rows and a removed member's row counts; the dead OWNER row can't be removed until ownership is transferred |
| T6: proposed warning patches wrong (adapter format, filter category) and unproved | `warnings-patches-tested-2026-11-29.md` | full suites before/after: section1 2001 -> 27 warnings, section5 1 -> 0, pass/skip/xfail counts identical |
| T2: doc line numbers drifted | `docs-vs-code-v3b-2026-11-29.md` | 34 of 108 rows cited the wrong doc line; 23 re-located, 11 not located; classes unchanged |
| T5: takeover with pending / approved / executing approvals and handoffs | `test_mp_takeover_with_approvals.py` (8 tests) + `takeover-with-approvals-2026-11-29.md` | 6 controls fail as they should |

Final fresh-snapshot run: section4 new drafts `33 passed` + `8 passed` twice (apply injection, takeover), section1 new drafts `24 passed` twice (urgent/mute 19, session cap 5).
