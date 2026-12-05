# hy4 batch 16 hand-back — SUMMARY

Pinned commit (read-only git): `e92fd5a6 test(section4): silence the sqlite datetime adapter warning, filter one third-party notice`. Snapshots `/private/tmp/hy4-b16/snap` (tasks) and `/private/tmp/hy4-b16/u4snap` (clean U4 suites). Import checks resolved to both snapshots. All runs used the main-checkout venvs, PYTHONPATH at the snapshot, `-p no:cacheprovider` and private `mktemp -d /private/tmp/hy4-b16-tmp.XXXX` basetemps. No Postgres, Docker, browser, installs, deploys, git writes, secrets, .env reads or production edits. Batch span ~2026-11-29 09:52–10:24 PKT.

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| U1 — apply failure injection | DONE | ~00:10 | Partial-write window pinned for injected stdlib errors only; no atomicity ruling. |
| U2 — urgent vs mute | DONE | ~00:05 | Workspace quiet hours not tested via direct DB write. |
| U3 — caps with leftovers | DONE | ~00:04 | Org leftover uses a SQL stand-in; cap claims are grep-based. |
| U4 — tested warnings patch | DONE | ~00:07 | Exact split of pytest's final 24 warnings between two groups. |
| U5 — docs hygiene | DONE | ~00:03 | Some v3 rows cite batch-9 evidence not re-printed here. |
| U6 — takeover with approvals | DONE | ~00:03 | No agent_events table in fixture; staging+takeover cell open. |

Drafts and evidence under `docs/briefs/evidence/mp/`: `test_mp_apply_failure_injection.py` (43 passed twice, 22-row table) + `apply-failure-injection-2026-11-29.md`; `test_mp_notify_urgent_mute.py` (31 passed twice) + `notify-urgent-mute-2026-11-29.md`; `test_mp_session_cap_leftovers.py` (10 passed twice) + `leftover-caps-ownership-2026-11-29.md`; `warnings-patches-tested-2026-11-29.md` (text-only diffs, full suites before/after); `check_doc_lines.py` + `docs-vs-code-v4-2026-11-29.md`; `test_mp_takeover_with_approvals.py` (10 passed twice) + `takeover-with-approvals-2026-11-29.md`. Hand-backs `hy4-b16-handback-U1.md` … `-U6.md` and this summary in `docs/briefs/`.

Accepted negative controls: U1 6 (4 in staging.py, 1 api.py, 1 collab.py, plus one vacuous reported), U2 7, U3 6 (plus one vacuous reported), U6 5; all uniqueness-checked, each seen to FAIL, and every restore proved byte-identical with `cmp`. U4's negative probe still surfaces a UserWarning. U5 is review only. No `*/src/*` file in the main checkout changed.

NEEDS-REVIEWER-RUN: live Postgres race suites, Docker/sandbox confinement, browser/e2e, re-seating with a new UI token, staging approval combined with lease takeover, and workspace quiet hours written directly to the DB. No verdict was written on any open multiplayer decision.
