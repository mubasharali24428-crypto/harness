# Apply path and failed apply — 2026-11-29 (S6)

Snapshot `0c5a064b`. Draft `test_mp_apply_path.py`: 7 passed twice. The staging root and
`staging.apply_group` are injected; real approval routes and SQLite are used.
**Pins current behaviour; no ruling.** File:line printed before writing: `api.py:1378-1410`
(apply: NO_STAGING check, claim, `apply_group`, StagingError → `complete_approval(ok=False)` →
409 `STAGING_MISMATCH`), `collab.py:1176-1204` (claim CAS), `:1207-1229` (complete).

| State before | Actor | Action | Answer | Evidence |
|-|-|-|-|-|
| approved, staged bytes unchanged | requester | apply | 200, file written, state completed, outcome "applied 1 file(s)" | api.py:1389-1400 |
| approved, staged bytes changed | requester | apply with old digest | 409 NOT_APPROVED; `apply_group` never called; row stays approved | collab.py:1184-1197; api.py:1393 |
| approved, target changed on disk | requester | apply (StagingError) | 409 STAGING_MISMATCH; row state failed; outcome carries the error text | api.py:1396-1401; collab.py:1207-1229 |
| completed | requester | apply again | 409 NOT_APPROVED (claim state guard) | collab.py:1187 |
| approved | non-executor (admin not leader/requester) | apply | 403 NOT_LEADER; row stays approved | collab.py:1170-1173 |
| approved, no staging root | requester | apply | 409 NO_STAGING; row unchanged | api.py:1384-1389 |
| failed (after StagingError) | requester | new POST /approvals | allowed (new row) | collab.py:888-937 |
| failed | requester | amend failed row | 409 NOT_AMENDABLE | collab.py:1064-1081 |
| failed | requester | claim again | 409 NOT_APPROVED | collab.py:1187 |
| failed | requester | complete again | 409 NOT_EXECUTING | collab.py:1217-1223 |

`ensure_staged_approvals` (`collab.py:1497+`) refiles a changed staged group as a NEW approval
while voiding the stale one; this was read in batch 9/13 and is not re-run here. In the fake-staging
fixture a StagingError is raised before any write, so the workspace bytes are unchanged
(`test_failed_apply_leaves_the_file_untouched`); a real sandbox write that fails halfway is a
different case and is NOT claimed here.

## Open questions for a person (questions only)

1. Should a failed apply create a new staged approval automatically, or wait for a re-file?
2. Is the 409 STAGING_MISMATCH response enough to tell the UI that the target changed on disk?
3. If `apply_group` writes some files before raising, is partial application acceptable?

NEEDS-REVIEWER-RUN: the real sandbox staging path (`test_staging_e2e.py`, `test_isolation_and_staging.py`) with the required confinement; no Docker was used here.
