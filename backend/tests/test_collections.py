import uuid

from tests.conftest import make_article, make_source


async def test_favorite_add_list_remove(client, db_session):
    source = await make_source(db_session)
    article = await make_article(db_session, source)
    await db_session.commit()

    guest = (await client.post("/auth/guest")).json()
    headers = {"Authorization": f"Bearer {guest['guest_token']}"}

    res = await client.post(f"/favorites/{article.id}", headers=headers)
    assert res.status_code == 201
    assert res.json()["active"] is True

    res = await client.get("/favorites/ids", headers=headers)
    assert str(article.id) in res.json()

    res = await client.get(f"/favorites/{article.id}", headers=headers)
    assert res.json()["active"] is True

    res = await client.delete(f"/favorites/{article.id}", headers=headers)
    assert res.json()["active"] is False

    res = await client.get("/favorites/ids", headers=headers)
    assert res.json() == []


async def test_favorite_add_is_idempotent(client, db_session):
    source = await make_source(db_session)
    article = await make_article(db_session, source)
    await db_session.commit()

    guest = (await client.post("/auth/guest")).json()
    headers = {"Authorization": f"Bearer {guest['guest_token']}"}

    await client.post(f"/favorites/{article.id}", headers=headers)
    await client.post(f"/favorites/{article.id}", headers=headers)

    res = await client.get("/favorites/ids", headers=headers)
    assert len(res.json()) == 1


async def test_favorites_require_auth(client, db_session):
    source = await make_source(db_session)
    article = await make_article(db_session, source)
    await db_session.commit()

    res = await client.post(f"/favorites/{article.id}")
    assert res.status_code == 401


async def test_favorite_missing_article_404(client):
    guest = (await client.post("/auth/guest")).json()
    headers = {"Authorization": f"Bearer {guest['guest_token']}"}
    res = await client.post(f"/favorites/{uuid.uuid4()}", headers=headers)
    assert res.status_code == 404


async def test_saved_isolated_between_users(client, db_session):
    source = await make_source(db_session)
    article = await make_article(db_session, source)
    await db_session.commit()

    guest_a = (await client.post("/auth/guest")).json()
    guest_b = (await client.post("/auth/guest")).json()
    headers_a = {"Authorization": f"Bearer {guest_a['guest_token']}"}
    headers_b = {"Authorization": f"Bearer {guest_b['guest_token']}"}

    await client.post(f"/saved/{article.id}", headers=headers_a)

    res_a = await client.get("/saved/ids", headers=headers_a)
    res_b = await client.get("/saved/ids", headers=headers_b)
    assert str(article.id) in res_a.json()
    assert res_b.json() == []
