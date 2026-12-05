# Apply path on the real staging module — 2026-11-29 (T1)

Snapshot `e92fd5a6`. Draft `test_mp_apply_path_real.py`: **7 passed, zero warnings** twice. Only
`api._staging_root` is redirected to a temp directory; `staging.py` is never patched
(batch 15 lesson i). File:line printed before writing: `staging.py:259-321` (`apply_group`:
digest over a single read of withheld bytes, path/symlink validation, per-path write, manifest
update), `api.py:1378-1407` (NO_STAGING, claim, apply, `except StagingError` only),
`collab.py:1493-1566` (`ensure_staged_approvals` files the real group digest).

| State before | Actor | Action | Answer | Evidence |
|-|-|-|-|-|
| approved real modify group | leader | apply | 200 → completed; workspace bytes equal the withheld bytes; outcome "applied 1 file(s)" | staging.py:259-321, api.py:1393-1400 |
| approved real delete group | leader | apply | 200 → completed; target removed | staging.py:285-321 |
| approved, staged bytes replaced after approval | leader | apply | 409 STAGING_MISMATCH; state failed; workspace still baseline | staging.py:276-280, api.py:1396-1402 |
| approved, workspace target changed after staging | leader | apply | 200 → completed; withheld bytes win | staging.py:295-305 |
| completed | leader | apply again | 409 NOT_APPROVED | collab.py:1187 |
| approved, unwritable workspace | leader | apply | uncaught PermissionError escapes the TestClient portal; row stays **executing** (not an HTTP 500 response in this harness) | api.py:1396-1402 catches only StagingError |
| approved 2-file group | leader | apply | both files written, manifest entries removed | staging.py:285-321 |

What changed versus the stubbed batch 14 draft (kept unchanged): the "file lands", "bytes
identical" and "digest binding" claims are now statements about real `staging.apply_group`, not
about a fake. The partial-write claim of batch 14 is **refuted for the real code**: a real
mid-write OSError leaves the first file written and no completion (row executing) — the
multi-file pin here covers the success path only, while the unwritable-workspace pin covers the
uncaught failure. `ensure_staged_approvals` after a failed row was not re-exercised here (read in
batch 14); it remains an open item.

## Open questions for a person (questions only)

1. Should `api.py` catch a broader exception than `StagingError` so an OSError cannot leave a row executing?
2. Should a partially applied multi-file group be rolled back?
3. Should a failed staged apply automatically refile a fresh approval?

NEEDS-REVIEWER-RUN: real sandbox confinement (`test_isolation_and_staging.py`) and live Postgres.
