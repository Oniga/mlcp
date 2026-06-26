from app.scraping.discovery import truncate_summary


def test_short_text_unchanged():
    assert truncate_summary("Hello world") == "Hello world"


def test_exactly_120_chars_unchanged():
    text = "a" * 120
    assert truncate_summary(text) == text


def test_over_120_chars_never_exceeds_limit():
    # Regression test: a plain slice-and-append-ellipsis used to be able to
    # land at 121 chars when the cut fell right at a word boundary.
    text = "word " * 40  # 200 chars
    result = truncate_summary(text)
    assert len(result) <= 120


def test_over_120_chars_ends_with_ellipsis():
    text = "word " * 40
    result = truncate_summary(text)
    assert result.endswith("…")


def test_breaks_on_word_boundary_when_possible():
    text = "a" * 100 + " " + "b" * 50
    result = truncate_summary(text)
    assert result == "a" * 100 + "…"


def test_no_spaces_falls_back_to_hard_cut():
    text = "a" * 200
    result = truncate_summary(text)
    assert len(result) <= 120
    assert result == "a" * 119 + "…"


def test_leading_space_edge_case_still_bounded():
    # text[:119] starts with a space and has no other space, so the word-break
    # rsplit yields an empty first segment and the explicit `or` fallback
    # (full hard-cut slice) must kick in instead of producing just "…".
    text = " " + "a" * 199
    result = truncate_summary(text)
    assert len(result) <= 120
    assert result != "…"
