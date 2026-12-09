"""MakerWorld (Bambu Lab). Uses the API that the website and the phone app call. No key for reading.

Not documented or promised by Bambu Lab, so it can change. Downloading files needs a
Bambu account and is not done here.
Checked 2026-12-09: search and model details answered from a home network.
"""

from __future__ import annotations

import re

from .base import Hit, SiteError, call, day, file_type, number, strip_html

NAME = "makerworld"
API = "https://api.bambulab.com/v1"
SITE = "https://makerworld.com/en/models/"
SORTS = {"relevant": "score", "popular": "downloadCount", "newest": "newUploads", "makes": "downloadCount"}


def search(query: str, limit: int = 10, sort: str = "relevant") -> tuple[list[Hit], int | None]:
    data = call(f"{API}/search-service/select/design2",
                params={"keyword": query, "limit": limit, "offset": 0, "orderBy": SORTS.get(sort)},
                headers={"Referer": "https://makerworld.com/"})
    hits = []
    for item in data.get("hits") or []:
        files = ((item.get("designExtension") or {}).get("model_files")) or []
        hits.append(Hit(
            site=NAME, id=str(item["id"]), title=item.get("title") or "",
            url=f"{SITE}{item['id']}-{item.get('slug') or ''}",
            author=(item.get("designCreator") or {}).get("name"),
            likes=number(item.get("likeCount")), downloads=number(item.get("downloadCount")),
            makes=number(item.get("printCount")), published=day(item.get("createTime")),
            license=item.get("license") or None, image=item.get("cover") or None,
            file_types=sorted({t for t in (f.get("modelType") or file_type(f.get("modelName")) for f in files) if t}),
            note="has print profiles (3MF projects for Bambu printers)" if item.get("is_printable") else None,
        ))
    if not hits and number(data.get("total")):
        raise SiteError("MakerWorld reported results but sent an empty list: its bot filter blocked this network.")
    return hits, number(data.get("total"))


def model_id(url: str) -> str | None:
    match = re.search(r"makerworld\.com(?:\.cn)?/(?:[a-zA-Z-]{2,5}/)?models/(\d+)", url)
    return match.group(1) if match else None


def page(url: str) -> dict:
    """Everything about one model, with its print profiles (time, weight, colors per profile)."""
    identifier = model_id(url)
    if not identifier:
        raise SiteError("Not a MakerWorld model link (expected makerworld.com/en/models/<number>-...)")
    model = call(f"{API}/design-service/design/{identifier}", headers={"Referer": "https://makerworld.com/"})
    if not model.get("id"):
        raise SiteError(f"MakerWorld has no model {identifier}")

    profiles = []
    for instance in model.get("instances") or []:
        info = ((instance.get("extention") or {}).get("modelInfo")) or {}
        plates = info.get("plates") or []
        ratings = number(instance.get("ratingCount")) or 0
        profiles.append({
            "id": instance.get("id"),
            "title": instance.get("title"),
            "made_for": (info.get("compatibility") or {}).get("devProductName"),
            "nozzle_mm": (info.get("compatibility") or {}).get("nozzleDiameter"),
            "plates": len(plates),
            "minutes": round(sum(p.get("prediction") or 0 for p in plates) / 60) or None,
            "grams": sum(p.get("weight") or 0 for p in plates) or None,
            "colors": instance.get("materialColorCnt"),
            "materials": sorted({f.get("type") for f in instance.get("instanceFilaments") or [] if f.get("type")}),
            "rating": round((instance.get("ratingScoreTotal") or 0) / ratings, 2) if ratings else None,
            "ratings": ratings,
            "prints": instance.get("printCount"),
        })
    extension = model.get("designExtension") or {}
    files = [{"name": f.get("modelName"), "kb": round((f.get("modelSize") or 0) / 1024), "kind": "model"}
             for f in extension.get("model_files") or [] if not f.get("isDir")]
    return {
        "site": NAME, "id": str(model["id"]), "title": model.get("title"),
        "url": f"{SITE}{model['id']}-{model.get('slug') or ''}",
        "author": (model.get("designCreator") or {}).get("name"),
        "summary": strip_html(model.get("summary"), 300),
        "license": model.get("license"),
        "free": not ((model.get("paidSetting") or {}).get("isPaid")),
        "published": day(model.get("createTime")),
        "stats": {"likes": model.get("likeCount"), "downloads": model.get("downloadCount"),
                  "makes": model.get("printCount"), "comments": model.get("commentCount")},
        "category": " / ".join(c.get("name", "") for c in reversed(model.get("categories") or [])),
        "tags": model.get("tags") or [],
        "print_profiles": profiles,
        "max_colors": max((p["colors"] or 1 for p in profiles), default=None),
        "files": files,
        "file_types": sorted({t for t in (file_type(f["name"]) for f in files) if t}),
        "images": [p.get("url") for p in (extension.get("design_pictures") or [])[:6] if p.get("url")],
        "download": "Needs a Bambu account: open the page and use Download. Profiles are 3MF projects "
                    "for Bambu printers; open them in Snapmaker Orca and switch the printer to the U1.",
    }
