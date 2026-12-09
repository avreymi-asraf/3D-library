"""GitHub. Official search API. No key needed for a few searches a minute.

Good for parametric models (OpenSCAD, CadQuery, build123d), STEP sources and printer mods.
Set GITHUB_TOKEN to raise the limit. Checked 2026-12-09 from a cloud machine.
"""

from __future__ import annotations

import os
import re

from .base import Hit, SiteError, call, day, number

NAME = "github"
API = "https://api.github.com"
# Repository search matches name, description and topics. Two narrow questions give
# cleaner results than one wide one that also reads every README.
QUESTIONS = ("{query} topic:3d-printing", "{query} stl")


def _headers() -> dict:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def search(query: str, limit: int = 10, sort: str = "relevant") -> tuple[list[Hit], int | None]:
    hits: dict[str, Hit] = {}
    total = 0
    for question in QUESTIONS:
        params = {"q": question.format(query=query), "per_page": limit}
        if sort == "popular":
            params["sort"] = "stars"
        elif sort == "newest":
            params["sort"] = "updated"
        data = call(f"{API}/search/repositories", params=params, headers=_headers())
        total += number(data.get("total_count")) or 0
        for item in data.get("items") or []:
            license_ = (item.get("license") or {}).get("spdx_id")
            hits.setdefault(item["full_name"], Hit(
                site=NAME, id=item["full_name"], title=item["full_name"], url=item["html_url"],
                author=(item.get("owner") or {}).get("login"), likes=number(item.get("stargazers_count")),
                published=day(item.get("pushed_at")), free=True,
                license=license_ if license_ and license_ != "NOASSERTION" else None,
                note=(item.get("description") or "")[:140] or None,
            ))
    return list(hits.values())[:limit], total


def model_id(url: str) -> str | None:
    match = re.search(r"github\.com/([\w.-]+/[\w.-]+)", url)
    return match.group(1).removesuffix(".git") if match else None


def page(url: str) -> dict:
    """The repository card and its model files (STL, 3MF, STEP, SCAD)."""
    name = model_id(url)
    if not name:
        raise SiteError("Not a GitHub repository link")
    repo = call(f"{API}/repos/{name}", headers=_headers())
    branch = repo.get("default_branch") or "main"
    tree = call(f"{API}/repos/{name}/git/trees/{branch}", params={"recursive": 1}, headers=_headers())
    kinds = (".stl", ".3mf", ".step", ".stp", ".scad", ".f3d", ".fcstd", ".obj")
    files = [{"name": e["path"], "kb": round((e.get("size") or 0) / 1024), "kind": "model",
              "link": f"https://raw.githubusercontent.com/{name}/{branch}/{e['path']}"}
             for e in tree.get("tree") or [] if e.get("type") == "blob" and e["path"].lower().endswith(kinds)]
    return {
        "site": NAME, "id": name, "title": name, "url": repo.get("html_url"),
        "author": (repo.get("owner") or {}).get("login"),
        "summary": repo.get("description"),
        "license": (repo.get("license") or {}).get("spdx_id"),
        "free": True, "published": day(repo.get("pushed_at")),
        "stats": {"likes": repo.get("stargazers_count"), "forks": repo.get("forks_count")},
        "tags": repo.get("topics") or [],
        "files": files[:200],
        "file_types": sorted({f["name"].rsplit(".", 1)[1].lower() for f in files}),
        "download": "Free: each file has a direct link, or clone the repository.",
    }
