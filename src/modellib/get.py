"""Download the files of a model into the local cache. Free models only.

Works for Printables (no account) and for direct file links, such as GitHub files.
MakerWorld and Thangs need an account: download there in the browser.
"""

from __future__ import annotations

import re
import urllib.parse
import urllib.request
from pathlib import Path

from .sites import github, printables, site_of
from .sites.base import USER_AGENT, SiteError

MAX_BYTES = 200 * 1024 * 1024
MODEL_TYPES = ("stl", "3mf", "step", "stp", "obj", "scad")


def get(url: str, folder: str | Path = "cache/models", only: list[str] | None = None) -> list[Path]:
    wanted = tuple(t.lower().lstrip(".") for t in (only or MODEL_TYPES))
    folder = Path(folder)
    site = site_of(url)
    try:
        if site is printables:
            card = printables.page(url)
            target = folder / f"printables-{card['id']}"
            picked = [f for f in card["files"] if f["kind"] == "model" and f["name"].lower().endswith(wanted)]
            if not picked:
                raise ValueError("This model has no files of the wanted types: " + ", ".join(wanted))
            return [_save(printables.download_link(card["id"], f["id"]), target / _safe_name(f["name"]))
                    for f in picked]
        if site is github and not _is_file_link(url):
            card = github.page(url)
            target = folder / ("github-" + card["id"].replace("/", "-"))
            picked = [f for f in card["files"] if f["name"].lower().endswith(wanted)][:40]
            if not picked:
                raise ValueError("This repository has no files of the wanted types: " + ", ".join(wanted))
            return [_save(f["link"], target / _safe_name(f["name"].replace("/", "__"))) for f in picked]
    except SiteError as err:
        raise ValueError(str(err)) from err
    if _is_file_link(url):
        name = _safe_name(urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]))
        return [_save(url, folder / "links" / name)]
    raise ValueError("This site needs an account to download. Open the page in a browser, download there, "
                     "then run `modellib inspect <file>`.")


def _is_file_link(url: str) -> bool:
    return urllib.parse.urlsplit(url).path.lower().endswith(tuple("." + t for t in MODEL_TYPES))


def _safe_name(name: str) -> str:
    return re.sub(r"[^\w.\-]+", "_", name).strip("._") or "file"


def _save(link: str, path: Path) -> Path:
    if not link.lower().startswith("https://"):
        raise ValueError("Only https links are downloaded")
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(link, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response, open(path, "wb") as out:
        total = 0
        while chunk := response.read(1 << 16):
            total += len(chunk)
            if total > MAX_BYTES:
                raise ValueError(f"{path.name} is larger than {MAX_BYTES // 2**20} MB, stopped")
            out.write(chunk)
    return path
