# Model sources

Where ready-made 3D models can be found, and how a person or an agent reaches each place.
This file is written from `sources/sources.toml`. Change that file, then run
`uv run modellib sources --write`.

**Tool** names the commands of this repo that work on the source. **Checked** says what was really tried. "Not checked" lines come from the site's own pages or from other tools, and may be wrong.

## Short list

| Source | Tool | Key | Download |
| --- | --- | --- | --- |
| [Printables](https://www.printables.com) | find, page, get | None | Free models download with no account. |
| [MakerWorld](https://makerworld.com) | find, page | None for search and details | Needs a Bambu account, in the browser. |
| [Thangs](https://thangs.com) | find, page | None for search and details | Needs a free Thangs account, in the browser. |
| [Snapmaker Space](https://space.snapmaker.com/en) | None yet | None | On the page; `Open in Snapmaker Orca` sends it to the slicer. Account use not checked. |
| [Thingiverse](https://www.thingiverse.com) | find, page (written, not tested) | Free app token: thingiverse.com/apps/create, then set THINGIVERSE_TOKEN | With the token. |
| [Cults3D](https://cults3d.com) | None yet | Free key from the account settings | In the browser, with an account. The API does not give files. |
| [MyMiniFactory](https://www.myminifactory.com) | None yet | Free key from the developer settings | With the key, for free models. |
| [Creality Cloud](https://www.crealitycloud.com) | None | None | In the browser, with an account. |
| [Nexprint](https://www.nexprint.com) | None | None | In the browser. |
| [YouMagine](https://www.youmagine.com) | None | None | In the browser. |
| [GitHub](https://github.com) | find, page, get | None for a few searches a minute. GITHUB_TOKEN raises the limit. | Direct file links, or git clone. |
| [GrabCAD Library](https://grabcad.com/library) | None | None | In the browser, with a free account. |
| [TraceParts](https://www.traceparts.com) | None | None | In the browser, with an account. |
| [McMaster-Carr](https://www.mcmaster.com) | None, on purpose | None | In the browser. |
| [NIH 3D](https://3d.nih.gov) | None | Not known | In the browser. |
| [NASA 3D Resources](https://github.com/nasa/NASA-3D-Resources) | page, get (through GitHub) | None | Direct file links. |
| [Smithsonian 3D](https://3d.si.edu) | None | Free api.data.gov key for the API | In the browser. |
| [Sketchfab](https://sketchfab.com) | None | Free token for downloads | With the token, for downloadable models. |
| [Yeggi](https://www.yeggi.com) | None, on purpose | None | On the original site. |
| [STLFinder](https://www.stlfinder.com) | None, on purpose | None | On the original site. |
| [Polyzon API](https://api.polyzon.org) | None yet | Free token from a Polyzon account | On the original site. |
| [Yigo](https://yigo.kvchub.com) | None yet | None | On the original site. |
| [Web search with a site filter](https://www.google.com) | The agent's web search, then `page URL` when the link is from a site with a tool | None | On the original site. |

## Print libraries

### Printables

- **Has:** Large free library run by Prusa. Strong on useful parts. Shows photos of prints by others (makes).
- **Files:** STL, 3MF, STEP, G-code
- **Cost:** Mostly free. Some club and paid models.
- **Reached by:** Site API (GraphQL at api.printables.com). Not official: it can change.
- **Key:** None
- **Download:** Free models download with no account.
- **Tool:** find, page, get
- **For the U1:** Plain STL and 3MF: slice with the U1 profile. Ignore the G-code files, they are for Prusa printers.
- **Checked:** 2026-12-09, PC browser: search and model details answered. Download link not tried. The website page itself showed a bot check; the API did not.
- **Search by hand:** `https://www.printables.com/search/models?q={q}`

### MakerWorld

- **Has:** Bambu Lab's library, growing fast. Every model has print profiles with time, weight and colors, and ratings per profile. Many multi-color models.
- **Files:** 3MF projects (print profiles), STL, STEP
- **Cost:** Mostly free. Some exclusive and paid models.
- **Reached by:** Site API (api.bambulab.com/v1). Not official: it can change.
- **Key:** None for search and details
- **Download:** Needs a Bambu account, in the browser.
- **Tool:** find, page
- **For the U1:** Profiles are 3MF projects for Bambu printers. Open in Snapmaker Orca and switch the printer to the U1; converters exist (josuanbn/bl2u1, Dragon2203/makerworld-to-snapmaker-u1). `page` shows how many colors each profile needs: the U1 has 4.
- **Checked:** 2026-12-09, PC browser: search and model details answered. The site limits fast callers by network address.
- **Search by hand:** `https://makerworld.com/en/search/models?keyword={q}`

### Thangs

- **Has:** Library with many designer memberships, plus search by shape on the website (upload a file, find similar ones).
- **Files:** STL, 3MF, STEP
- **Cost:** Free and members-only models mixed.
- **Reached by:** Site search API (thangs.com/api/search/v5). Not official: it can change.
- **Key:** None for search and details
- **Download:** Needs a free Thangs account, in the browser.
- **Tool:** find, page
- **For the U1:** Plain files: slice with the U1 profile.
- **Checked:** 2026-12-09, PC browser: search and model details answered. Results were Thangs-hosted models; models from other sites were not seen in the API answer.
- **Search by hand:** `https://thangs.com/search/{q}?scope=all`

### Snapmaker Space

- **Has:** Snapmaker's own library (beta since September 2026). Models come with print profiles made for the U1, many multi-color.
- **Files:** 3MF projects for the U1, original STL for some
- **Cost:** Free
- **Reached by:** Web page only. No API found yet. Filters on the page: filament type, nozzle, print time, weight.
- **Key:** None
- **Download:** On the page; `Open in Snapmaker Orca` sends it to the slicer. Account use not checked.
- **Tool:** None yet
- **For the U1:** Best fit: profiles are already for the U1. Look here first for multi-color models.
- **Checked:** 2026-12-09, PC browser: the search page opens. 'cable clip' gave 0 under Featured; the All Models tab was not tried.
- **Search by hand:** `https://space.snapmaker.com/en/models?keyword={q}`

### Thingiverse

- **Has:** The oldest big library. Huge long tail of spare parts and adapters. Quality varies, many old models.
- **Files:** STL, SCAD, some STEP
- **Cost:** Free
- **Reached by:** Official API (api.thingiverse.com).
- **Key:** Free app token: thingiverse.com/apps/create, then set THINGIVERSE_TOKEN
- **Download:** With the token.
- **Tool:** find, page (written, not tested)
- **For the U1:** Plain STL: slice with the U1 profile.
- **Checked:** Not checked: no token yet. Other tools report that Thingiverse blocks automated calls at times.
- **Search by hand:** `https://www.thingiverse.com/search?q={q}&type=things`

### Cults3D

- **Has:** Marketplace with many paid designs: figures, decor, gadgets. Free models too.
- **Files:** STL, 3MF
- **Cost:** Paid and free mixed
- **Reached by:** Official API (GraphQL), search only.
- **Key:** Free key from the account settings
- **Download:** In the browser, with an account. The API does not give files.
- **Tool:** None yet
- **For the U1:** Plain files: slice with the U1 profile.
- **Checked:** Not checked.
- **Search by hand:** `https://cults3d.com/en/search?q={q}`

### MyMiniFactory

- **Has:** Figures and tabletop models, and Scan the World: 3D scans of museum sculptures.
- **Files:** STL
- **Cost:** Paid and free mixed
- **Reached by:** Official API (v2).
- **Key:** Free key from the developer settings
- **Download:** With the key, for free models.
- **Tool:** None yet
- **For the U1:** Plain STL: slice with the U1 profile.
- **Checked:** Not checked.
- **Search by hand:** `https://www.myminifactory.com/search#/?query={q}`

### Creality Cloud

- **Has:** Creality's library. Large, mixed quality.
- **Files:** STL, 3MF
- **Cost:** Mostly free
- **Reached by:** Web page. No public API known.
- **Key:** None
- **Download:** In the browser, with an account.
- **Tool:** None
- **For the U1:** Plain files: slice with the U1 profile.
- **Checked:** Not checked.
- **Search by hand:** `https://www.crealitycloud.com/search?keyword={q}`

### Nexprint

- **Has:** Elegoo's library.
- **Files:** STL, 3MF
- **Cost:** Mostly free
- **Reached by:** Web page. No public API known.
- **Key:** None
- **Download:** In the browser.
- **Tool:** None
- **For the U1:** Plain files: slice with the U1 profile.
- **Checked:** Not checked, also not the search link.
- **Search by hand:** `https://www.nexprint.com/search?keyword={q}`

### YouMagine

- **Has:** Older library from the Ultimaker community. Small, mostly functional parts.
- **Files:** STL
- **Cost:** Free
- **Reached by:** Web page.
- **Key:** None
- **Download:** In the browser.
- **Tool:** None
- **For the U1:** Plain STL: slice with the U1 profile.
- **Checked:** Not checked, also not the search link.
- **Search by hand:** `https://www.youmagine.com/search/designs?search={q}`

## Engineering and code

### GitHub

- **Has:** Models kept as projects: parametric designs (OpenSCAD, CadQuery, build123d), STEP sources, printer mods. Also the U1 community projects.
- **Files:** STL, 3MF, STEP, SCAD, FreeCAD
- **Cost:** Free, each with its own license
- **Reached by:** Official API.
- **Key:** None for a few searches a minute. GITHUB_TOKEN raises the limit.
- **Download:** Direct file links, or git clone.
- **Tool:** find, page, get
- **For the U1:** Parametric projects can be changed to your size before printing: they fit 3D-factory work well.
- **Checked:** 2026-12-09, cloud: search answered.
- **Search by hand:** `https://github.com/search?q={q}+stl&type=repositories`

### GrabCAD Library

- **Has:** Engineering CAD by professionals: machine parts, motors, standard components. Made for design, not for printing.
- **Files:** STEP, SolidWorks, IGES
- **Cost:** Free
- **Reached by:** Web page. No API.
- **Key:** None
- **Download:** In the browser, with a free account.
- **Tool:** None
- **For the U1:** STEP opens in FreeCAD and in the slicer. Good as a reference part to design around.
- **Checked:** Not checked.
- **Search by hand:** `https://grabcad.com/library?query={q}`

### TraceParts

- **Has:** Catalog CAD of real industrial parts from their makers: bearings, profiles, fasteners.
- **Files:** STEP and other CAD
- **Cost:** Free with an account
- **Reached by:** Web page.
- **Key:** None
- **Download:** In the browser, with an account.
- **Tool:** None
- **For the U1:** For exact sizes of bought parts that a print must fit.
- **Checked:** Not checked, also not the search link.
- **Search by hand:** `https://www.traceparts.com/en/search?Keywords={q}`

### McMaster-Carr

- **Has:** Hardware store catalog with a CAD file for almost every screw, nut and fitting.
- **Files:** STEP
- **Cost:** Free to download
- **Reached by:** Web page, by hand only. The site does not allow automated use.
- **Key:** None
- **Download:** In the browser.
- **Tool:** None, on purpose
- **For the U1:** For exact sizes of screws and fittings.
- **Checked:** Not checked.
- **Search by hand:** `https://www.mcmaster.com/{q}`

## Science and museums

### NIH 3D

- **Has:** Science and medicine models from the US National Institutes of Health: molecules, anatomy, lab equipment.
- **Files:** STL, OBJ, GLB
- **Cost:** Free
- **Reached by:** Web page. An API exists.
- **Key:** Not known
- **Download:** In the browser.
- **Tool:** None
- **For the U1:** Plain files: slice with the U1 profile.
- **Checked:** Not checked, also not the search link.
- **Search by hand:** `https://3d.nih.gov/discover?q={q}`

### NASA 3D Resources

- **Has:** Spacecraft, landing sites and asteroids from NASA. Kept as a GitHub repository.
- **Files:** STL, OBJ, 3DS
- **Cost:** Free
- **Reached by:** GitHub: `page` and `get` work on the repository link.
- **Key:** None
- **Download:** Direct file links.
- **Tool:** page, get (through GitHub)
- **For the U1:** Many are display models and need supports.
- **Checked:** Not checked.
- **Search by hand:** `https://github.com/nasa/NASA-3D-Resources/search?q={q}`

### Smithsonian 3D

- **Has:** 3D scans of museum objects from the Smithsonian.
- **Files:** OBJ, GLB, some STL
- **Cost:** Free (open access items)
- **Reached by:** Web page. An open access API exists.
- **Key:** Free api.data.gov key for the API
- **Download:** In the browser.
- **Tool:** None
- **For the U1:** Scans are heavy meshes: check with `inspect` before slicing.
- **Checked:** Not checked, also not the search link.
- **Search by hand:** `https://3d.si.edu/explore?q={q}`

## General 3D, not made for printing

### Sketchfab

- **Has:** Very large library for games and visuals. Most models are not solid and not sized for printing.
- **Files:** GLB, OBJ, FBX
- **Cost:** Paid and free mixed
- **Reached by:** Official API.
- **Key:** Free token for downloads
- **Download:** With the token, for downloadable models.
- **Tool:** None
- **For the U1:** Last resort. Expect repair work; `inspect` shows whether the mesh is closed.
- **Checked:** Not checked.
- **Search by hand:** `https://sketchfab.com/search?q={q}&type=models&features=downloadable`

## Search engines over many sites

### Yeggi

- **Has:** The biggest index of printable models across sites, by its own count about 10 million.
- **Files:** Links to the original sites
- **Cost:** Free to search
- **Reached by:** Web page, by hand. It shows a bot check to programs.
- **Key:** None
- **Download:** On the original site.
- **Tool:** None, on purpose
- **For the U1:** Use when the direct sites find nothing.
- **Checked:** Not checked.
- **Search by hand:** `https://www.yeggi.com/q/{q}/`

### STLFinder

- **Has:** Search over about 19 model sites, by its own count more than 6 million models.
- **Files:** Links to the original sites
- **Cost:** Free to search
- **Reached by:** Web page, by hand. It shows a bot check to programs.
- **Key:** None
- **Download:** On the original site.
- **Tool:** None, on purpose
- **For the U1:** Use when the direct sites find nothing.
- **Checked:** Not checked, also not the search link.
- **Search by hand:** `https://www.stlfinder.com/3dmodels/{q}/`

### Polyzon API

- **Has:** One search API over 22 sites, among them Thingiverse, Cults3D, Printables, MakerWorld, Creality Cloud, MyMiniFactory, Thangs, GrabCAD. A Russian service; answers in Russian or English.
- **Files:** Links to the original sites, with license and file types as filters
- **Cost:** Free: 200 searches a day
- **Reached by:** Its own documented API.
- **Key:** Free token from a Polyzon account
- **Download:** On the original site.
- **Tool:** None yet
- **For the U1:** Could replace several adapters if it proves reliable.
- **Checked:** Not checked: only its documentation page was read. The search link is a guess.
- **Search by hand:** `https://polyzon.org/search?q={q}`

### Yigo

- **Has:** Small open search (about 15,600 models) over Thingiverse, Cults3D and Creality Cloud. It invites assistants to use its JSON search.
- **Files:** Links to the original sites
- **Cost:** Free, 30 searches a minute
- **Reached by:** Open JSON search: /search?q=...
- **Key:** None
- **Download:** On the original site.
- **Tool:** None yet
- **For the U1:** A way to reach Thingiverse results without a token.
- **Checked:** Not checked: only its description for assistants was read.
- **Search by hand:** `https://yigo.kvchub.com/?q={q}`

### Web search with a site filter

- **Has:** Works for any site, also those with no tool here. Finds guides, videos and forum threads about a model too.
- **Files:** Links
- **Cost:** Free
- **Reached by:** The agent's own web search, with `site:` in the query, for example `drawer handle site:printables.com`.
- **Key:** None
- **Download:** On the original site.
- **Tool:** The agent's web search, then `page URL` when the link is from a site with a tool
- **For the U1:** The fallback for every source marked 'None' under tool.
- **Checked:** 2026-12-09, cloud: web search found models and MCP servers this way.
- **Search by hand:** `https://www.google.com/search?q={q}+site%3Aprintables.com`
