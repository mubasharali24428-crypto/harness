"""Batch 14 S6 draft: the apply route and a failed apply.

Run from the snapshot's section4/tests/unit/ with PYTHONPATH at the snapshot. The
staging root and apply_group are injected so no sandbox/Docker is needed; real
approval routing and SQLite are used. Pins current behaviour; no ruling.
"""

from pathlib import Path

import pytest

from harness_orchestrator import api, staging
from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, env, lead_run, new_approval, q,
)


def code(r):
    return r.json()["detail"]["error"]["code"]


def astate(f, aid):
    return q(f, "SELECT state, outcome FROM high_impact_approvals WHERE id = :i", i=aid)[0]


@pytest.fixture()
def staged(env, monkeypatch, tmp_path):
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                            json={"approve": True, "digest": a["digest"]}).status_code == 200
    root = tmp_path / "staging"
    ws = tmp_path / "workspace"
    root.mkdir(); ws.mkdir()
    monkeypatch.setattr(api, "_staging_root", lambda: (str(root), lambda _: str(ws)))
    return as_, f, a, root, ws


def ok_apply(monkeypatch, ws):
    def apply_group(run, workspace, root, action, paths, digest):
        target = ws / paths[0]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"applied")
        return [paths[0]]
    monkeypatch.setattr(staging, "apply_group", apply_group)


def test_apply_lands_the_file_and_ends_completed(staged, monkeypatch):
    """apply of an approved group writes the file and completes the row."""
    as_, f, a, root, ws = staged
    ok_apply(monkeypatch, ws)
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 200 and r.json()["state"] == "completed"
    assert (ws / "src/old.py").read_bytes() == b"applied"
    assert "applied 1 file(s)" in astate(f, a["id"]).outcome


def test_apply_with_changed_staged_bytes_is_refused(staged, monkeypatch):
    """a digest computed over different staged bytes is refused at claim, before apply."""
    as_, f, a, root, ws = staged
    calls = []
    def fail_if_called(*args, **kw):
        calls.append(args)
        return []
    monkeypatch.setattr(staging, "apply_group", fail_if_called)
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": "0" * 64})
    assert r.status_code == 409 and code(r) == "NOT_APPROVED"
    assert calls == []
    assert astate(f, a["id"]).state == "approved"


def test_apply_staging_error_completes_failed(staged, monkeypatch):
    """a StagingError is converted to 409 STAGING_MISMATCH and the row ends failed."""
    as_, f, a, root, ws = staged
    def boom(*args, **kw):
        raise staging.StagingError("target changed on disk")
    monkeypatch.setattr(staging, "apply_group", boom)
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 409 and code(r) == "STAGING_MISMATCH"
    row = astate(f, a["id"])
    assert row.state == "failed" and "target changed on disk" in row.outcome


def test_apply_twice_second_is_refused(staged, monkeypatch):
    """a second apply is refused because the row is no longer approved."""
    as_, f, a, root, ws = staged
    ok_apply(monkeypatch, ws)
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply",
                            json={"digest": a["digest"]}).status_code == 200
    again = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert again.status_code == 409 and code(again) == "NOT_APPROVED"


def test_apply_by_non_executor_is_refused(staged, monkeypatch):
    """a team admin who is neither requester nor leader cannot apply."""
    as_, f, a, root, ws = staged
    ok_apply(monkeypatch, ws)
    r = as_("boss").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 403 and code(r) == "NOT_LEADER"
    assert astate(f, a["id"]).state == "approved"


def test_apply_without_staging_root_is_409(staged, monkeypatch):
    """no staging root means 409 NO_STAGING, with no state change."""
    as_, f, a, root, ws = staged
    monkeypatch.setattr(api, "_staging_root", lambda: None)
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 409 and code(r) == "NO_STAGING"
    assert astate(f, a["id"]).state == "approved"


def test_failed_apply_leaves_the_file_untouched(staged, monkeypatch):
    """a StagingError before the write leaves the workspace bytes unchanged."""
    as_, f, a, root, ws = staged
    target = ws / "src/old.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"original")
    before = target.read_bytes()

    def boom(*args, **kw):
        raise staging.StagingError("target changed on disk")

    monkeypatch.setattr(staging, "apply_group", boom)
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/apply",
                            json={"digest": a["digest"]}).status_code == 409
    assert target.read_bytes() == before
