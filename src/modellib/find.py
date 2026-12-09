"""Search several model sites at once and merge the answers into one list."""

from __future__ import annotations

import io
import math
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .sites import NO_KEY, SITES
from .sites.base import USER_AGENT, Hit, SiteError


def find(query: str, sites: list[str] | None = None, limit: int = 8, sort: str = "relevant") -> dict:
    """Ask each site for `limit` results. Returns the merged list and what each site said."""
    names = sites or NO_KEY
    unknown = [n for n in names if n not in SITES]
    if unknown:
        raise ValueError(f"Unknown site: {', '.join(unknown)}. Known: {', '.join(SITES)}")

    def ask(name: str):
        try:
            hits, total = SITES[name].search(query, limit=limit, sort=sort)
            return name, hits, {"found": total, "shown": len(hits)}
        except SiteError as err:
            return name, [], {"error": str(err)}
        except Exception as err:  # an adapter broke on an answer it did not expect
            return name, [], {"error": f"{name} answer could not be read ({type(err).__name__}: {err})"}

    with ThreadPoolExecutor(max_workers=len(names)) as pool:
        answers = list(pool.map(ask, names))

    per_site = {name: hits for name, hits, _ in answers}
    merged = _merge(per_site, names, sort)
    return {"query": query, "sort": sort, "sites": {name: state for name, _, state in answers},
            "results": merged}


def _merge(per_site: dict[str, list[Hit]], order: list[str], sort: str) -> list[Hit]:
    """Take one result from each site in turn, so no site fills the top of the list.

    The same model posted on two sites (same title and author) is shown once.
    """
    merged: list[Hit] = []
    seen: dict[tuple[str, str], Hit] = {}
    depth = max((len(h) for h in per_site.values()), default=0)
    for position in range(depth):
        for name in order:
            hits = per_site.get(name) or []
            if position >= len(hits):
                continue
            hit = hits[position]
            key = (_plain(hit.title), _plain(hit.author or ""))
            if key[0] and key in seen and seen[key].site != hit.site:
                seen[key].also_on.append(hit.url)
                continue
            seen[key] = hit
            merged.append(hit)
    if sort == "popular":
        merged.sort(key=popularity, reverse=True)
    elif sort == "newest":
        merged.sort(key=lambda h: h.published or "", reverse=True)
    return merged


def popularity(hit: Hit) -> float:
    """One number to compare models across sites. Printed copies count most."""
    return (math.log10(1 + (hit.likes or 0)) + math.log10(1 + (hit.downloads or 0) / 10)
            + 1.5 * math.log10(1 + (hit.makes or 0)))


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def as_table(result: dict) -> str:
    """The result as text a person or an agent can read."""
    lines = [f'Search: "{result["query"]}"']
    for name, state in result["sites"].items():
        if "error" in state:
            lines.append(f"  {name}: FAILED. {state['error']}")
        else:
            found = "?" if state["found"] is None else state["found"]
            lines.append(f"  {name}: {found} found, {state['shown']} shown")
    lines.append("")
    for number, hit in enumerate(result["results"], start=1):
        stats = []
        if hit.likes is not None:
            stats.append(f"{hit.likes} {'stars' if hit.site == 'github' else 'likes'}")
        if hit.downloads is not None:
            stats.append(f"{hit.downloads} downloads")
        if hit.makes is not None:
            stats.append(f"{hit.makes} printed")
        if hit.rating is not None:
            stats.append(f"rated {hit.rating}")
        tail = []
        if hit.free is False:
            tail.append("PAID or members only")
        if hit.license:
            tail.append(hit.license)
        if hit.file_types:
            tail.append("files: " + ", ".join(hit.file_types))
        if hit.published:
            tail.append(hit.published)
        lines.append(f"{number:>2}. [{hit.site}] {hit.title}" + (f"  by {hit.author}" if hit.author else ""))
        lines.append("    " + " | ".join(stats + tail))
        if hit.note:
            lines.append(f"    {hit.note}")
        lines.append(f"    {hit.url}")
        for other in hit.also_on:
            lines.append(f"    also: {other}")
    if not result["results"]:
        lines.append("No results.")
    return "\n".join(lines)


def picture_sheet(hits: list[Hit], out: str | Path, columns: int = 4, cell: int = 300,
                  fetch=None) -> Path | None:
    """Put the first picture of each result on one sheet, numbered like the list.

    An agent can look at this one image to drop results that are clearly not the right thing.
    """
    from PIL import Image, ImageDraw, ImageFont

    fetch = fetch or _fetch_image
    shown = [(n, h) for n, h in enumerate(hits, start=1) if h.image][:24]
    if not shown:
        return None
    rows = math.ceil(len(shown) / columns)
    label = 34
    sheet = Image.new("RGB", (columns * cell, rows * (cell + label)), (250, 250, 248))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=20)

    with ThreadPoolExecutor(max_workers=6) as pool:
        images = list(pool.map(lambda item: _safe(fetch, item[1].image), shown))
    for slot, ((number, hit), data) in enumerate(zip(shown, images)):
        x, y = (slot % columns) * cell, (slot // columns) * (cell + label)
        if data:
            try:
                picture = Image.open(io.BytesIO(data)).convert("RGB")
                picture.thumbnail((cell - 8, cell - 8))
                sheet.paste(picture, (x + (cell - picture.width) // 2, y + label + (cell - picture.height) // 2))
            except Exception:
                data = None
        if not data:
            draw.text((x + 12, y + label + cell // 2), "no picture", fill=(140, 140, 140), font=font)
        draw.text((x + 8, y + 6), f"{number}. {hit.site}: {hit.title}"[:30], fill=(40, 44, 52), font=font)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def _fetch_image(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read(3_000_000)


def _safe(fetch, url):
    try:
        return fetch(url)
    except Exception:
        return None
