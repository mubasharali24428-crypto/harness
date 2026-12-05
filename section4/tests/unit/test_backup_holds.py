"""Part 31/58: backup expiry waits for run retention holds (both backup scripts, fake binaries)."""

import os
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
WALG = ROOT / "deploy" / "runners" / "backup.sh"
DUMP = ROOT / "deploy" / "backup" / "backup.sh"

# Answers the two hold queries from $FAKE_TABLE ('t'/'f'), $FAKE_HOLDS and $FAKE_PSQL_FAIL.
_PSQL = """\
[ -z "$FAKE_PSQL_FAIL" ] || exit 2
for a in "$@"; do last="$a"; done
case "$last" in
  *to_regclass*) echo "${FAKE_TABLE:-t}" ;;
  *count*) echo "${FAKE_HOLDS:-0}" ;;
esac
"""
_WALG = 'echo "$@" >> "$FAKE_LOG"\n'
_DOCKER = """\
case "$1" in
  inspect) exit 0 ;;
  exec)
    shift
    while [ "${1#-}" != "$1" ]; do shift; done  # flags such as -i
    shift                                      # container name
    case "$1" in
      pg_dump) echo dump-bytes ;;
      pg_restore) cat > /dev/null ;;
      psql) exec psql "$@" ;;
    esac ;;
esac
"""


def _bin(path: Path, name: str, body: str) -> None:
    f = path / name
    f.write_text("#!/bin/sh\n" + body)
    f.chmod(f.stat().st_mode | stat.S_IEXEC)


@pytest.fixture
def run(tmp_path):
    fakes = tmp_path / "bin"
    fakes.mkdir()
    for name, body in (("psql", _PSQL), ("wal-g", _WALG), ("docker", _DOCKER)):
        _bin(fakes, name, body)
    log = tmp_path / "walg.log"
    log.write_text("")

    def go(script, *args, **env):
        e = {**os.environ, "PATH": f"{fakes}:{os.environ['PATH']}", "FAKE_LOG": str(log),
             "FAKE_PSQL_FAIL": "", "FAKE_HOLDS": "0", "FAKE_TABLE": "t", **env}
        r = subprocess.run(["sh", str(script), *args], env=e, capture_output=True, text=True)
        return r, log.read_text()

    return go


def walg_retention(run, **env):
    return run(WALG, "retention", WALG_FILE_PREFIX="/unused", WALG_RETENTION_KEEP="2", **env)


def test_walg_prune_runs_when_there_are_no_holds(run):
    r, log = walg_retention(run)
    assert r.returncode == 0 and "delete retain 2 --confirm" in log


def test_walg_prune_runs_before_the_hold_table_exists(run):
    r, log = walg_retention(run, FAKE_TABLE="f")
    assert r.returncode == 0 and "delete retain 2 --confirm" in log


@pytest.mark.parametrize("env", [{"FAKE_HOLDS": "2"}, {"FAKE_PSQL_FAIL": "1"}, {"FAKE_HOLDS": "x"}])
def test_walg_prune_is_refused_while_holds_are_active_or_unreadable(run, env):
    r, log = walg_retention(run, **env)
    assert r.returncode != 0 and "delete" not in log
    assert "refusing to prune" in r.stderr


def test_walg_base_backup_still_succeeds_when_its_prune_is_skipped(run):
    r, log = run(WALG, "base", WALG_FILE_PREFIX="/unused", WALG_RETENTION_KEEP="2",
                 FAKE_HOLDS="1", BACKUP_MIN_WAL_SECONDS="999999999")
    assert "backup-push" in log and "delete" not in log
    assert "SKIPPED" in r.stderr and "ERROR: refusing" not in r.stderr


def _snapshots(tmp_path):
    d = tmp_path / "dumps"
    d.mkdir()
    for stamp in ("20200101T000000Z", "20200102T000000Z", "20200103T000000Z"):
        (d / f"{stamp}.dump").write_text("old")
    return d


@pytest.mark.parametrize("env, kept", [({"FAKE_HOLDS": "0"}, 1), ({"FAKE_HOLDS": "3"}, 4),
                                       ({"FAKE_PSQL_FAIL": "1"}, 4)])
def test_snapshot_expiry_waits_for_holds(run, tmp_path, env, kept):
    d = _snapshots(tmp_path)
    r, _ = run(DUMP, BACKUP_DIR=str(d), BACKUP_KEEP="1", **env)
    assert r.returncode == 0, r.stderr
    assert len(list(d.glob("*.dump"))) == kept


# ------------------------------------- part 31/58: S3 Object Lock legal holds (2026-11-29)

# Answers a two-page ListObjectVersions (one delete marker to skip) and records every
# legal-hold PUT as "<key> <versionId> <status>".
_CURL = r"""
cat > /dev/null   # credentials arrive on stdin (-K -), never as arguments
case "$*" in *"$FAKE_SECRET"*) echo "secret on the command line" >&2; exit 9 ;; esac
for a in "$@"; do last="$a"; case "$a" in versionId=*) vid=${a#versionId=} ;; esac; done
case "$*" in
  *legal-hold*)
    key=${last#*/bkt/}; key=${key%\?legal-hold}
    status=$(printf %s "$*" | sed -n 's/.*<Status>\([A-Z]*\)<\/Status>.*/\1/p')
    echo "$key $vid $status" >> "$FAKE_LOCK_LOG" ;;
  *key-marker=*)
    echo '<ListVersionsResult><IsTruncated>false</IsTruncated><Version><Key>pg/wal_005/000000010000000000000003.lz4</Key><VersionId>v3</VersionId><IsLatest>true</IsLatest></Version></ListVersionsResult>' ;;
  *)
    echo '<ListVersionsResult><IsTruncated>true</IsTruncated><NextKeyMarker>pg/basebackups_005/base_1/part_1.tar.lz4</NextKeyMarker><NextVersionIdMarker>v1</NextVersionIdMarker><DeleteMarker><Key>pg/basebackups_005/base_1/part_1.tar.lz4</Key><VersionId>dm1</VersionId><IsLatest>true</IsLatest></DeleteMarker><Version><Key>pg/basebackups_005/base_1/part_1.tar.lz4</Key><VersionId>v1</VersionId><IsLatest>false</IsLatest></Version><Version><Key>pg/basebackups_005/base_1_backup_stop_sentinel.json</Key><VersionId>v2</VersionId><IsLatest>true</IsLatest></Version></ListVersionsResult>' ;;
esac
"""

# The expired (delete-marked) part_1 keeps its data as noncurrent version v1: it must be held too.
KEYS = ["pg/basebackups_005/base_1/part_1.tar.lz4 v1",
        "pg/basebackups_005/base_1_backup_stop_sentinel.json v2",
        "pg/wal_005/000000010000000000000003.lz4 v3"]


@pytest.fixture
def lock_run(run, tmp_path):
    _bin(tmp_path / "bin", "curl", _CURL)
    lock_log = tmp_path / "lock.log"

    def go(**env):
        lock_log.write_text("")
        r, _ = run(WALG, "holds", WALG_S3_PREFIX="s3://bkt/pg", WALG_OBJECT_LOCK="1",
                   AWS_ENDPOINT="http://s3.test", AWS_ACCESS_KEY_ID="AKTEST",
                   AWS_SECRET_ACCESS_KEY="not-a-real-secret-123", FAKE_SECRET="not-a-real-secret-123",
                   FAKE_LOCK_LOG=str(lock_log), **env)
        return r, lock_log.read_text().split("\n")[:-1]
    return go


@pytest.mark.parametrize("env", [{"FAKE_HOLDS": "2"}, {"FAKE_PSQL_FAIL": "1"}, {"FAKE_HOLDS": "x"}])
def test_active_or_unreadable_holds_put_a_legal_hold_on_every_backup_object(lock_run, env):
    r, puts = lock_run(**env)
    assert r.returncode == 0, r.stderr
    assert puts == [f"{k} ON" for k in KEYS]  # both pages of the listing, nothing skipped
    assert "legal hold ON on 3 object version(s)" in r.stderr


def test_legal_holds_are_lifted_once_no_hold_remains(lock_run):
    r, puts = lock_run(FAKE_HOLDS="0")
    assert r.returncode == 0, r.stderr
    assert puts == [f"{k} OFF" for k in KEYS]


def test_holds_mode_refuses_without_object_lock_or_s3(run):
    r, _ = run(WALG, "holds", WALG_FILE_PREFIX="/unused")
    assert r.returncode != 0 and "WALG_OBJECT_LOCK=1" in r.stderr
    r, _ = run(WALG, "holds", WALG_FILE_PREFIX="/unused", WALG_OBJECT_LOCK="1")
    assert r.returncode != 0 and "needs an S3 target" in r.stderr
