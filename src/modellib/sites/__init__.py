"""One small adapter per model site. Each has search(query, limit, sort) and page(url)."""

from . import github, makerworld, printables, thangs, thingiverse

SITES = {m.NAME: m for m in (printables, makerworld, thangs, github, thingiverse)}
NO_KEY = ["printables", "makerworld", "thangs", "github"]  # searched by default


def site_of(url: str):
    """The adapter that knows this link, or None."""
    for module in SITES.values():
        if module.model_id(url):
            return module
    return None
