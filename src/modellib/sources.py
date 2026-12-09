"""The map of model sources, read from sources/sources.toml."""

from __future__ import annotations

import tomllib
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_FILE = ROOT / "sources" / "sources.toml"
MARKDOWN_FILE = ROOT / "SOURCES.md"


def load_sources(path: Path = MAP_FILE) -> list[dict]:
    with open(path, "rb") as handle:
        return tomllib.load(handle)["source"]


def search_link(source: dict, query: str) -> str:
    """The page a person can open to search this source by hand."""
    return source["search_link"].replace("{q}", urllib.parse.quote(query))


def as_markdown(sources: list[dict]) -> str:
    lines = [
        "# Model sources",
        "",
        "Where ready-made 3D models can be found, and how a person or an agent reaches each place.",
        "This file is written from `sources/sources.toml`. Change that file, then run",
        "`uv run modellib sources --write`.",
        "",
        "**Tool** names the commands of this repo that work on the source. "
        "**Checked** says what was really tried. \"Not checked\" lines come from the site's own pages "
        "or from other tools, and may be wrong.",
        "",
    ]
    groups: dict[str, list[dict]] = {}
    for source in sources:
        groups.setdefault(source["group"], []).append(source)

    lines += ["## Short list", "", "| Source | Tool | Key | Download |", "| --- | --- | --- | --- |"]
    for source in sources:
        lines.append(f"| [{source['name']}]({source['url']}) | {source['tool']} | {source['key']} | {source['download']} |")
    lines.append("")

    for group, members in groups.items():
        lines += [f"## {group}", ""]
        for source in members:
            lines += [
                f"### {source['name']}",
                "",
                f"- **Has:** {source['has']}",
                f"- **Files:** {source['files']}",
                f"- **Cost:** {source['cost']}",
                f"- **Reached by:** {source['reach']}",
                f"- **Key:** {source['key']}",
                f"- **Download:** {source['download']}",
                f"- **Tool:** {source['tool']}",
                f"- **For the U1:** {source['u1']}",
                f"- **Checked:** {source['checked']}",
                f"- **Search by hand:** `{source['search_link']}`",
                "",
            ]
    return "\n".join(lines)


def write_markdown() -> Path:
    MARKDOWN_FILE.write_text(as_markdown(load_sources()), encoding="utf-8")
    return MARKDOWN_FILE
