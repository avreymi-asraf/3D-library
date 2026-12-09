# 3D-library

A workspace for people and agents to find, research and check ready-made 3D models
for a Snapmaker U1. Own designs live in [3D-factory](https://github.com/avreymi-asraf/3D-factory).

| Path | What is in it |
| --- | --- |
| `SOURCES.md` | The map of model sources: what each has, how to reach it, what was checked |
| `sources/sources.toml` | The same map as data. Edit this one |
| `src/modellib/` | The tools: search, model page, download, measure, draw |
| `notes/` | Research notes, one file per search |
| `cache/` | Downloaded files and pictures. Not in git |
| `tests/` | Tests, with cut-down copies of real site answers |

## Start

```bash
git clone https://github.com/avreymi-asraf/3D-library.git ~/3D-library
cd ~/3D-library
uv sync --extra step          # installs the tools (STEP reading included)
uv run modellib check         # which model sites answer from this computer
```

## Tools

```bash
uv run modellib find "cable clip"                  # search Printables, MakerWorld, Thangs, GitHub
uv run modellib find "cable clip" --sort popular --pictures cache/clips.png
uv run modellib page  https://www.printables.com/model/359285-klamma-locking-cable-clip
uv run modellib get   https://www.printables.com/model/359285-klamma-locking-cable-clip --only stl
uv run modellib inspect cache/models/printables-359285/some-file.stl
uv run modellib render  cache/models/printables-359285/some-file.stl
uv run modellib sources                            # the source map
```

| Command | What it gives |
| --- | --- |
| `find` | One merged list from all sites: likes, downloads, printed copies, license, link. `--pictures` adds one sheet with a picture of each result. `--json` for programs |
| `page` | One model in full: text, license, files, the author's print settings. For MakerWorld also every print profile with time, weight and number of colors |
| `get` | Downloads the model files of a free Printables or GitHub model into `cache/models/` |
| `inspect` | Size in mm, fit on the U1 plate (270 x 270 x 270 mm, also turned or laid down), closed solid or not, bodies, filaments needed against the 4 toolheads, overhang and bed contact (estimates), printer and colors stored in a 3MF project |
| `render` | One picture with four views and the sizes written on them. Needs no screen |
| `check` | Tries each site once and says which ones answer from this computer |

## State on 9 December 2026

- Tested: `inspect` and `render` on real files; the GitHub search; the reading of
  Printables, MakerWorld and Thangs answers (on copies of real answers fetched that day).
- Not tested yet: the live calls to Printables, MakerWorld and Thangs from a script, `get`,
  the Thingiverse tool (needs a token), and 3MF projects downloaded from MakerWorld or
  Snapmaker Space. Run `uv run modellib check` on a home computer to test the live calls.
- Cloud machines are refused by the model sites' network rules; a home computer is not.

## Rules

- One search at a time. Answers are cached for a day in `cache/http/`.
- The tools never try to get around a site's bot check. A blocked site is reported as blocked.
- Every model keeps its own license. Write the link and the license in your notes.
- Downloaded files stay in `cache/`. They are not put in git: this repo is public.
