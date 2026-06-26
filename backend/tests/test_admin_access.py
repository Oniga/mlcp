from sqlalchemy import select

from app.models.user import User


async def test_admin_endpoint_requires_auth(client):
    res = await client.get("/admin/sources")
    assert res.status_code == 401


async def test_admin_endpoint_rejects_non_admin(client):
    await client.post(
        "/auth/signup", json={"email": "user@example.com", "password": "secret123", "display_name": "User"}
    )
    signin = await client.post("/auth/signin", json={"email": "user@example.com", "password": "secret123"})
    token = signin.json()["access_token"]

    res = await client.get("/admin/sources", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403


async def test_admin_endpoint_allows_admin(client, db_session):
    await client.post(
        "/auth/signup", json={"email": "admin@example.com", "password": "secret123", "display_name": "Admin"}
    )
    signin = await client.post("/auth/signin", json={"email": "admin@example.com", "password": "secret123"})
    token = signin.json()["access_token"]

    user = await db_session.scalar(select(User).where(User.email == "admin@example.com"))
    user.is_admin = True
    await db_session.commit()

    res = await client.get("/admin/sources", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200


async def test_admin_ui_login_rejects_non_admin(client):
    await client.post(
        "/auth/signup", json={"email": "plain@example.com", "password": "secret123", "display_name": "Plain"}
    )
    res = await client.post("/admin-ui/login", data={"email": "plain@example.com", "password": "secret123"})
    assert res.status_code == 200
    assert "admin" in res.text.lower()


async def test_admin_ui_login_rejects_wrong_password(client):
    await client.post(
        "/auth/signup", json={"email": "wrongpw@example.com", "password": "secret123", "display_name": "WrongPw"}
    )
    res = await client.post("/admin-ui/login", data={"email": "wrongpw@example.com", "password": "nope"})
    assert res.status_code == 200
    assert "incorect" in res.text.lower()


async def test_admin_ui_dashboard_redirects_when_logged_out(client):
    res = await client.get("/admin-ui", follow_redirects=False)
    assert res.status_code == 303
    assert res.headers["location"] == "/admin-ui/login"
