"""Printables (Prusa). Uses the GraphQL API that the website itself calls. No key.

The API is not documented or promised by Printables, so it can change.
Checked 2026-12-09: search and model details answered from a home network.
"""

from __future__ import annotations

import re

from .base import Hit, SiteError, call, day, file_type, number, strip_html

NAME = "printables"
API = "https://api.printables.com/graphql/"
MEDIA = "https://media.printables.com/"
SORTS = {"relevant": "best_match", "popular": "popular", "newest": "latest", "rating": "rating", "makes": "makes_count"}

_SEARCH = """
query Search($query: String!, $limit: Int, $offset: Int, $ordering: SearchChoicesEnum) {
  result: searchPrints2(query: $query, printType: print, limit: $limit, offset: $offset, ordering: $ordering) {
    totalCount
    items {
      id name slug datePublished ratingAvg ratingCount likesCount downloadCount makesCount
      premium price
      user { handle publicUsername }
      image { filePath }
    }
  }
}"""

_MODEL = """
query Model($id: ID!) {
  model: print(id: $id) {
    id name slug summary description datePublished
    ratingAvg ratingCount likesCount downloadCount makesCount commentCount
    premium price mmu printDuration weight
    user { handle publicUsername }
    category { name path { name } }
    license { name abbreviation }
    tags { name }
    materials { name }
    printer { name }
    images { filePath }
    stls { id name fileSize folder note }
    gcodes { id name fileSize printDuration layerHeight nozzleDiameter weight printer { name } material { name } }
    otherFiles { id name fileSize }
  }
}"""

_DOWNLOAD = """
mutation Link($id: ID!, $modelId: ID!, $fileType: DownloadFileTypeEnum!) {
  result: getDownloadLink(id: $id, printId: $modelId, fileType: $fileType, source: model_detail) {
    ok
    errors { field messages }
    output { link }
  }
}"""


def _graphql(query: str, variables: dict, cache: bool = True) -> dict:
    answer = call(API, json_body={"query": query, "variables": variables}, cache=cache)
    if answer.get("errors"):
        raise SiteError("Printables rejected the query: " + str(answer["errors"][0].get("message"))[:200])
    return answer.get("data") or {}


def search(query: str, limit: int = 10, sort: str = "relevant") -> tuple[list[Hit], int | None]:
    data = _graphql(_SEARCH, {"query": query, "limit": limit, "offset": 0,
                              "ordering": SORTS.get(sort, "best_match")})
    result = data.get("result") or {}
    hits = []
    for item in result.get("items") or []:
        user = item.get("user") or {}
        image = (item.get("image") or {}).get("filePath")
        paid = bool(item.get("premium")) or bool(item.get("price"))
        hits.append(Hit(
            site=NAME, id=str(item["id"]), title=item.get("name") or "",
            url=f"https://www.printables.com/model/{item['id']}-{item.get('slug') or ''}",
            author=user.get("publicUsername") or user.get("handle"),
            likes=number(item.get("likesCount")), downloads=number(item.get("downloadCount")),
            makes=number(item.get("makesCount")),
            rating=round(float(item["ratingAvg"]), 2) if item.get("ratingAvg") else None,
            published=day(item.get("datePublished")), free=not paid,
            image=MEDIA + image if image else None,
        ))
    return hits, number(result.get("totalCount"))


def model_id(url: str) -> str | None:
    match = re.search(r"printables\.com/(?:[a-z]{2}/)?model/(\d+)", url)
    return match.group(1) if match else None


def page(url: str) -> dict:
    """Everything about one model: text, license, files, print settings."""
    identifier = model_id(url)
    if not identifier:
        raise SiteError("Not a Printables model link (expected printables.com/model/<number>-...)")
    model = _graphql(_MODEL, {"id": identifier}).get("model")
    if not model:
        raise SiteError(f"Printables has no model {identifier}")
    files = [{"id": f["id"], "name": f["name"], "kb": round((f.get("fileSize") or 0) / 1024),
              "kind": "model", "folder": f.get("folder") or None, "note": f.get("note") or None}
             for f in model.get("stls") or []]
    files += [{"id": f["id"], "name": f["name"], "kb": round((f.get("fileSize") or 0) / 1024), "kind": "gcode",
               "printer": (f.get("printer") or {}).get("name"),
               "note": "sliced for another printer: not for the U1"} for f in model.get("gcodes") or []]
    files += [{"id": f["id"], "name": f["name"], "kb": round((f.get("fileSize") or 0) / 1024), "kind": "other"}
              for f in model.get("otherFiles") or []]
    user = model.get("user") or {}
    license_ = model.get("license") or {}
    return {
        "site": NAME, "id": str(model["id"]), "title": model.get("name"),
        "url": f"https://www.printables.com/model/{model['id']}-{model.get('slug') or ''}",
        "author": user.get("publicUsername") or user.get("handle"),
        "summary": model.get("summary"),
        "description": strip_html(model.get("description")),
        "license": license_.get("abbreviation") or license_.get("name"),
        "free": not (model.get("premium") or model.get("price")),
        "published": day(model.get("datePublished")),
        "stats": {"likes": model.get("likesCount"), "downloads": model.get("downloadCount"),
                  "makes": model.get("makesCount"), "comments": model.get("commentCount"),
                  "rating": round(float(model["ratingAvg"]), 2) if model.get("ratingAvg") else None,
                  "ratings": model.get("ratingCount")},
        "category": " / ".join(p["name"] for p in (model.get("category") or {}).get("path") or []),
        "tags": [t["name"] for t in model.get("tags") or []],
        "author_print": {"hours": _float(model.get("printDuration")), "grams": _float(model.get("weight")),
                         "printer": (model.get("printer") or {}).get("name"),
                         "materials": [m["name"] for m in model.get("materials") or []],
                         "multi_color": model.get("mmu")},
        "files": files,
        "file_types": sorted({t for t in (file_type(f["name"]) for f in files) if t}),
        "images": [MEDIA + i["filePath"] for i in (model.get("images") or [])[:6]],
    }


def download_link(model: str, file_id: str, kind: str = "model") -> str:
    """Ask Printables for a download link of one file. Counts as a download on the site."""
    file_kind = {"model": "stl", "gcode": "gcode", "other": "other"}.get(kind, "stl")
    result = _graphql(_DOWNLOAD, {"id": file_id, "modelId": model, "fileType": file_kind}, cache=False).get("result") or {}
    link = (result.get("output") or {}).get("link")
    if not result.get("ok") or not link:
        raise SiteError(f"Printables gave no download link for file {file_id} "
                        "(paid and club models need an account): " + str(result.get("errors"))[:160])
    return link


def _float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
