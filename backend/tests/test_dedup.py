from app.scraping.dedup import canonicalize_url, url_hash


def test_forces_https():
    assert canonicalize_url("http://example.com/path").startswith("https://")


def test_strips_www():
    assert "www." not in canonicalize_url("https://www.example.com/path")


def test_lowercases_domain():
    assert canonicalize_url("https://EXAMPLE.com/Path").startswith("https://example.com")


def test_strips_trailing_slash():
    assert canonicalize_url("https://example.com/path/") == canonicalize_url("https://example.com/path")


def test_root_path_keeps_single_slash():
    assert canonicalize_url("https://example.com") == canonicalize_url("https://example.com/")


def test_strips_tracking_params():
    with_tracking = canonicalize_url("https://example.com/path?utm_source=x&id=5")
    without_tracking = canonicalize_url("https://example.com/path?id=5")
    assert with_tracking == without_tracking


def test_strips_fbclid_and_gclid():
    assert canonicalize_url("https://example.com/p?fbclid=abc") == canonicalize_url("https://example.com/p")
    assert canonicalize_url("https://example.com/p?gclid=abc") == canonicalize_url("https://example.com/p")


def test_sorts_remaining_query_params():
    a = canonicalize_url("https://example.com/path?b=2&a=1")
    b = canonicalize_url("https://example.com/path?a=1&b=2")
    assert a == b


def test_equivalent_urls_produce_same_hash():
    a = url_hash("https://www.example.com/path/?utm_source=newsletter")
    b = url_hash("http://EXAMPLE.com/path")
    assert a == b


def test_different_paths_produce_different_hashes():
    assert url_hash("https://example.com/a") != url_hash("https://example.com/b")


def test_hash_is_sha256_hex_digest():
    digest = url_hash("https://example.com/a")
    assert len(digest) == 64
    int(digest, 16)
