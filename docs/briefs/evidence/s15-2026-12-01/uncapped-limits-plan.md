# Five uncapped named limits — work plan (2026-12-01)

Owner direction: start the next five uncapped tasks, taken from `PROJECT-STATE.md` §4 item 8.
These are remaining named limits in already-verified matrix rows; closing them improves the
product without changing matrix counts.

| # | Limit (matrix row) | Code / evidence location | Status 2026-12-01 |
|---|---|---|---|
| 1 | 44 — an engine call that times out or crashes returns no events, so its tool calls are not recorded | `section4/src/harness_orchestrator/service.py` (EngineRunTimeout branch), `run_metering.py`, `engine.py` progress records | **Fixed**: `tool_calls_from_progress()` folds live `on_progress` records; timeout path records them. Pinned by `section4/tests/unit/test_timeout_tool_calls.py` (3 tests); mutation check failed with the wiring removed. |
| 2 | 40 — session state reaches runs only within a 30 s sweep, not at the instant of the change | `section4/src/harness_orchestrator/session_gate.py`, `section1/src/harness_identity/sessions.py::_transition`, `section4/src/harness_orchestrator/schedule.py` | Investigated. Section 1 commits `collab_sessions.state` without publishing a cross-section event; Section 4 has only the interval sweep. Next: add an event on transition and an immediate Section 4 handler (with the sweep as fallback), pinned on both sides. |
| 3 | 42 — intent `scopePaths` enforced only at argument level (a path built inside `python -c` is not checked); `goal`/`permissions` not engine-enforced; mid-run edit applies from next start | `section4/src/harness_orchestrator/control.py`, `engine.py`, `section5` shell gate, `harness-shell.js` | Investigated. Next stronger control is workspace-level confinement (Landlock/seccomp path allow-list) rather than string matching; keep the argument check as defence in depth. |
| 4 | 49 — GitHub OAuth token keeps write scope after a project opts in | `section2/src/harness_github` (OAuth start uses `public_repo read:user`), `section2/tests/test_oauth_flow.py` | Investigated. Next: split read and write credentials / re-consent flow so disabling writes actually drops the token's write capability; pin with a section2 test. |
| 5 | 11 — audit anchor file is only as safe as its storage | `section1/src/harness_identity/audit_anchor.py`, `audit_chain.py`, `verify_audit_chain.py` | **Fixed (2026-12-05)**: `HARNESS_AUDIT_ANCHOR_KEY` signs every anchor line (`prevMac`, `mac`) and `verify_audit_chain.py` walks that chain, naming the line that was changed, deleted, reordered or stripped. Append-only sink storage is still the caller's; the residual limits are listed in `docs/audit-and-events.md`. Pinned by `section1/tests/test_audit_anchor_mac.py` (14 tests). |

**Verification (task 1):** `cd section4 && .venv/bin/python -m pytest tests/unit/test_timeout_tool_calls.py tests/unit/test_engine_shell_policy.py tests/unit/test_loop_guard.py -q` → 55 passed; mutation check: removing the service wiring makes the timeout test fail; restored → 3 passed. Three docs-count failures from the row 56 flip were fixed in `capability-matrix.md` and `final-deliverables.md`; the remaining `test_markdown_links_in_briefs_resolve` failure came from three broken links in the then-untracked `docs/briefs/evidence/mp/` hand-backs, now retargeted, with the check made code-aware for the two matches that sit inside a diff fence and an inline code span.

No matrix rows are changed by this work (all five rows are already `verified`); the value is closing
the named limits. Nothing here changes the readiness verdict (NOT READY).
