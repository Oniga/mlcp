import uuid

from tests.conftest import make_article, make_source


async def test_list_articles_basic(client, db_session):
    source = await make_source(db_session)
    await make_article(db_session, source, title="Articol unu")
    await make_article(db_session, source, title="Articol doi")
    await db_session.commit()

    res = await client.get("/articles")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


async def test_filter_by_source_slug(client, db_session):
    source_a = await make_source(db_session, name="Source A", slug="source-a")
    source_b = await make_source(db_session, name="Source B", slug="source-b")
    await make_article(db_session, source_a, title="From A")
    await make_article(db_session, source_b, title="From B")
    await db_session.commit()

    res = await client.get("/articles", params={"source": "source-a"})
    items = res.json()["items"]
    assert [i["title"] for i in items] == ["From A"]


async def test_filter_by_category_bucket(client, db_session):
    source = await make_source(db_session)
    await make_article(db_session, source, title="Politic", category="politica")
    await make_article(db_session, source, title="Sportiv", category="fotbal")
    await db_session.commit()

    res = await client.get("/articles", params={"category": "Politică"})
    items = res.json()["items"]
    assert [i["title"] for i in items] == ["Politic"]


async def test_filter_by_author_partial_match(client, db_session):
    source = await make_source(db_session)
    await make_article(db_session, source, title="A", author="Ion Popescu")
    await make_article(db_session, source, title="B", author="Maria Ionescu")
    await db_session.commit()

    res = await client.get("/articles", params={"author": "Popescu"})
    items = res.json()["items"]
    assert [i["title"] for i in items] == ["A"]


async def test_private_source_visible_only_to_owner(client, db_session):
    guest = (await client.post("/auth/guest")).json()
    headers = {"Authorization": f"Bearer {guest['guest_token']}"}
    me = (await client.get("/auth/me", headers=headers)).json()

    private_source = await make_source(
        db_session, name="Private", slug="private-src", owner_user_id=uuid.UUID(me["id"])
    )
    await make_article(db_session, private_source, title="Private Article")
    await db_session.commit()

    res_anon = await client.get("/articles")
    assert all(item["title"] != "Private Article" for item in res_anon.json()["items"])

    res_owner = await client.get("/articles", headers=headers)
    assert any(item["title"] == "Private Article" for item in res_owner.json()["items"])


async def test_similar_articles_matches_category_or_source_and_excludes_self(client, db_session):
    source_a = await make_source(db_session, name="A", slug="src-a")
    source_b = await make_source(db_session, name="B", slug="src-b")
    target = await make_article(db_session, source_a, title="Target", category="politica")
    await make_article(db_session, source_b, title="Same category", category="politica")
    await make_article(db_session, source_a, title="Same source", category="fotbal")
    await make_article(db_session, source_b, title="Unrelated", category="fotbal")
    await db_session.commit()

    res = await client.get(f"/articles/{target.id}/similar")
    titles = {item["title"] for item in res.json()}
    assert "Target" not in titles
    assert "Same category" in titles
    assert "Same source" in titles
    assert "Unrelated" not in titles


async def test_article_detail_404_for_missing(client):
    res = await client.get(f"/articles/{uuid.uuid4()}")
    assert res.status_code == 404
