"""Buckets the ~280 raw, free-text RSS categories (one taxonomy per source,
inconsistent casing/diacritics) into a small fixed set of display categories.

Computed at query time from the raw `articles.category` strings — no schema
change/migration needed, and new raw tags from future sources fall into
"Altele" automatically instead of silently growing the filter dropdown.
"""

import re
import unicodedata

OTHER_CATEGORY = "Altele"

# Display order for the filter dropdown (independent of matching priority below).
CATEGORY_DISPLAY_ORDER = [
    "Actualitate",
    "Politică",
    "Economie",
    "Sport",
    "Externe",
    "Sănătate",
    "Educație",
    "Cultură și media",
    "Lifestyle",
    "Auto și tehnologie",
]

# Matching priority: checked top to bottom, first bucket with a hit wins.
# More specific buckets are listed before generic ones (e.g. Sport before
# Externe, so "Fotbal internațional" doesn't get stolen by "internațional";
# Educație before Actualitate, so "Evaluare Națională" doesn't get stolen by
# the generic "național" stem).
_BUCKET_KEYWORDS: dict[str, list[str]] = {
    "Educație": [
        "educat", "scoala", "evaluare national", "bacalaureat", "liceu",
        "gradinit", "profesori", "admitere", "parinti", "elev", "student",
        "cooledu",
    ],
    "Sport": [
        "sport", "fotbal", "liga", "tenis", "baschet", "handbal", "volei",
        "atletism", "box", "polo", "fcsb", "rapid bucuresti", "olimpic",
        "campionat", "mondial", "bundesliga", "premier league", "la liga",
        "serie a", "ligue 1", "champions league", "conference league",
        "europa league", "gimnastica", "natatie", "wta", "messi",
        "pariuri sportiv", "formula", "frf", "stranieri", "fotbalist", "cm",
        "f 1", "superliga",
    ],
    "Politică": [
        "politic", "guvern", "parlament", "senat", "psd", "pnl", "usr",
        "ccr", "partid", "alegeri", "presedint", "ministru", "justiti",
        "nicusor dan", "grindeanu", "nazare", "predoiu", "petre roman",
        "kovesi",
    ],
    "Economie": [
        "econom", "finan", "banc", "burs", "fiscal", "buget", "afacer",
        "business", "compani", "retail", "tax", "anaf", "bnr", "investi",
        "piata de capital", "profit", "imobiliare", "constructii",
        "eurostat", "money", "bani", "salar", "pret",
    ],
    "Externe": [
        "extern", "international", "ucraina", "rusia", "mapamond", "nato",
        "vatican", "ungaria", "bulgaria", "grecia", "china", "argentina",
        "irak", "ambasada", "comisia europeana", "parlamentul european",
        "zona euro", "in lume", "strain", "sua",
    ],
    "Sănătate": [
        "sanatate", "medical", "spital", "terapii complementare",
    ],
    "Cultură și media": [
        "cultura", "media", "carte", "film", "muzica", "teatru", "arta",
        "istorie", "editorial", "festival", "divertisment", "spectacol",
        "filosofie",
    ],
    "Lifestyle": [
        "lifestyle", "horoscop", "calatorii", "familie", "casa", "gradina",
        "animale", "timp liber", "monden", "vip", "astro", "viata", "life",
    ],
    "Auto și tehnologie": [
        "auto", "tehnolog", "tech", "calculatoare", "smartphone", "gaming",
        "esport", "it c",
    ],
    "Actualitate": [
        "general", "stiri", "actualitate", "news", "national", "local",
        "eveniment", "observator", "articole", "opinii", "analize",
        "dezbatere", "exclusiv", "video", "social", "divers", "comunicat",
        "featured", "statistici", "explicativ", "vremea", "meteo",
        "informatii utile", "la obiect", "breaking", "societat",
    ],
}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    no_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    spaced = re.sub(r"[^a-z0-9]+", " ", no_marks.lower())
    return re.sub(r"\s+", " ", spaced).strip()


def categorize(raw_category: str | None) -> str:
    """Maps a raw, source-specific category tag to one of the fixed display buckets."""
    if not raw_category:
        return OTHER_CATEGORY
    normalized = _normalize(raw_category)
    if not normalized:
        return OTHER_CATEGORY
    tokens = set(normalized.split())
    for bucket, keywords in _BUCKET_KEYWORDS.items():
        for keyword in keywords:
            if " " in keyword:
                if keyword in normalized:
                    return bucket
            elif any(token.startswith(keyword) for token in tokens):
                return bucket
    return OTHER_CATEGORY


def split_by_bucket(raw_values: list[str | None]) -> dict[str, list[str | None]]:
    """Groups raw category values (as found in the DB) by their display bucket."""
    buckets: dict[str, list[str | None]] = {}
    for raw in raw_values:
        buckets.setdefault(categorize(raw), []).append(raw)
    return buckets
