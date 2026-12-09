"""Thingiverse. Official API, needs a free app token in THINGIVERSE_TOKEN.

Make the token at https://www.thingiverse.com/apps/create (a "Web App", then copy its
"App Token"). NOT tested yet: no token was available when this was written, and
Thingiverse is known to block automated calls at times.
"""

from __future__ import annotations

import os
import re
import urllib.parse

from .base import Hit, SiteError, call, day, number

NAME = "thingiverse"
API = "https://api.thingiverse.com"
SORTS = {"relevant": "relevant", "popular": "popular", "newest": "newest", "makes": "makes"}


def _headers() -> dict:
    token = os.environ.get("THINGIVERSE_TOKEN")
    if not token:
        raise SiteError("Thingiverse needs a free token: set THINGIVERSE_TOKEN "
                        "(make one at thingiverse.com/apps/create).")
    return {"Authorization": f"Bearer {token}"}


def search(query: str, limit: int = 10, sort: str = "relevant") -> tuple[list[Hit], int | None]:
    data = call(f"{API}/search/{urllib.parse.quote(query)}",
                params={"type": "things", "per_page": limit, "page": 1, "sort": SORTS.get(sort, "relevant")},
                headers=_headers())
    hits = []
    for item in (data.get("hits") if isinstance(data, dict) else data) or []:
        hits.append(Hit(
            site=NAME, id=str(item["id"]), title=item.get("name") or "",
            url=item.get("public_url") or f"https://www.thingiverse.com/thing:{item['id']}",
            author=(item.get("creator") or {}).get("name"), likes=number(item.get("like_count")),
            makes=number(item.get("make_count")), published=day(item.get("created_at")),
            free=True, image=item.get("preview_image") or item.get("thumbnail"),
        ))
    return hits, number(data.get("total")) if isinstance(data, dict) else None


def model_id(url: str) -> str | None:
    match = re.search(r"thingiverse\.com/thing:(\d+)", url)
    return match.group(1) if match else None


def page(url: str) -> dict:
    identifier = model_id(url)
    if not identifier:
        raise SiteError("Not a Thingiverse link (expected thingiverse.com/thing:<number>)")
    thing = call(f"{API}/things/{identifier}", headers=_headers())
    files = call(f"{API}/things/{identifier}/files", headers=_headers())
    return {
        "site": NAME, "id": str(thing.get("id")), "title": thing.get("name"),
        "url": thing.get("public_url"), "author": (thing.get("creator") or {}).get("name"),
        "description": (thing.get("description") or "")[:1500],
        "print_notes": (thing.get("instructions") or "")[:800] or None,
        "license": thing.get("license"), "free": True, "published": day(thing.get("added")),
        "stats": {"likes": thing.get("like_count"), "downloads": thing.get("download_count"),
                  "makes": thing.get("make_count"), "comments": thing.get("comment_count")},
        "tags": [t.get("name") for t in thing.get("tags") or []],
        "files": [{"id": f.get("id"), "name": f.get("name"), "kb": round((f.get("size") or 0) / 1024),
                   "kind": "model", "link": f.get("public_url")} for f in files or []],
        "download": "Free: file links work with the token.",
    }
