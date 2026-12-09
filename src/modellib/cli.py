"""Command line for the library: find models, read a model page, measure and draw a file."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HELP = """\
commands:
  find "words"        search the model sites and show one merged list
  page URL            show everything about one model: text, license, files, print settings
  get URL             download the model files of a Printables or GitHub model into cache/
  inspect FILE        measure a file and check it against the Snapmaker U1
  render FILE         draw a file from four sides on one picture
  sources             show the map of model sources (SOURCES.md is the same list)
  check               try each site that has a tool, from this computer, and say which ones answer
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="modellib", description="Find and check ready-made 3D models.",
                                     epilog=HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("find", help="search the model sites")
    p.add_argument("query")
    p.add_argument("--sites", help="comma list, for example printables,makerworld (default: all that need no key)")
    p.add_argument("--limit", type=int, default=8, help="results per site (default 8)")
    p.add_argument("--sort", choices=["relevant", "popular", "newest"], default="relevant")
    p.add_argument("--pictures", metavar="PNG", help="also save one sheet with the first picture of each result")
    p.add_argument("--json", action="store_true")

    p = commands.add_parser("page", help="details of one model")
    p.add_argument("url")
    p.add_argument("--json", action="store_true")

    p = commands.add_parser("get", help="download model files")
    p.add_argument("url")
    p.add_argument("--to", default="cache/models", help="folder to save into")
    p.add_argument("--only", help="comma list of file types, for example stl,3mf")

    p = commands.add_parser("inspect", help="measure a file")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")

    p = commands.add_parser("render", help="draw a file from four sides")
    p.add_argument("file")
    p.add_argument("-o", "--out", help="PNG to write (default: next to the file)")

    p = commands.add_parser("sources", help="show the source map")
    p.add_argument("--write", action="store_true", help="rewrite SOURCES.md from sources/sources.toml")

    p = commands.add_parser("check", help="try each site from this computer")
    p.add_argument("--query", default="cable clip")

    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (ValueError, OSError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


def _run(args) -> int:
    if args.command == "find":
        from .find import as_table, find, picture_sheet

        result = find(args.query, sites=args.sites.split(",") if args.sites else None,
                      limit=args.limit, sort=args.sort)
        if args.json:
            print(json.dumps({**result, "results": [h.to_dict() for h in result["results"]]}, indent=1))
        else:
            print(as_table(result))
        if args.pictures:
            sheet = picture_sheet(result["results"], args.pictures)
            print(f"\nPictures: {sheet}" if sheet else "\nNo pictures to show.", file=sys.stderr)
        return 0 if result["results"] else 2

    if args.command == "page":
        from .sites import site_of
        from .sites.base import SiteError

        site = site_of(args.url)
        if site is None:
            raise ValueError("No tool for this site yet. See SOURCES.md for how to read it.")
        try:
            card = site.page(args.url)
        except SiteError as err:
            raise ValueError(str(err)) from err
        print(json.dumps(card, indent=1, ensure_ascii=False) if args.json else _card_text(card))
        return 0

    if args.command == "get":
        from .get import get

        for path in get(args.url, args.to, only=args.only.split(",") if args.only else None):
            print(path)
        return 0

    if args.command == "inspect":
        from .analyze import inspect_file

        report = inspect_file(args.file)
        print(json.dumps(report, indent=1) if args.json else _report_text(report))
        return 0 if report["verdict"]["status"] != "problem" else 3

    if args.command == "render":
        from .render import render_file

        out = args.out or str(Path(args.file).with_suffix("")) + "_views.png"
        print(render_file(args.file, out))
        return 0

    if args.command == "check":
        return _check(args.query)

    if args.command == "sources":
        from .sources import as_markdown, load_sources, write_markdown

        if args.write:
            print(write_markdown())
        else:
            print(as_markdown(load_sources()))
        return 0
    return 1


def _check(query: str) -> int:
    """Search each site once and read one model page. Prints one line per site."""
    import os

    from .sites import SITES
    from .sites.base import SiteError

    failed = 0
    for name, site in SITES.items():
        if name == "thingiverse" and not os.environ.get("THINGIVERSE_TOKEN"):
            print(f"{name:<12} skipped: needs THINGIVERSE_TOKEN")
            continue
        try:
            hits, total = site.search(query, limit=3)
            if not hits:
                raise SiteError("search answered, but with no results")
            card = site.page(hits[0].url)
            print(f"{name:<12} OK: {total} found for \"{query}\"; read the page of \"{card.get('title')}\" "
                  f"({len(card.get('files') or [])} files)")
        except SiteError as err:
            failed += 1
            print(f"{name:<12} FAILED: {err}")
        except Exception as err:
            failed += 1
            print(f"{name:<12} FAILED: answer could not be read ({type(err).__name__}: {err})")
    return 1 if failed else 0


def _card_text(card: dict) -> str:
    lines = [f"{card.get('title')}  [{card['site']}]", card.get("url") or ""]
    if card.get("author"):
        lines.append(f"By: {card['author']}")
    cost = "free" if card.get("free") else "PAID or members only"
    lines.append(f"License: {card.get('license') or 'not stated'} | {cost} | published {card.get('published')}")
    stats = card.get("stats") or {}
    lines.append("Numbers: " + ", ".join(f"{k} {v}" for k, v in stats.items() if v is not None))
    if card.get("category"):
        lines.append(f"Category: {card['category']}")
    if card.get("tags"):
        lines.append("Tags: " + ", ".join(card["tags"][:15]))
    author_print = card.get("author_print") or {}
    if any(author_print.values()):
        lines.append("Author's print: " + ", ".join(f"{k} {v}" for k, v in author_print.items() if v))
    for key in ("summary", "description", "print_notes"):
        if card.get(key):
            lines += ["", f"{key.replace('_', ' ').capitalize()}:", str(card[key])]
    if card.get("print_profiles"):
        lines += ["", f"Print profiles ({len(card['print_profiles'])}):"]
        for profile in card["print_profiles"][:10]:
            lines.append(f"  - {profile['title']} | for {profile['made_for']} | {profile['minutes']} min | "
                         f"{profile['grams']} g | colors {profile['colors']} | "
                         f"rated {profile['rating']} by {profile['ratings']}")
    if card.get("files"):
        lines += ["", f"Files ({len(card['files'])}):"]
        for item in card["files"][:40]:
            extra = " | ".join(str(item[k]) for k in ("folder", "note", "link") if item.get(k))
            lines.append(f"  - {item['name']}  {item.get('kb')} KB  [{item.get('kind')}]" + (f"  {extra}" if extra else ""))
    if card.get("download"):
        lines += ["", f"Download: {card['download']}"]
    if card.get("images"):
        lines += ["", "Pictures:"] + [f"  {u}" for u in card["images"]]
    return "\n".join(lines)


def _report_text(report: dict) -> str:
    verdict = report["verdict"]
    fit = report["fit"]
    placed = report["as_placed_in_file"]
    lines = [
        f"{report['file']}: {verdict['status'].upper()}",
        f"Size: {verdict['summary']} (units in file: {report['file_units']})",
        f"U1 plate: {'fits ' + fit['how'] if fit['fits'] else fit['how']}",
        f"Closed solid: {'yes' if report['closed_solid'] else 'NO'}"
        + (f" | volume {report['volume_cm3']} cm3" if report["volume_cm3"] is not None else ""),
        f"Filaments needed: {report['colors']['filaments_needed']} of {report['colors']['toolheads']} toolheads "
        f"({report['colors']['counted_from']})",
        f"In this position: bed contact {placed['bed_contact_cm2']} cm2, overhang {placed['overhang_cm2']} cm2, "
        f"supports: {placed['supports_needed']} (estimate)",
    ]
    if report["filament_estimate"]:
        lines.append(f"Filament: about {report['filament_estimate']['grams']} g (rough estimate)")
    for body in report["bodies"][:12]:
        lines.append(f"  body {body['name']}: {' x '.join(str(v) for v in body['size_mm'])} mm, "
                     f"{'closed' if body['closed'] else 'OPEN'}, {body['separate_pieces']} piece(s)")
    project = report.get("project") or {}
    if project.get("is_project"):
        lines.append(f"3MF project: printer {project.get('printer')}, plates {project.get('plates')}, "
                     f"made with {project.get('made_with')}")
    lines += [f"PROBLEM: {p}" for p in verdict["problems"]]
    lines += [f"Check: {w}" for w in verdict["warnings"]]
    lines += [f"Note: {n}" for n in report["notes"]]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
