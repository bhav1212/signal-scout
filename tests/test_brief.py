from datetime import date
from pathlib import Path

import pytest

from signal_scout.brief import Item, brief
from signal_scout.cli import config, send

CFG = config(Path(__file__).parents[1] / "config/topic.yml")


def test_dedupe_sources_and_compare_adjacent_weeks():
    items = [
        Item(
            "Storage battery sample",
            "https://example.org/1",
            date(2030, 1, 7),
            "arXiv",
            "10.1/example",
        ),
        Item(
            "Renamed work",
            "https://example.org/2",
            date(2030, 1, 8),
            "OpenAlex",
            "https://doi.org/10.1/example",
        ),
        Item("New sodium battery", "https://example.org/3", date(2030, 1, 12), "arXiv"),
        Item(
            "New sodium battery", "https://example.org/4", date(2030, 1, 13), "OpenAlex"
        ),
        Item("Ancient sample", "https://example.org/5", date(2029, 12, 1), "NASA"),
    ]
    md, html = brief(CFG, items, date(2030, 1, 14))
    assert "1 current and 1 previous" in md and "Storage materials: 1 to 1" in md
    assert "arXiv: previous 1 to 1, current 1 to 1" in md
    assert "OpenAlex: previous 0 to 0, current 2 to 0" in html
    assert "NASA" not in md
    assert "sodium" in md and "Ancient" not in md and "example.org/3" in html


def test_links_and_markup_are_not_executable():
    items = [
        Item("<img> battery", "https://example.org/1", date(2030, 1, 1), "Example"),
        Item("bad link", "javascript:ignored", date(2030, 1, 1), "Example"),
    ]
    md, html = brief(CFG, items, date(2030, 1, 1))
    assert "<img>" not in html and "bad link" not in md and "&lt;img&gt;" in html


def test_no_mail_without_explicit_configuration(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    with pytest.raises(ValueError, match="Configure"):
        send("Example")


def test_empty_coverage():
    md, _ = brief(CFG, [], date(2030, 1, 14))
    assert "No valid records retrieved." in md
