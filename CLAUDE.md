# CLAUDE.md

A workspace to find, research and check ready-made 3D models for a Snapmaker U1
(270 x 270 x 270 mm, 4 toolheads, 0.4 mm nozzles). The owner is a beginner: use plain
words and keep answers short. Own designs are in the other repo, 3D-factory.

## Where things are
- `SOURCES.md`: the map of model sources. Read it before searching. Its data is
  `sources/sources.toml`; after a change run `uv run modellib sources --write`.
- `src/modellib/`: the tools. `sites/` has one small file per model site.
- `notes/`: one file per search. `cache/`: downloads, not in git.

## How to search for a model
1. Turn the request into two or three short wordings (a part has many names).
2. `uv run modellib find "<words>" --pictures cache/<name>.png` for each wording.
   Look at the picture sheet yourself, then keep about five results.
3. `uv run modellib page <url>` for each: read the description, license, files and print
   settings. For MakerWorld check the number of colors per profile: the U1 has 4.
4. `uv run modellib get <url>` where it works, then `inspect` and `render` each file.
   Look at the rendered picture yourself. Where download needs an account, ask the owner
   to download the file, then inspect it.
5. Answer with one to three models: picture, size, why it fits, risks, license, link.
   Write the search down in `notes/`.

For a site with no tool, use web search with `site:<address>` (see SOURCES.md).

## Rules
- Say what you checked and what you did not. `inspect` marks its estimates.
- Never get around a bot check or a login. Report the block and give the search link.
- Keep the license and the link with every model. Do not commit downloaded files.
- When a site answer changes shape, fix the file in `sites/` and add the new answer,
  cut down, to `tests/answers/`. Then update `checked` in `sources/sources.toml`.
- Run `uv run pytest -q` before a commit.
