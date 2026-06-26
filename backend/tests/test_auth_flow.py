async def test_create_guest_session(client):
    res = await client.post("/auth/guest")
    assert res.status_code == 200
    assert "guest_token" in res.json()


async def test_signup_creates_new_user(client):
    res = await client.post(
        "/auth/signup", json={"email": "alice@example.com", "password": "secret123", "display_name": "Alice"}
    )
    assert res.status_code == 201
    body = res.json()
    assert "access_token" in body
    assert "refresh_token" in body


async def test_signup_duplicate_email_rejected(client):
    payload = {"email": "bob@example.com", "password": "secret123", "display_name": "Bob"}
    await client.post("/auth/signup", json=payload)
    res = await client.post("/auth/signup", json=payload)
    assert res.status_code == 409


async def test_signup_upgrades_existing_guest_in_place(client):
    guest = (await client.post("/auth/guest")).json()
    guest_token = guest["guest_token"]
    guest_me = await client.get("/auth/me", headers={"Authorization": f"Bearer {guest_token}"})
    guest_id = guest_me.json()["id"]

    signup_res = await client.post(
        "/auth/signup",
        json={
            "email": "carol@example.com",
            "password": "secret123",
            "display_name": "Carol",
            "guest_token": guest_token,
        },
    )
    access_token = signup_res.json()["access_token"]
    me_after = await client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_after.json()["id"] == guest_id
    assert me_after.json()["is_guest"] is False


async def test_signin_correct_password(client):
    await client.post(
        "/auth/signup", json={"email": "dave@example.com", "password": "secret123", "display_name": "Dave"}
    )
    res = await client.post("/auth/signin", json={"email": "dave@example.com", "password": "secret123"})
    assert res.status_code == 200
    assert "access_token" in res.json()


async def test_signin_wrong_password_rejected(client):
    await client.post(
        "/auth/signup", json={"email": "erin@example.com", "password": "secret123", "display_name": "Erin"}
    )
    res = await client.post("/auth/signin", json={"email": "erin@example.com", "password": "wrong"})
    assert res.status_code == 401


async def test_signin_unknown_email_rejected(client):
    res = await client.post("/auth/signin", json={"email": "nobody@example.com", "password": "whatever"})
    assert res.status_code == 401


async def test_refresh_issues_new_access_token(client):
    signup = await client.post(
        "/auth/signup", json={"email": "frank@example.com", "password": "secret123", "display_name": "Frank"}
    )
    refresh_token = signup.json()["refresh_token"]
    res = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    assert "access_token" in res.json()


async def test_refresh_with_access_token_rejected(client):
    signup = await client.post(
        "/auth/signup", json={"email": "grace@example.com", "password": "secret123", "display_name": "Grace"}
    )
    access_token = signup.json()["access_token"]
    res = await client.post("/auth/refresh", json={"refresh_token": access_token})
    assert res.status_code == 401


async def test_refresh_with_garbage_token_rejected(client):
    res = await client.post("/auth/refresh", json={"refresh_token": "not-a-token"})
    assert res.status_code == 401


async def test_me_requires_auth(client):
    res = await client.get("/auth/me")
    assert res.status_code == 401


async def test_me_works_for_guest(client):
    guest = (await client.post("/auth/guest")).json()
    res = await client.get("/auth/me", headers={"Authorization": f"Bearer {guest['guest_token']}"})
    assert res.status_code == 200
    body = res.json()
    assert body["is_guest"] is True
    assert body["email"] is None
