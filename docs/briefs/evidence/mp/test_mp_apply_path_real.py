"""Batch 15 T1 draft: the apply route on the REAL staging module.

Only api._staging_root is redirected to a temp directory; staging.py itself is never
patched. States are reached through real routes. Pins current behaviour; no ruling.
"""

import asyncio
import hashlib
import os
from pathlib import Path

import pytest

from harness_orchestrator import api, collab, staging
from tests.unit.test_collab_backend import P, env, lead_run, q  # noqa: F401


def code(r):
    return r.json()["detail"]["error"]["code"]


def astate(f, aid):
    return q(f, "SELECT state, outcome FROM high_impact_approvals WHERE id = :i", i=aid)[0]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"


def setup_staged(env, monkeypatch, tmp_path, seeds: dict[str, bytes], mutate):
    """Real staging: baseline -> agent change -> staging.stage() -> real approval."""
    as_, f = env
    monkeypatch.setenv("HARNESS_SUBSTANTIAL_LINES", "1")

    async def fixtures():
        async with f() as db:
            for stmt in (
                "CREATE TABLE IF NOT EXISTS team_presence_settings (team_id VARCHAR(36) PRIMARY KEY,"
                " mode VARCHAR(8) NOT NULL DEFAULT 'full', stale_seconds INTEGER NOT NULL DEFAULT 90,"
                " max_participants INTEGER NOT NULL DEFAULT 20, updated_by VARCHAR(36), updated_at TIMESTAMP)",
                "CREATE TABLE IF NOT EXISTS session_runs (run_id VARCHAR(36), session_id VARCHAR(36),"
                " linked_by VARCHAR(36), linked_at TIMESTAMP)",
            ):
                await db.execute(__import__("sqlalchemy").text(stmt))
            await db.commit()

    asyncio.run(fixtures())
    lead_run(as_)
    ws = tmp_path / "ws"
    ws.mkdir(exist_ok=True)
    for name, body in seeds.items():
        p = ws / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    root = tmp_path / "staging"
    staging.ensure_baseline("r1", str(ws), str(root))
    mutate(ws)
    report = staging.stage("r1", str(ws), str(root))
    assert report.groups, report
    monkeypatch.setattr(api, "_staging_root", lambda: (str(root), lambda _: str(ws)))
    group = report.groups[0]
    approval = asyncio.run(collab.ensure_staged_approvals(
        api._service.session_factory, "team-a", "r1", [group]))[0]
    assert approval["digest"] == group.digest
    return as_, f, ws, root, group, approval


def decide(as_, a):
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                         json={"approve": True, "digest": a["digest"]})
    assert r.status_code == 200, r.text


def test_real_modify_lands_and_completes(env, monkeypatch, tmp_path):
    """a real staged modify lands the reviewed bytes and ends completed."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"data": b"old\n"},
        lambda w: (w / "data").write_bytes(b"new\n"))
    staged_bytes = (root / ".staged/r1/files/data").read_bytes()
    assert staged_bytes == b"new\n"
    decide(as_, a)
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 200 and r.json()["state"] == "completed"
    assert (ws / "data").read_bytes() == staged_bytes
    assert "applied 1 file(s)" in astate(f, a["id"]).outcome


def test_real_delete_lands_and_completes(env, monkeypatch, tmp_path):
    """a real staged delete removes the file and ends completed."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"gone": b"bye\n"}, lambda w: (w / "gone").unlink())
    assert group.action == "delete"
    decide(as_, a)
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 200 and r.json()["state"] == "completed"
    assert not (ws / "gone").exists()


def test_staged_bytes_changed_after_approval_are_refused(env, monkeypatch, tmp_path):
    """changing the withheld bytes after approval changes the digest; apply is refused."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"data": b"old\n"},
        lambda w: (w / "data").write_bytes(b"new\n"))
    decide(as_, a)
    (root / ".staged/r1/files/data").write_bytes(b"UNREVIEWED\n")
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 409 and code(r) == "STAGING_MISMATCH"
    assert astate(f, a["id"]).state == "failed"
    assert (ws / "data").read_bytes() == b"old\n"  # staged restored the baseline


def test_target_changed_on_disk_after_staging(env, monkeypatch, tmp_path):
    """the workspace target is overwritten from withheld bytes; the digest binds staged bytes."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"data": b"old\n"},
        lambda w: (w / "data").write_bytes(b"new\n"))
    (ws / "data").write_bytes(b"TARGET CHANGED\n")
    decide(as_, a)
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 200 and r.json()["state"] == "completed"
    assert (ws / "data").read_bytes() == b"new\n"


def test_apply_twice_second_is_refused(env, monkeypatch, tmp_path):
    """a second apply is refused because the row is no longer approved."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"data": b"old\n"},
        lambda w: (w / "data").write_bytes(b"new\n"))
    decide(as_, a)
    assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply",
                            json={"digest": a["digest"]}).status_code == 200
    again = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert again.status_code == 409 and code(again) == "NOT_APPROVED"


def test_non_staging_error_leaves_row_executing(env, monkeypatch, tmp_path):
    """an OSError (not StagingError) is not caught by api.py: the row stays executing."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"data": b"old\n"},
        lambda w: (w / "data").write_bytes(b"new\n"))
    target = ws / "data"
    target.chmod(0o444)
    ws.chmod(0o555)
    decide(as_, a)
    client = as_("lead")
    # The uncaught PermissionError escapes the TestClient portal rather than becoming an HTTP 500.
    with pytest.raises(PermissionError, match="Permission denied"):
        client.post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert astate(f, a["id"]).state == "executing"
    ws.chmod(0o755)  # restore so the temp tree can be cleaned up
    target.chmod(0o644)


def test_multi_file_group_real_apply_writes_every_file(env, monkeypatch, tmp_path):
    """the real apply_group writes all files of a group and updates the manifest."""
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path,
        {"a": b"a0\n", "b": b"b0\n"},
        lambda w: ((w / "a").write_bytes(b"a1\n"), (w / "b").write_bytes(b"b1\n")))
    assert len(group.paths) == 2
    decide(as_, a)
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 200 and r.json()["state"] == "completed"
    assert (ws / "a").read_bytes() == b"a1\n" and (ws / "b").read_bytes() == b"b1\n"
    manifest = __import__("json").loads((root / ".staged/r1/manifest.json").read_text())
    assert "a" not in manifest and "b" not in manifest
