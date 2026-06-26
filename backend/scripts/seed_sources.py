import asyncio

from sqlalchemy.dialects.postgresql import insert

from app.db.session import async_session_factory
from app.models.source import Source

# Curated, global sources (owner_user_id stays NULL). All confirmed to serve a working
# RSS/Atom feed as of 2026-06-24. scrape_strategy is "rss" everywhere: title/summary/
# thumbnail/author/category all come straight from the feed entry itself, no page fetch
# (MLCP only ever shows a short snippet + a link to the original source, never full text).
CURATED_SOURCES = [
    {"name": "HotNews", "slug": "hotnews", "homepage_url": "https://www.hotnews.ro/", "rss_url": "https://www.hotnews.ro/rss", "category_default": "general"},
    {"name": "Digi24", "slug": "digi24", "homepage_url": "https://www.digi24.ro/", "rss_url": "https://www.digi24.ro/rss", "category_default": "general"},
    {"name": "G4Media", "slug": "g4media", "homepage_url": "https://www.g4media.ro/", "rss_url": "https://www.g4media.ro/feed", "category_default": "general"},
    {"name": "Adevărul", "slug": "adevarul", "homepage_url": "https://adevarul.ro/", "rss_url": "https://adevarul.ro/rss/", "category_default": "general"},
    {"name": "Gândul", "slug": "gandul", "homepage_url": "https://www.gandul.ro/", "rss_url": "https://www.gandul.ro/feed", "category_default": "general"},
    {"name": "Antena 3", "slug": "antena3", "homepage_url": "https://www.antena3.ro/", "rss_url": "https://www.antena3.ro/rss", "category_default": "general"},
    {"name": "Mediafax", "slug": "mediafax", "homepage_url": "https://www.mediafax.ro/", "rss_url": "https://www.mediafax.ro/rss", "category_default": "general"},
    {"name": "News.ro", "slug": "news-ro", "homepage_url": "https://www.news.ro/", "rss_url": "https://www.news.ro/rss", "category_default": "general"},
    {"name": "Aktual24", "slug": "aktual24", "homepage_url": "https://www.aktual24.ro/", "rss_url": "https://www.aktual24.ro/feed", "category_default": "general"},
    {"name": "StiriPeSurse", "slug": "stiripesurse", "homepage_url": "https://www.stiripesurse.ro/", "rss_url": "https://www.stiripesurse.ro/feed", "category_default": "general"},
    {"name": "România TV", "slug": "romaniatv", "homepage_url": "https://www.romaniatv.net/", "rss_url": "https://www.romaniatv.net/rss", "category_default": "general"},
    {"name": "Știrile ProTV", "slug": "stirileprotv", "homepage_url": "https://stirileprotv.ro/", "rss_url": "https://stirileprotv.ro/rss/", "category_default": "general"},
    {"name": "Observator News", "slug": "observatornews", "homepage_url": "https://www.observatornews.ro/", "rss_url": "https://www.observatornews.ro/rss", "category_default": "general"},
    {"name": "Jurnalul", "slug": "jurnalul", "homepage_url": "https://jurnalul.ro/", "rss_url": "https://jurnalul.ro/rss", "category_default": "general"},
    {"name": "Cotidianul", "slug": "cotidianul", "homepage_url": "https://www.cotidianul.ro/", "rss_url": "https://www.cotidianul.ro/feed", "category_default": "general"},
    {"name": "Libertatea", "slug": "libertatea", "homepage_url": "https://www.libertatea.ro/", "rss_url": "https://www.libertatea.ro/rss", "category_default": "general"},
    {"name": "DC News", "slug": "dcnews", "homepage_url": "https://www.dcnews.ro/", "rss_url": "https://www.dcnews.ro/feed", "category_default": "general"},
    {"name": "BZI", "slug": "bzi", "homepage_url": "https://www.bzi.ro/", "rss_url": "https://www.bzi.ro/feed", "category_default": "general"},
    {"name": "SpotMedia", "slug": "spotmedia", "homepage_url": "https://spotmedia.ro/", "rss_url": "https://spotmedia.ro/feed", "category_default": "general"},
    {"name": "Cancan", "slug": "cancan", "homepage_url": "https://www.cancan.ro/", "rss_url": "https://www.cancan.ro/feed", "category_default": "lifestyle"},
    {"name": "Ziarul Financiar", "slug": "zf", "homepage_url": "https://www.zf.ro/", "rss_url": "https://www.zf.ro/rss", "category_default": "business"},
    {"name": "Economica.net", "slug": "economica", "homepage_url": "https://www.economica.net/", "rss_url": "https://www.economica.net/feed", "category_default": "business"},
    {"name": "Profit.ro", "slug": "profit", "homepage_url": "https://www.profit.ro/", "rss_url": "https://www.profit.ro/rss", "category_default": "business"},
    {"name": "Money.ro", "slug": "money", "homepage_url": "https://www.money.ro/", "rss_url": "https://www.money.ro/rss", "category_default": "business"},
    {"name": "StartupCafe", "slug": "startupcafe", "homepage_url": "https://www.startupcafe.ro/", "rss_url": "https://www.startupcafe.ro/rss", "category_default": "business"},
    {"name": "Curs de Guvernare", "slug": "cursdeguvernare", "homepage_url": "https://www.cursdeguvernare.ro/", "rss_url": "https://www.cursdeguvernare.ro/feed", "category_default": "business"},
    {"name": "Sport.ro", "slug": "sport-ro", "homepage_url": "https://www.sport.ro/", "rss_url": "https://www.sport.ro/rss", "category_default": "sport"},
    {"name": "Gazeta Sporturilor", "slug": "gsp", "homepage_url": "https://www.gsp.ro/", "rss_url": "https://www.gsp.ro/rss.xml", "category_default": "sport"},
    {"name": "ProSport", "slug": "prosport", "homepage_url": "https://www.prosport.ro/", "rss_url": "https://www.prosport.ro/rss", "category_default": "sport"},
    {"name": "Digisport", "slug": "digisport", "homepage_url": "https://www.digisport.ro/", "rss_url": "https://www.digisport.ro/rss", "category_default": "sport"},
    {"name": "Fanatik", "slug": "fanatik", "homepage_url": "https://fanatik.ro/", "rss_url": "https://fanatik.ro/feed", "category_default": "sport"},
    {"name": "Recorder", "slug": "recorder", "homepage_url": "https://recorder.ro/", "rss_url": "https://recorder.ro/feed", "category_default": "investigative"},
    {"name": "Context.ro", "slug": "context", "homepage_url": "https://context.ro/", "rss_url": "https://context.ro/feed", "category_default": "investigative"},
    {"name": "Scena9", "slug": "scena9", "homepage_url": "https://www.scena9.ro/", "rss_url": "https://www.scena9.ro/feed", "category_default": "culture"},
    {"name": "Edupedu", "slug": "edupedu", "homepage_url": "https://www.edupedu.ro/", "rss_url": "https://www.edupedu.ro/feed", "category_default": "education"},
    {"name": "Pagina de Media", "slug": "paginademedia", "homepage_url": "https://www.paginademedia.ro/", "rss_url": "https://www.paginademedia.ro/feed", "category_default": "media"},
    {"name": "Biziday", "slug": "biziday", "homepage_url": "https://www.biziday.ro/", "rss_url": "https://www.biziday.ro/feed", "category_default": "general"},
    {"name": "Unica", "slug": "unica", "homepage_url": "https://www.unica.ro/", "rss_url": "https://www.unica.ro/feed", "category_default": "lifestyle"},
    {"name": "CSID", "slug": "csid", "homepage_url": "https://www.csid.ro/", "rss_url": "https://www.csid.ro/feed", "category_default": "lifestyle"},
    {"name": "Playtech", "slug": "playtech", "homepage_url": "https://playtech.ro/", "rss_url": "https://playtech.ro/feed", "category_default": "lifestyle"},
    {"name": "Kanal D", "slug": "kanald", "homepage_url": "https://www.kanald.ro/", "rss_url": "https://www.kanald.ro/rss", "category_default": "lifestyle"},
]

# Permanent canary: deliberately unreachable, exercises scrape_runs.status="failed" logging
# and gives the admin monitoring page (Phase 4) something real to show as erroring.
TEST_SOURCES = [
    {
        "name": "MLCP Test Broken Source",
        "slug": "test-broken-source",
        "homepage_url": "https://this-domain-does-not-exist-mlcp-test.example.invalid/",
        "rss_url": "https://this-domain-does-not-exist-mlcp-test.example.invalid/rss",
        "scrape_strategy": "rss",
        "category_default": None,
    },
]


async def seed() -> None:
    async with async_session_factory() as db:
        for data in [*CURATED_SOURCES, *TEST_SOURCES]:
            data.setdefault("scrape_strategy", "rss")
            stmt = (
                insert(Source)
                .values(**data)
                .on_conflict_do_update(
                    index_elements=["slug"],
                    index_where=Source.owner_user_id.is_(None),
                    set_=data,
                )
            )
            await db.execute(stmt)
        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed())
