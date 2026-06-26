import hashlib
from urllib.parse import urlsplit, urlunsplit

_TRACKING_PREFIXES = ("utm_", "fbclid", "gclid", "ref", "mc_cid", "mc_eid")


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    scheme = "https"
    netloc = parts.netloc.lower().removeprefix("www.")
    path = parts.path.rstrip("/") or "/"
    kept_params = [
        p for p in parts.query.split("&") if p and not p.split("=")[0].lower().startswith(_TRACKING_PREFIXES)
    ]
    query = "&".join(sorted(kept_params))
    return urlunsplit((scheme, netloc, path, query, ""))


def url_hash(url: str) -> str:
    return hashlib.sha256(canonicalize_url(url).encode("utf-8")).hexdigest()
