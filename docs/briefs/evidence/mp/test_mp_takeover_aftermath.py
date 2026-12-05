"""Batch 19 X2 draft: what happens AFTER a takeover during an apply.

Starts from the W6 first pause (403, both files landed, approval executing). All following
actions are real routes on the same app/DB. The repo's verify_chain is called on the fixture DB,
not reimplemented. Pins CURRENT behaviour; no ruling. Copy to snapshot section4/tests/unit.
"""
import asyncio
import json

import pytest
from harness_identity.audit_chain import verify_chain
from tests.unit.test_collab_backend import P, q  # noqa: F401
from tests.unit.test_control import C, ctl  # noqa: F401
from tests.unit.test_mp_apply_during_takeover import (  # noqa: F401
    run_takeover_during_apply, A_NEW, A_OLD, B_NEW, B_OLD)


def routes(as_, root, f, a):
    out = {}
    out["approvals"] = as_("lead").get(f"{P}/r1/approvals")
    out["participants"] = as_("lead").get(f"{P}/r1/participants")
    out["history"] = as_("lead").get(f"{P}/r1/collab-history")
    st = root / ".staged/r1"
    out["manifest"] = json.loads((st / "manifest.json").read_text()) if (st / "manifest.json").exists() else {}
    out["staged"] = sorted(p.name for p in (st / "files").glob("*")) if (st / "files").exists() else []
    try:
        out["staged_route"] = ("STATUS", as_("lead").post(f"{P}/r1/staged/approvals"))
    except Exception as e:  # noqa: BLE001
        out["staged_route"] = ("RAISED", type(e).__name__)
    out["audit"] = [r.action for r in q(f, "SELECT action FROM audit_log ORDER BY seq")]
    return out


def verify(factory):
    async def go():
        async with factory() as conn:
            return await verify_chain(conn)
    try:
        rep = asyncio.run(go())
        return ("REPORT", rep.ok, rep.rows_checked, rep.problems[:2])
    except Exception as e:  # noqa: BLE001
        return ("RAISED", type(e).__name__, str(e)[:180])


@pytest.mark.parametrize("where", ["write_bytes", "claim"], ids=["during-apply", "before-claim"])
def test_aftermath(ctl, monkeypatch, tmp_path, where):
    as_, f, ws, root, a, result, take, blocker = run_takeover_during_apply(
        ctl, monkeypatch, tmp_path, where)
    o = routes(as_, root, f, a)
    print("AFTER", where, "approvals", [(x["id"][:6], x["paths"], x["state"], x["outcome"])
                                       for x in o["approvals"].json()["approvals"]])
    print("AFTER", where, "participants", o["participants"].status_code,
          "leader", o["participants"].json()["leader"], "history", o["history"].status_code)
    print("AFTER", where, "manifest", o["manifest"], "staged", o["staged"])
    print("AFTER", where, "staged_route", o["staged_route"][0],
          getattr(o["staged_route"][1], "status_code", None),
          len(o["staged_route"][1].json()["approvals"]) if o["staged_route"][0] == "STATUS" else None)
    print("AFTER", where, "audit", o["audit"])
    print("AFTER", where, "verify_chain", verify(f))
    for who in ("lead", "eng3", "eng2"):
        r = as_(who).post(f"{P}/r1/approvals/{a['id']}/complete", json={"ok": False, "outcome": who})
        print("AFTER", where, "complete", who, r.status_code,
              r.json().get("detail", {}).get("error", {}).get("code"))
    if where == "write_bytes":
        assert o["approvals"].status_code == 200
        assert any(x["id"] == a["id"] and x["state"] == "executing"
                   for x in o["approvals"].json()["approvals"])
        assert (ws / "a").read_bytes() == A_NEW and (ws / "b").read_bytes() == B_NEW
        assert o["staged_route"][0] == "STATUS" and o["staged_route"][1].status_code == 200
        assert o["staged_route"][1].json()["approvals"] == []
        assert all("landed" not in x.lower() for x in o["audit"])
        assert "approval.claimed" in o["audit"]
        assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/complete",
                                json={"ok": False, "outcome": "lead"}).status_code == 403
    else:
        assert any(x["id"] == a["id"] and x["state"] == "approved"
                   for x in o["approvals"].json()["approvals"])
        assert (ws / "a").read_bytes() == A_OLD
        assert o["staged_route"][0] == "STATUS"
