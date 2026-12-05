import pytest
from starlette.testclient import TestClient
from harness_identity.models import Team, TeamMember
from tests.test_auth_verification import otp_app  # noqa: F401  (fixture)

pytestmark = pytest.mark.filterwarnings("ignore")


def test_multi_team_user_cannot_finish_otp_login(otp_app):
    app, sent = otp_app
    with TestClient(app) as c:
        c.post("/api/v1/auth/request-login", json={"email": "multi@example.com"})
        ok = c.post("/api/v1/auth/verify-otp", json={"email": "multi@example.com", "code": sent[-1][1]})
        assert ok.status_code == 200
        uid = ok.json()["principal"]["userId"]

        async def add_second_team():
            async with app.state.session_factory() as db:
                t = Team(name="second")
                db.add(t)
                await db.flush()
                db.add(TeamMember(team_id=t.id, user_id=uid, display_name="m", role="admin"))
                await db.commit()

        c.portal.call(add_second_team)
        c.post("/api/v1/auth/request-login", json={"email": "multi@example.com"})
        code = sent[-1][1]
        r = c.post("/api/v1/auth/verify-otp", json={"email": "multi@example.com", "code": code})
        print("verify-otp multi-team ->", r.status_code, r.text)
        again = c.post("/api/v1/auth/verify-otp", json={"email": "multi@example.com", "code": code})
        print("same code again ->", again.status_code, again.text)
        legacy = c.post("/api/v1/auth/login", json={"email": "multi@example.com", "teamId": "x"})
        print("legacy /auth/login ->", legacy.status_code, legacy.text[:120])
        assert r.status_code == 409
