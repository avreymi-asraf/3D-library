"""The adapters read answers of the shape each site really sent on 2026-12-09.

The files in tests/answers are cut-down copies of those answers. These tests do not
call the sites; `uv run modellib check` does that.
"""

import json
from pathlib import Path

import pytest

from modellib import find as find_module
from modellib.sites import SITES, makerworld, printables, site_of, thangs
from modellib.sites.base import Hit, SiteError

ANSWERS = Path(__file__).parent / "answers"


def answer(name):
    return json.loads((ANSWERS / name).read_text(encoding="utf-8"))


def test_printables_search(monkeypatch):
    monkeypatch.setattr(printables, "call", lambda *a, **k: answer("printables_search.json"))
    hits, total = printables.search("cable clip")
    assert total == 2917
    first, second = hits
    assert first.url == "https://www.printables.com/model/359285-klamma-locking-cable-clip"
    assert (first.likes, first.downloads, first.makes, first.rating) == (17217, 43176, 381, 4.9)
    assert first.author == "FH" and first.published == "2026-05-23" and first.free is True
    assert first.image.startswith("https://media.printables.com/media/prints/")
    assert second.free is False and second.image is None


def test_printables_page(monkeypatch):
    monkeypatch.setattr(printables, "call", lambda *a, **k: answer("printables_model.json"))
    card = printables.page("https://www.printables.com/de/model/359285-klamma-locking-cable-clip")
    assert card["license"] == "CC-BY-SA"
    assert "KLIPPT & more." in card["description"] and "<" not in card["description"]
    assert [f["kind"] for f in card["files"]] == ["model", "model", "gcode"]
    assert card["file_types"] == ["f3d", "gcode", "stl"]
    assert card["author_print"]["hours"] == 2.96


def test_printables_error(monkeypatch):
    monkeypatch.setattr(printables, "call", lambda *a, **k: {"errors": [{"message": "Cannot query field"}]})
    with pytest.raises(SiteError, match="rejected the query"):
        printables.search("x")


def test_makerworld_search(monkeypatch):
    monkeypatch.setattr(makerworld, "call", lambda *a, **k: answer("makerworld_search.json"))
    hits, total = makerworld.search("cable clip")
    assert total == 3260
    hit = hits[0]
    assert hit.url == "https://makerworld.com/en/models/438261-cable-clips-a1-a1-mini-without-ams"
    assert (hit.likes, hit.downloads, hit.makes) == (10978, 50699, 21964)
    assert hit.file_types == ["stp"] and hit.license == "Standard Digital File License"


def test_makerworld_blocked_answer(monkeypatch):
    monkeypatch.setattr(makerworld, "call", lambda *a, **k: {"total": 50, "hits": []})
    with pytest.raises(SiteError, match="bot filter"):
        makerworld.search("x")


def test_makerworld_page(monkeypatch):
    monkeypatch.setattr(makerworld, "call", lambda *a, **k: answer("makerworld_model.json"))
    card = makerworld.page("https://makerworld.com/en/models/438261-cable-clips#profileId-70192642")
    first, second = card["print_profiles"]
    assert (first["made_for"], first["minutes"], first["grams"], first["colors"]) == ("A1 mini", 9, 1, 1)
    assert first["rating"] == 4.91 and first["ratings"] == 3648
    assert second["materials"] == ["PETG", "PLA"]
    assert card["max_colors"] == 5  # more than the 4 toolheads of the U1
    assert card["summary"] == "The simplest clip for connecting cables. Compact design."
    assert card["category"] == "3D Printer / 3D Printer Accessories"


def test_thangs_search(monkeypatch):
    monkeypatch.setattr(thangs, "call", lambda *a, **k: answer("thangs_search.json"))
    hits, total = thangs.search("cable clip")
    assert total == 600
    assert hits[0].free is False and hits[0].note == "members only on Thangs"
    assert hits[1].free is True and hits[1].image is None and hits[1].likes == 72


def test_thangs_page(monkeypatch):
    monkeypatch.setattr(thangs, "call", lambda *a, **k: answer("thangs_model.json"))
    card = thangs.page("https://thangs.com/m/1034384")
    assert card["file_types"] == ["stl"] and len(card["files"]) == 2
    assert card["files"][0]["kb"] == 198 and card["published"] == "2024-03-22"


def test_links_find_their_site():
    assert site_of("https://www.printables.com/model/3161-3d-benchy") is printables
    assert site_of("https://makerworld.com/en/models/438261") is makerworld
    assert site_of("https://thangs.com/designer/K2_Kevin/3d-model/Clip-1034384") is thangs
    assert site_of("https://github.com/nasa/NASA-3D-Resources").NAME == "github"
    assert site_of("https://www.thingiverse.com/thing:763622").NAME == "thingiverse"
    assert site_of("https://example.com/model/1") is None


def test_find_merges_and_reports_failures(monkeypatch):
    def fake(name, hits=None, error=None):
        def search(query, limit=10, sort="relevant"):
            if error:
                raise SiteError(error)
            return hits, len(hits)
        return search

    a = [Hit("printables", "1", "Cable Clip", "https://p/1", author="Ann", likes=5),
         Hit("printables", "2", "Other clip", "https://p/2", author="Bo", likes=900, makes=40)]
    b = [Hit("thangs", "9", "cable-clip", "https://t/9", author="ann", likes=1)]
    monkeypatch.setattr(SITES["printables"], "search", fake("printables", a))
    monkeypatch.setattr(SITES["thangs"], "search", fake("thangs", b))
    monkeypatch.setattr(SITES["makerworld"], "search", fake("makerworld", error="refused the call"))

    result = find_module.find("cable clip", sites=["printables", "makerworld", "thangs"])
    assert [h.url for h in result["results"]] == ["https://p/1", "https://p/2"]
    assert result["results"][0].also_on == ["https://t/9"]  # same title and author on two sites
    assert "refused" in result["sites"]["makerworld"]["error"]
    text = find_module.as_table(result)
    assert "makerworld: FAILED" in text and "also: https://t/9" in text

    popular = find_module.find("cable clip", sites=["printables", "thangs"], sort="popular")
    assert popular["results"][0].url == "https://p/2"


def test_picture_sheet(tmp_path):
    from io import BytesIO

    from PIL import Image

    def fetch(url):
        if "bad" in url:
            raise OSError("no")
        buffer = BytesIO()
        Image.new("RGB", (640, 480), (200, 80, 40)).save(buffer, "PNG")
        return buffer.getvalue()

    hits = [Hit("printables", "1", "One", "u1", image="https://x/ok.png"),
            Hit("thangs", "2", "Two", "u2"),
            Hit("thangs", "3", "Three", "u3", image="https://x/bad.png")]
    out = find_module.picture_sheet(hits, tmp_path / "sheet.png", fetch=fetch)
    image = Image.open(out)
    assert image.size == (1200, 334)
    assert image.getpixel((150, 180)) == (200, 80, 40)  # the first picture was pasted
    assert find_module.picture_sheet([hits[1]], tmp_path / "none.png", fetch=fetch) is None
