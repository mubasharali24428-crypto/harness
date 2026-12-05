import pytest
from sqlalchemy import text
from starlette.testclient import TestClient
from harness_identity.models import TeamMember, User
from harness_identity.models import Role as DbRole
from tests.test_auth_verification import otp_app  # noqa: F401  (fixture)

pytestmark = pytest.mark.filterwarnings("ignore")

OWNER = "mp-owner@reseat.test"
TARGET = "mp-target@reseat.test"
TWO = "mp-two@reseat.test"
TWO_OWNER = "mp-two-owner@reseat.test"

# Subset of section1/migrations/0041_sessions.sql; schema setup ONLY.
_DDL = [
    """CREATE TABLE IF NOT EXISTS collab_sessions (
        id VARCHAR(36) PRIMARY KEY, team_id VARCHAR(36) NOT NULL, workspace_id VARCHAR(36),
        title VARCHAR(120) NOT NULL, description VARCHAR(1000) NOT NULL DEFAULT '',
        owner_user_id VARCHAR(36) NOT NULL, leader_user_id VARCHAR(36),
        state VARCHAR(16) NOT NULL DEFAULT 'active', state_reason VARCHAR(500),
        version INTEGER NOT NULL DEFAULT 1, retention_days INTEGER NOT NULL DEFAULT 30,
        template_name VARCHAR(80), template_version INTEGER, client_request_id VARCHAR(64),
        created_at TIMESTAMPTZ NOT NULL, updated_at TIMESTAMPTZ NOT NULL,
        deleted_at TIMESTAMPTZ, purge_after TIMESTAMPTZ, purged_at TIMESTAMPTZ)""",
    """CREATE TABLE IF NOT EXISTS session_members (
        id VARCHAR(36) PRIMARY KEY,
        session_id VARCHAR(36) NOT NULL REFERENCES collab_sessions (id) ON DELETE CASCADE,
        kind VARCHAR(8) NOT NULL DEFAULT 'user', user_id VARCHAR(36), agent_id VARCHAR(80),
        role VARCHAR(16) NOT NULL DEFAULT 'participant',
        display_name VARCHAR(200) NOT NULL, status VARCHAR(16) NOT NULL DEFAULT 'active',
        added_by VARCHAR(36), joined_at TIMESTAMPTZ NOT NULL, left_at TIMESTAMPTZ)""",
]


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


async def _schema(app):
    async with app.state.session_factory() as db:
        for statement in _DDL:
            await db.execute(text(statement))
        await db.commit()


async def _seed_member(app, team_id, email):
    """DB-assisted SCHEMA/SETUP: no route joins a user who has no token yet."""
    async with app.state.session_factory() as db:
        user = User(email=email, name=email.split("@")[0])
        db.add(user)
        await db.flush()
        db.add(
            TeamMember(
                team_id=team_id,
                user_id=user.id,
                display_name=user.name,
                role=DbRole.ADMIN.value,
                member_type="human",
            )
        )
        await db.commit()
        return user.id


def _otp(c, sent, email):
    asked = c.post("/api/v1/auth/request-login", json={"email": email})
    assert asked.status_code == 200, asked.text
    code = sent[-1][1]
    return c.post("/api/v1/auth/verify-otp", json={"email": email, "code": code})


def _session_rows(c, token, sid):
    r = c.get(f"/api/v1/sessions/{sid}/members", headers=_bearer(token))
    assert r.status_code == 200, r.text
    return r.json()["items"]


def test_mp_otp_reseat_route_only(otp_app):
    app, sent = otp_app
    with TestClient(app) as c:
        c.portal.call(_schema, app)

        target = _otp(c, sent, TARGET)
        assert target.status_code == 200, target.text
        token1 = target.json()["token"]
        own_team = target.json()["principal"]["teamId"]
        uid1 = target.json()["principal"]["userId"]
        print(f"tok1={token1[:8]}")

        owner = _otp(c, sent, OWNER)
        assert owner.status_code == 200, owner.text
        owner_token = owner.json()["token"]
        shared_team = owner.json()["principal"]["teamId"]

        helper_uid = c.portal.call(_seed_member, app, own_team, "mp-helper@reseat.test")
        helper = _otp(c, sent, "mp-helper@reseat.test")
        assert helper.status_code == 200, helper.text
        helper_token = helper.json()["token"]
        print("SETUP db-assisted: seeded User + TeamMember(admin) via ORM for a second admin; "
              "closest real route POST /api/v1/teams/{id}/invites + POST /api/v1/invites/redeem "
              "needs a token before first login")

        invite = c.post(
            f"/api/v1/teams/{shared_team}/invites",
            headers=_bearer(owner_token),
            json={"email": TARGET, "role": "admin"},
        )
        assert invite.status_code == 201, invite.text
        joined = c.post(
            "/api/v1/invites/redeem",
            headers=_bearer(token1),
            json={"token": invite.json()["token"], "email": TARGET},
        )
        assert joined.status_code == 200, joined.text
        print(f"join shared team (route) -> {joined.status_code}")

        created = c.post(
            "/api/v1/sessions", headers=_bearer(owner_token), json={"title": "reseat probe"}
        )
        assert created.status_code == 201, created.text
        sid = created.json()["id"]
        added = c.post(
            f"/api/v1/sessions/{sid}/members",
            headers=_bearer(owner_token),
            json={"userId": uid1, "role": "participant"},
        )
        assert added.status_code == 201, added.text
        old_id = added.json()["memberId"]
        print(f"session add (route) -> {added.status_code} memberId={old_id}")

        removed = c.delete(
            f"/api/v1/teams/{shared_team}/members/{uid1}", headers=_bearer(owner_token)
        )
        assert removed.status_code == 204, removed.text
        print(f"team removal from shared team (route) -> {removed.status_code}")

        invite_back = c.post(
            f"/api/v1/teams/{shared_team}/invites",
            headers=_bearer(owner_token),
            json={"email": TARGET, "role": "admin"},
        )
        assert invite_back.status_code == 201, invite_back.text
        back = c.post(
            "/api/v1/invites/redeem",
            headers=_bearer(token1),
            json={"token": invite_back.json()["token"], "email": TARGET},
        )
        print(f"add-back to shared team (route) -> {back.status_code} {back.text}")
        assert back.status_code == 200, back.text

        revoked = c.delete(
            f"/api/v1/teams/{own_team}/members/{uid1}", headers=_bearer(helper_token)
        )
        assert revoked.status_code == 204, revoked.text
        assert helper_uid
        print(f"team removal from own team (route, kills token 1) -> {revoked.status_code}")

        me1 = c.get("/api/v1/me", headers=_bearer(token1))
        print(f"(a) token1 GET /api/v1/me -> {me1.status_code}")
        assert me1.status_code == 401, me1.text

        second = _otp(c, sent, TARGET)
        assert second.status_code == 200, second.text
        token2 = second.json()["token"]
        uid2 = second.json()["principal"]["userId"]
        print(f"re-login verify-otp -> {second.status_code} userId={uid2}")

        me2 = c.get("/api/v1/me", headers=_bearer(token2))
        body2 = me2.json() if me2.status_code == 200 else {}
        print(f"(b) token2 GET /api/v1/me -> {me2.status_code} "
              f"userId={body2.get('userId')} same_as_token1={body2.get('userId') == uid1}")
        assert me2.status_code == 200, me2.text
        assert body2["userId"] == uid1
        assert body2["teamId"] == shared_team

        before = [m for m in _session_rows(c, token2, sid) if m.get("userId") == uid1]
        before_state = before[0]["status"] if before else "ABSENT"
        re_add = c.post(
            f"/api/v1/sessions/{sid}/members",
            headers=_bearer(token2),
            json={"userId": uid1, "role": "participant"},
        )
        print(f"(c) re-add same session with token2 -> {re_add.status_code} {re_add.text}")
        assert re_add.status_code in (200, 201), re_add.text
        after = [m for m in _session_rows(c, token2, sid) if m.get("userId") == uid1]
        after_state = after[0]["status"] if after else "ABSENT"
        print(f"    old row id={old_id} state={before_state}; "
              f"returned row id={re_add.json()['memberId']} state={after_state}")

        roster = _session_rows(c, token2, sid)
        mine = [m for m in roster if m.get("userId") == uid1]
        print(f"(d) session roster -> total={len(roster)} target_entries={len(mine)}")
        assert len(mine) == 1


def test_mp_single_team_login_still_200(otp_app):
    app, sent = otp_app
    with TestClient(app) as c:
        c.portal.call(_schema, app)
        r = _otp(c, sent, "mp-single@reseat.test")
        print(f"single-team verify-otp -> {r.status_code}")
        assert r.status_code == 200, r.text
        assert r.json()["principal"]["role"] == "admin"


def test_mp_two_team_token_attempts(otp_app):
    app, sent = otp_app
    with TestClient(app) as c:
        c.portal.call(_schema, app)

        owner = _otp(c, sent, TWO_OWNER)
        assert owner.status_code == 200, owner.text
        team_b = owner.json()["principal"]["teamId"]

        first = _otp(c, sent, TWO)
        assert first.status_code == 200, first.text
        token_a = first.json()["token"]
        team_a = first.json()["principal"]["teamId"]

        invite = c.post(
            f"/api/v1/teams/{team_b}/invites",
            headers=_bearer(owner.json()["token"]),
            json={"email": TWO, "role": "engineer"},
        )
        assert invite.status_code == 201, invite.text
        joined = c.post(
            "/api/v1/invites/redeem",
            headers=_bearer(token_a),
            json={"token": invite.json()["token"], "email": TWO},
        )
        assert joined.status_code == 200, joined.text
        print(f"two-team setup redeem -> {joined.status_code}")

        conflict = _otp(c, sent, TWO)
        print(f"two-team verify-otp -> {conflict.status_code} {conflict.text}")
        assert conflict.status_code == 409, conflict.text
        replay = c.post(
            "/api/v1/auth/verify-otp",
            json={"email": TWO, "code": sent[-1][1]},
        )
        print(f"same code again -> {replay.status_code} {replay.text}")
        assert replay.status_code == 401, replay.text
        legacy = c.post(
            "/api/v1/auth/login", json={"email": TWO, "teamId": team_a}
        )
        print(f"legacy /auth/login (teamId) -> {legacy.status_code} {legacy.text[:120]}")
        assert legacy.status_code == 403, legacy.text

        attempts = []
        fresh = _otp(c, sent, TWO)
        attempts.append(("1 otp again (request-login+verify-otp)", fresh.status_code, fresh.text))
        no_team = c.post("/api/v1/auth/login", json={"email": TWO})
        attempts.append(("2 legacy /auth/login no teamId", no_team.status_code, no_team.text))
        sso_start = c.post(
            "/api/v1/auth/sso/start",
            json={"teamId": team_a, "redirectUri": "http://localhost/cb"},
        )
        attempts.append(("3 POST /api/v1/auth/sso/start", sso_start.status_code, sso_start.text))
        sso_complete = c.post(
            "/api/v1/auth/sso/complete",
            json={
                "teamId": team_a,
                "code": "not-a-real-code",
                "state": "not-a-real-state-0123456789",
                "redirectUri": "http://localhost/cb",
            },
        )
        attempts.append(("4 POST /api/v1/auth/sso/complete", sso_complete.status_code,
                         sso_complete.text))
        held = c.get("/api/v1/me", headers=_bearer(token_a))
        attempts.append(("5 pre-existing tokenA GET /api/v1/me (context, not a new token)",
                         held.status_code, held.text))
        for label, status, body in attempts:
            print(f"attempt {label} -> {status} {body[:200]}")
        assert all(status in (401, 403, 404, 400, 409, 200) for _, status, _ in attempts)
        assert attempts[0][1] == 409
        assert attempts[1][1] == 403