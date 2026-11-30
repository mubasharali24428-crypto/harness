# Part 31: data and privacy (2026-11-29)

**After:** `verified` (directive map below, strict bar).
**State before:** `partial`. Named limit: backups expired outside the scripts (bucket lifecycle rules) are not covered by
holds; directives 001, 002, 005, 006, 008, 009, 010 Partial in `evidence/s8/part31.md`. The matrix note "SDK shell lacks
Section 5 allow-list" was stale (closed by B1, `evidence/s12/part52.md`).
**Owner decision (2026-11-29, in chat):** close the lifecycle gap with S3 Object Lock legal holds.

## Directive map (31.001-010)

| # | Directive | Result | Evidence (dated run) |
|---|---|---|---|
| 001 | Collect only data needed for product behaviour and audit | Implemented 2026-11-29 | `docs/data-map.md`: all 134 live tables classified with who can read, why collected and retention (was Session 8 only, about 100 missing); minimization review section. `test_every_table_is_classified_in_the_data_map` (parses every migration in order; matched a fully migrated PostgreSQL 18 database exactly, 2026-11-29) |
| 002 | Minimize event payloads, avoid copying large files | Implemented | 8 KB cap before persistence (`test_publish_refuses_payload_over_8kb_before_persistence`); content-addressed artifact store; content-free run read (`test_support_runbook.py`) |
| 003 | Never log tokens, secrets, credentials | Implemented, with limits | `evidence/s8/part31.md`; secret scrubbing tests in the 2026-11-29 section1 run. Limit: production provider logging is deployment-side |
| 004 | Treat prompts and generated content as sensitive | Implemented | `evidence/s8/part31.md` |
| 005 | Define who can read run history and audit records | Implemented 2026-11-29 | `docs/data-map.md` "Who can read run history and audit records", every row backed by a test that `test_every_test_the_data_map_cites_exists` checks |
| 006 | Retention and deletion behaviour for pilot data | Implemented 2026-11-29 | Retention per table (`data-map.md`); holds honoured by run purge, event/audit pruning, content deletion and both backup scripts (Session 11); **bucket lifecycle rules: S3 Object Lock legal holds** (below); account erasure on PostgreSQL 18 (`test_session11_pg.py`) |
| 007 | Exported evidence under the same access controls | Implemented, with limits | `evidence/s8/part31.md`; local export files depend on host filesystem controls |
| 008 | Synthetic data for demos unless users provide real data | Implemented | Demo seed drives the public API with its own demo identity and a fresh team (`data-map.md` "Demo data"); `test_the_demo_seed_cannot_read_tenant_data`. Users running on their own data is the directive's stated exception |
| 009 | Explain telemetry fields to pilot participants | Implemented 2026-11-29 | `docs/participant-data-notice.md` (plain language: what is recorded and why, what is not, where it goes, how long); `test_participant_notice_covers_what_participants_are_told` |
| 010 | No user data to external analytics without authorization | Implemented | No analytics SDK or external script in the UI (`test_the_ui_ships_no_analytics_sdk_or_external_script`); every outbound destination listed (`data-map.md` section 31.010, `docs/legal/SUBPROCESSORS.md`) |

## Lifecycle gap closed: S3 Object Lock legal holds

`deploy/runners/backup.sh` gains `sync_object_lock_holds` (run by the new `holds` mode and after every `base` when
`WALG_OBJECT_LOCK=1`). It lists every object **version** under `WALG_S3_PREFIX` (ListObjectVersions, paginated by key
and version markers; delete markers skipped). While run retention holds are active or unreadable (the existing
fail-closed `holds_forbid_pruning`), it sets an S3 legal hold on each version; when none remain it lifts them.
Credentials reach curl on stdin (`-K -`), never on its command line. Keys outside `[A-Za-z0-9/._-]` stop the run.
`deploy/walg/Dockerfile.walg` installs curl; compose passes `WALG_OBJECT_LOCK`.

The first design listed current objects only (ListObjectsV2). The live drill caught it: once lifecycle had written a
delete marker, the held data version vanished from the listing, so it was never released (and a hold placed after expiry
would never reach it). Fixed before evidence was taken.

### Live drill (MinIO DEVELOPMENT.2025-05-24, local image `bitnamilegacy/minio`, throwaway container, generated credentials)

Bucket `bkt2` created with `x-amz-bucket-object-lock-enabled: true`. Object A uploaded, then expired with a delete
marker **before** any hold (as a lifecycle Expiration rule does); object B uploaded. The real script ran on the host
(curl 8.7.1); only `psql` (hold count) and `wal-g` (must not run) were stand-ins.

```
== run retention hold placed (count 1)
retention: 1 run retention hold(s) active
object lock: legal hold ON on 2 object version(s) under s3://bkt2/pg
A legal-hold on version: ON; permanent delete -> HTTP 400 Object is WORM protected and cannot be overwritten
B legal-hold on version: ON; permanent delete -> HTTP 400 Object is WORM protected and cannot be overwritten
A bytes after delete attempts equal: yes
== hold released (count 0)
object lock: legal hold OFF on 2 object version(s) under s3://bkt2/pg
A permanent delete after release -> HTTP 204
B permanent delete after release -> HTTP 204
```

An earlier run on bucket `bkt` showed the same refusal and exposed two things: the pre-fix listing gap above, and a bug
in the drill itself (the upload piped bytes on stdin, which `-K -` had already consumed, so objects were empty). That run
is not used as evidence. Container and credentials were removed (`docker ps -a --filter name=s13-minio` -> 0).

## Commands and results

```
cd section4 && .venv/bin/python -m pytest tests/unit/test_backup_holds.py -q      # 14 passed
cd section1 && .venv/bin/python -m pytest tests/test_data_map_complete.py -q     # 5 passed
docker compose -f deploy/docker-compose.yml config --quiet                       # ok
```

## Invariant tests

- `test_backup_holds.py::test_active_or_unreadable_holds_put_a_legal_hold_on_every_backup_object` (active, unreadable,
  garbage count), `::test_legal_holds_are_lifted_once_no_hold_remains`, `::test_holds_mode_refuses_without_object_lock_or_s3`:
  a fake curl answers a two-page version listing with a delete marker and fails the run if the secret appears on curl's
  command line. Mutation (status forced to OFF): `3 failed, 1 passed`; restored `14 passed`.
- `test_data_map_complete.py` (5 tests). Mutation (one table's classification removed):
  `classify these tables in docs/data-map.md: ['scim_user_links']`.

## Residual limits

- Objects written between two `holds` passes are unheld until the next pass; run `holds` more often than the bucket's
  shortest lifecycle age and after placing or releasing a hold.
- A bucket created without Object Lock cannot get it later; with `WALG_OBJECT_LOCK=1` such a bucket fails loudly, it is not protected.
- A delete marker still hides the current object while held; the data version stays restorable.
- The walg image with curl was not rebuilt in this session; the drill ran the script on the host.
- Drilled on MinIO, not on AWS S3 or another provider; the calls are standard S3 API.
- `rsync --delete` mirrors of file targets are not covered. Counsel review (row 58) is untouched.

## Docs updated

`docs/runbooks/backup-and-pitr.md`, `docs/data-map.md`, new `docs/participant-data-notice.md`.

## NEEDS-OWNER / NEEDS-REVIEWER-RUN

Deployment step: create the production backup bucket with Object Lock, set `WALG_OBJECT_LOCK=1`, schedule `holds`, rebuild the walg image.
