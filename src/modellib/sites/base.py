"""Shared pieces for the site adapters: one result shape and one polite way to call a site."""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

USER_AGENT = "3d-library/0.1 (personal model search tool; github.com/avreymi-asraf/3D-library)"
CACHE_DIR = Path(os.environ.get("MODELLIB_CACHE", "cache")) / "http"
CACHE_SECONDS = 24 * 3600
MIN_GAP_SECONDS = 1.0  # between two calls to the same site
TIMEOUT_SECONDS = 25


class SiteError(Exception):
    """A site did not answer in a usable way. The message is written for a person."""


@dataclass
class Hit:
    """One search result, the same shape for every site."""

    site: str
    id: str
    title: str
    url: str
    author: str | None = None
    likes: int | None = None
    downloads: int | None = None
    makes: int | None = None  # how many people say they printed it
    rating: float | None = None  # 0 to 5
    published: str | None = None  # YYYY-MM-DD
    free: bool | None = None
    license: str | None = None
    image: str | None = None
    file_types: list[str] = field(default_factory=list)
    note: str | None = None
    also_on: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v not in (None, [], "")}


_last_call: dict[str, float] = {}
_lock = threading.Lock()


def _wait_for_turn(host: str) -> None:
    with _lock:
        wait = _last_call.get(host, 0.0) + MIN_GAP_SECONDS - time.monotonic()
        _last_call[host] = time.monotonic() + max(wait, 0.0)
    if wait > 0:
        time.sleep(wait)


def call(url: str, *, params: dict | None = None, json_body: dict | None = None,
         headers: dict | None = None, cache: bool = True) -> dict | list:
    """GET (or POST when json_body is given) and return the JSON answer.

    Answers are kept on disk for a day, so the same question is not sent twice.
    A blocked or failing site raises SiteError; nothing here tries to get around a block.
    """
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(
            {k: v for k, v in params.items() if v is not None})
    body = json.dumps(json_body).encode() if json_body is not None else None
    host = urllib.parse.urlsplit(url).netloc

    key = hashlib.sha256((url + "\n").encode() + (body or b"")).hexdigest()[:32]
    cached = CACHE_DIR / f"{key}.json"
    if cache and cached.is_file() and time.time() - cached.stat().st_mtime < CACHE_SECONDS:
        return json.loads(cached.read_text(encoding="utf-8"))

    request_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        request_headers["Content-Type"] = "application/json"
    request_headers.update(headers or {})
    request = urllib.request.Request(url, data=body, headers=request_headers)

    _wait_for_turn(host)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read()
    except urllib.error.HTTPError as err:
        text = err.read(400).decode("utf-8", "replace")
        if err.code in (403, 429, 503) and ("Just a moment" in text or "cf-" in text.lower() or err.code == 429):
            raise SiteError(f"{host} refused the call (HTTP {err.code}: bot check or rate limit). "
                            "Wait and try again later, or open the site in a browser.") from err
        raise SiteError(f"{host} answered HTTP {err.code}: {text[:120]}") from err
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise SiteError(f"{host} could not be reached: {getattr(err, 'reason', err)}") from err

    try:
        data = json.loads(raw)
    except ValueError as err:
        raise SiteError(f"{host} did not answer with JSON (first bytes: {raw[:60]!r})") from err
    if cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps(data), encoding="utf-8")
    return data


def day(value: str | None) -> str | None:
    """'2024-04-21T17:55:15Z' -> '2024-04-21'."""
    return value[:10] if value else None


def number(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def file_type(name: str | None) -> str | None:
    if not name or "." not in name:
        return None
    return name.rsplit(".", 1)[1].lower()


def strip_html(text: str | None, limit: int = 1500) -> str:
    """Turn a page description into plain text."""
    import html
    import re

    if not text:
        return ""
    text = re.sub(r"<\s*(br|/p|/h\d|/li|/div)\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text).strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " ..."
