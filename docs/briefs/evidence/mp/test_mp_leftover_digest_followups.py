"""Batch 19 X5 draft: carry-forwards from W2/W4.

(1) owner transfer on an org-linked team with policy_documents present; (3) notification.digest_sent
asserted in the W4 digest cells. Real routes throughout. No production edit; no ruling.
Copy to snapshot section1/tests with the batch 17/18 drafts.
"""
import asyncio
import json

import pytest
from sqlalchemy import text
from datetime import UTC, datetime
from harness_contracts import hash_token

from harness_identity import notifications as id_notify
from harness_identity import policy
from tests.test_mp_leftover_caps_real_app import (  # noqa: F401
    app_ctx, post, get, set_up, remove_eng, fresh_headers, readd_eng)
from tests.test_mp_notify_urgent_mute import (  # noqa: F401
    N, NOW, emit, email_of, env, put_prefs, scopes)
from tests.test_mp_quiet_hours_scoped import global_row  # noqa: F401
from tests.test_notifications_support import bearer  # noqa: F401
from tests.test_roster_api import _bearer  # noqa: F401


def err(r):
    return r.json()["detail"]["error"]["code"]


@pytest.fixture
async def org_app(app_ctx):
    client, factory, team = app_ctx
    async with factory() as db:
        conn = await db.connection()
        await conn.run_sync(policy._md.create_all)
        await db.execute(text(
            "CREATE TABLE IF NOT EXISTS policy_documents (id TEXT PRIMARY KEY, org_id TEXT,"
            " level TEXT, scope_id TEXT, version INTEGER, doc TEXT, updated_by TEXT, updated_at TEXT)"))
        await db.execute(text("DELETE FROM policy_documents"))  # no step-up policy for this probe
        await db.commit()
    yield client, factory, team


async def audit_rows(factory, action):
    async with factory() as db:
        return [dict(r) for r in (await db.execute(
            text("SELECT * FROM audit_log WHERE action=:a ORDER BY seq"),
            {"a": action})).mappings().all()]


@pytest.mark.asyncio
async def test_org_linked_owner_transfer_frees_the_leftover(org_app):
    client, factory, team = org_app
    org, wid, sid = await set_up(client, factory, team)
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    async with factory() as db:
        await db.execute(text("INSERT OR REPLACE INTO policy_stepup (token_hash,user_id,stepup_at)"
                              " VALUES (:h,:u,:n)"),
                         {"h": hash_token(boss["token"]), "u": boss["userId"],
                          "n": datetime.now(UTC)})
        await db.commit()
    tr = await client.post(f"/api/v1/sessions/{sid}/owner",
        json={"toUserId": eng["userId"], "expectedOwnerUserId": boss["userId"]},
        headers=_bearer(boss["token"]))
    assert tr.status_code == 200, tr.text
    assert (await remove_eng(client, team)).status_code == 204
    row = (await get(client, f"/api/v1/sessions/{sid}/members", boss)).json()["items"]
    assert any(m.get("userId") == eng["userId"] and m.get("role") == "owner" for m in row)
    blocked = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                  headers=_bearer(boss["token"]))
    assert blocked.status_code == 409 and err(blocked) == "OWNER_CANNOT_LEAVE"
    back = await client.post(f"/api/v1/sessions/{sid}/owner",
        json={"toUserId": boss["userId"], "expectedOwnerUserId": eng["userId"]},
        headers=_bearer(boss["token"]))
    assert back.status_code == 200, back.text
    freed = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                headers=_bearer(boss["token"]))
    assert freed.status_code == 204
    async with factory() as db:
        st = (await db.execute(text("SELECT status FROM session_members WHERE session_id=:s AND user_id=:u"),
                               {"s": sid, "u": eng["userId"]})).scalar()
    assert st == "removed"


class Sink:
    def __init__(self): self.calls = []
    async def deliver(self, to, subject, html_body, plain):
        self.calls.append(to); return True, None


@pytest.mark.asyncio
async def test_digest_audit_row_is_asserted(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await global_row(client, eng, enabled=False, start="12:00", end="13:00", email="digest")
    out = await emit(factory, eng, kind="approval")
    assert (await email_of(factory, out["id"]))[0] == "digest"
    sink = Sink()
    from datetime import datetime, UTC
    got = await id_notify.run_digests(factory, datetime(2030, 1, 2, 8, 1, tzinfo=UTC), delivery=sink)
    assert got["sent"] == 1
    rows = await audit_rows(factory, "notification.digest_sent")
    assert len(rows) == 1
    d = json.loads(rows[0]["detail"])
    assert rows[0]["actor_kind"] == "system"
    assert d["teamId"] == eng["teamId"]
    assert d["count"] == 1 and d["channel"] == "email" and d["kinds"] == ["approval"]
    got2 = await id_notify.run_digests(factory, datetime(2030, 1, 2, 9, 1, tzinfo=UTC), delivery=sink)
    assert got2["sent"] == 0
    assert len(await audit_rows(factory, "notification.digest_sent")) == 1
