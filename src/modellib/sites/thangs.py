"""Thangs. Uses the search API that the website itself calls. No key for reading.

Not documented or promised by Thangs, so it can change. Downloading needs a free account
and is not done here.
Checked 2026-12-09: search and model details answered from a home network.
"""

from __future__ import annotations

import re

from .base import Hit, SiteError, call, day, file_type, number, strip_html

NAME = "thangs"
SITE = "https://thangs.com"


def search(query: str, limit: int = 10, sort: str = "relevant") -> tuple[list[Hit], int | None]:
    data = call(f"{SITE}/api/search/v5/search-by-text",
                params={"searchTerm": query, "pageSize": limit, "page": 0})
    hits = []
    for item in data.get("items") or []:
        paid = item.get("visibility") in ("paid", "market-paid") or bool((item.get("marketplaceInfo") or {}).get("priceInUSD"))
        hits.append(Hit(
            site=NAME, id=str(item["modelId"]), title=item.get("name") or "",
            url=item.get("modelPageUrl") or f"{SITE}/m/{item['modelId']}",
            author=item.get("ownerUsername"), likes=number(item.get("likesCount")),
            downloads=number(item.get("downloadCount")), published=day(item.get("publishedOn")),
            free=not paid, image=item.get("thumbnailUrl") or None,
            note="members only on Thangs" if paid else None,
        ))
    return hits, number(data.get("totalResults"))


def model_id(url: str) -> str | None:
    match = re.search(r"thangs\.com/m/(\d+)", url) or re.search(r"thangs\.com/designer/.+-(\d+)(?:[/?#]|$)", url)
    return match.group(1) if match else None


def page(url: str) -> dict:
    identifier = model_id(url)
    if not identifier:
        raise SiteError("Not a Thangs model link (expected thangs.com/m/<number>)")
    model = call(f"{SITE}/api/models/{identifier}")
    if not model.get("id"):
        raise SiteError(f"Thangs has no model {identifier}")
    files = [{"name": p.get("originalFileName") or p.get("name"), "kb": round((p.get("size") or 0) / 1024),
              "kind": "model"} for p in model.get("parts") or []]
    return {
        "site": NAME, "id": str(model["id"]), "title": model.get("name"),
        "url": f"{SITE}/m/{model['id']}",
        "author": (model.get("owner") or {}).get("username"),
        "description": strip_html(model.get("description")),
        "license": model.get("license"),
        "free": not model.get("isPaid"),
        "published": day(model.get("published") or model.get("created")),
        "stats": {"likes": model.get("likesCount"), "downloads": model.get("downloadCount"),
                  "comments": model.get("commentsCount"), "views": model.get("viewCount")},
        "category": model.get("category"),
        "tags": model.get("tags") or [],
        "units": model.get("units"),
        "files": files,
        "file_types": sorted({t for t in (file_type(f["name"]) for f in files) if t}),
        "images": [a.get("imageUrl") for a in (model.get("attachments") or [])[:6] if a.get("imageUrl")],
        "download": "Needs a free Thangs account: open the page and use Download.",
    }
