# YARPOSE.ML.Conceptual.Layers — v2

An interactive map of the AI/ML ecosystem as a stack of conceptual layers.

Version 2 of [YARPOSE.ML.Conceptual.Layers](https://github.com/yarpose/YARPOSE.ML.Conceptual.Layers)
(v1, 2025 — Plotly 3-D). Rebuilt twice over, in **two linked views**:

| | |
|---|---|
| **`ai_layers_v2.html`** | D3 + SVG. The layered reading — flat, dense, searchable. |
| **`ai_layers_v2_3d.html`** | Three.js. Nine plates you orbit, logos as billboard sprites. |

A switch in the header moves between them. Both are self-contained offline
files built from the same `taxonomy.py`.

```bash
pip install -r requirements.txt
python build_v2.py
```

---

## Why it moved off Plotly

v1 was a 3-D Plotly scene, and that turned out to be the wrong tool for a
logo-heavy diagram for one hard reason:

> **Plotly's 3-D scene cannot place an image at a point in space.**
> `layout.images` is 2-D only.

So every logo had to be rasterised onto a `Mesh3d` quad with per-vertex
colours. That single constraint caused everything else: logos were soft
(a 22-cell mesh stretched over ~45 screen pixels), they were tiny (2.3% of
a plate's width, because the geometry that avoided overlap forced the plates
huge), and the static export kept distorting because a quad's shape depended
on a camera elevation that had to be matched by hand.

Both v3 views fix that at the root:

- **2-D** — a logo is an SVG `<image>`. Crisp at any zoom, the browser does
  the layout, 1.3 MB instead of 11 MB.
- **3-D** — a logo is a **texture on a billboard sprite**. A sprite always
  faces the camera, so every logo is square and crisp from *any* angle, at
  any zoom, with no counter-stretching and no camera bookkeeping. This is
  the thing Plotly simply could not do, and it is why the 3-D view needed a
  different engine rather than more tuning.

| | v1 (Plotly 3-D) | v2 (D3 + SVG) |
|---|---|---|
| Logos | rasterised onto meshes, ~45 px, soft | real `<image>`, crisp at any zoom |
| File size | 11 MB | **1.3 MB** |
| Layout | hand-computed 3-D geometry | CSS flow, reflows at any width |
| Links | 236 lines drawn over every logo | revealed on hover, never cross a chip |
| Detail | hover tooltip | side panel with every relationship, by kind |
| Search | — | live, filters layers and groups |
| Export | distorted; needed self-calibration | the page *is* the artefact |

---

## What it does

- **Hover any logo** — its relationships light up across the stack, colour-coded
  by kind, and everything else dims.
- **Click to pin** — a side panel lists what it *depends on* and what it
  *feeds*, each with the relationship kind. Click any row to jump there.
- **Search** — filters chips live; empty groups and layers fold away.
- **Filter by relationship family** — ten togglable families.
- **Show all links** — the full 236-link web, for when you want the whole
  picture rather than one node's neighbourhood.
- **Dark / light** — the choice is stored and shared, so switching theme in one
  view carries into the other.
- **Collapse the chrome** — the chevron at the top right, or <kbd>F</kbd>, folds
  the header and filter bar upward for a full-height canvas. Works in both views.
- It reflows from desktop down to phone width.

The diagram is deliberately **calm by default**: links are invisible until you
hover. Drawing all 236 at once was the single biggest reason v2 looked noisy.

---

## The 3-D view

Nine translucent plates, stacked, each a circle in plan. Entities sit on
concentric rings as billboard sprites carrying the same chip as the 2-D view
— rounded card, logo, accent bar — so the two reads look like one product.

- **Drag to orbit, scroll to zoom.** Hand-rolled spherical controls with
  inertia; the stock OrbitControls is a separate ES module and this has to
  stay one offline file.
- **Hover or click a logo** and its links appear as curves bowed through the
  core, colour-coded by family, with labels on the focused node and its
  neighbours. Everything else dims.
- **Labels are projected DOM**, not canvas sprites — real text, real CSS,
  crisp at any zoom, and only drawn for what is in focus.
- **Visit one layer and stay there.** The rail on the left flies the camera to
  any layer and parks it just above that plate, names every entity on it, and
  fades the rest of the stack back — out-of-layer chips stop taking the pointer
  too, so you can read one layer without catching the one behind it.
  <kbd>↑</kbd> / <kbd>↓</kbd> step through the stack, **All layers** pulls back
  to the whole thing, and dragging or scrolling at any moment cancels the flight
  and hands the camera back to you.
- **Rotate** turns the stack slowly on its axis (<kbd>R</kbd>) — for a screen
  recording, or just to read the shape of it. Grabbing the scene takes over;
  releasing hands it back.
- **The same relationship filters as the 2-D view** — ten togglable families,
  plus **Show all links** for the whole 236-link web. Parked on a layer,
  *show all* means **that layer's** web, which is the only way 236 curves at
  once stays readable.
- **Reset / Top / Side** camera presets. Clicking a row in the panel flies to
  that entity and brings its layer to eye level.

Same calm-by-default rule as the 2-D view: links are invisible until you ask
for them.

## The stack

```
  Humans & Humanoids          gold figures, silver figures
  Evaluation, Safety & Gov.   benchmarks, observability, institutes, regulation
  Embodied AI & Humanoids     bodies for the models
  Domain-Specific AI          EDA, medicine, law, biology, research
  Agents & Protocols          MCP, coding agents, orchestration, routing
  Foundation Models           frontier labs & open-weight families
  Data & Retrieval            corpora, labelling, vector stores
  Compute & Cloud Fabric      hyperscalers, neoclouds, gigawatt campuses
  Silicon & Foundry           wafers, GPUs, accelerators, HBM
```

9 layers · 110 entities · 236 curated relationships.

Entities sit in contiguous sub-groups within each layer (`Commercial EDA` /
`Open & Research EDA`, `US Frontier` / `China` / `Europe` …), so position
carries meaning.

**The entity list is a point of view, not a dataset.** It is one informed
reading of the landscape as of late 2026, assembled partly from secondary
sources. Treat it as an editorial survey and curate it to your own — see
below.

### Since v1

New: the compute/neocloud layer (CoreWeave, Nebius, Stargate), the Chinese
open-weight labs (DeepSeek, Qwen, Kimi, GLM), agent protocols (**MCP**, A2A)
and coding agents, the data substrate (Common Crawl, Scale AI, pgvector),
evaluation and governance (LMArena, METR, UK AISI, EU AI Act, NIST AI RMF),
robot foundation models (Physical Intelligence, Skild, GR00T) and humanoid
vendors.

EDA is deliberately the deepest group — **Commercial** (Synopsys.ai, Cadence
Cerebrus, Siemens Solido, Empyrean) and **Open & Research** (AlphaChip,
OpenROAD, SemiKong, ChipNeMo, RTL-Coder) — with its dataset (CircuitNet) in
the Data layer and its benchmark (VerilogEval) in Governance, where they
actually belong. Those tools also close the only downward loop in the
diagram: AlphaChip → Google TPU, Synopsys.ai → NVIDIA. AI designs the chips
that run AI.

---

## Curating it

`ailayers/taxonomy.py` is the **only** file that knows who is in the
ecosystem. To add an entity:

```python
Entity("Your Lab", "models", "Europe",
       "One sentence that shows in the panel.",
       domain="yourlab.ai",        # used to fetch the logo
       color="#FA520F",            # brand colour -> chip accent
       weight=1.2, status="rising")
```

and a relationship:

```python
Relation("Your Lab", "OpenRouter", "serves", 1.1)
```

`validate()` catches typos in endpoints, unknown layers and slug collisions,
and runs on every build:

```bash
python ailayers/taxonomy.py
```

Then `python build_v3.py --refresh` to rebuild.

---

## Logos

Resolved once at build time and cached in `assets/logos/`. Every source is
tried and the one with the **largest trimmed artwork wins** — the first hit is
routinely a 16×16 favicon while a 180 px mark sits one URL away:

1. `assets/logos/override/<slug>.png` — **drop a file here to override anything**
2. `<domain>/apple-touch-icon.png`
3. Google favicon service at 256 px
4. DuckDuckGo icon service

### The quality floor

Then the part that matters most. Some vendors publish **nothing but a 16×16
favicon** — TSMC, AMD, Synopsys, Cadence and SK hynix among them. Their own
site, Google and DuckDuckGo all return the identical ICO; there is no better
source to find. Stretching 16 px across a 112 px chip was the ugliest thing
in the diagram.

So below `MIN_MARK_PX` (20 px of actual artwork) the mark is discarded and the
name is **set in type** instead, in the brand colour, fitted to the chip and
rendered at 2× for a sharpening downsample. Crisp type reads better than a
smear and looks deliberate rather than broken.

The floor is set at 20 rather than higher on purpose: a simple glyph still
survives that upscale — Physical Intelligence's **π** is 23 px and keeps its
mark — while nothing survives 16.

11 of 110 are currently set in type: TSMC, AMD, SK hynix, Synopsys.ai,
Cadence Cerebrus (favicon-only) and CircuitNet, Synthetic Data, Empyrean,
OpenROAD, SemiKong, RTL-Coder (no mark published at all). The four
human/humanoid entities are **drawn** instead — gold humans, silver
humanoids, inline SVG from `ailayers/glyphs.py`.

```bash
python -m ailayers.logos --audit     # every mark, its size, how it is drawn
python -m ailayers.logos --upgrade   # re-check small cached marks (threaded)
```

`--audit` ends with the exact `override/<slug>.png` filename for anything set
in type, so replacing one is a single file drop.

Logos are trimmed to their alpha bounding box and re-centred, which is most
of what separates a tidy grid from a messy one.

---

## Offline by construction

The exported HTML requests nothing from the network — verified: zero external
`src`/`href`, no webfonts, three inline `<script>` tags. D3, the stylesheet,
the script and all 104 logos are embedded. The network is touched only at
**build** time, to fetch logos, once per machine.

---

## Files

```
build_v2.py                entry point / CLI
web/
  style.css                the visual system, shared by both views
  app.js                   2-D: layout measurement, links, interaction
  scene3d.js               3-D: plates, billboard sprites, orbit, picking
ailayers/
  taxonomy.py              THE DATA — layers, entities, relationships
  dataset.py               taxonomy + logos -> one JSON payload
  logos.py                 logo fetch, cache, trim
  glyphs.py                human & humanoid vector figures
assets/vendor/d3.min.js    vendored D3 7.9      (2-D)
assets/vendor/three.min.js vendored Three r147   (3-D, UMD build)
assets/logos/              logo cache (raw/, override/)
out/                       generated HTML and dataset.json
```

### Options

```
--refresh                  rebuild the dataset (re-reads every logo)
--logo-px N                logo raster size (default 112)
--no-show                  write the file without opening a browser
-o, --out PATH             output path (default out/ai_layers_v3.html;
                           the 3-D file is written alongside it)
```

### Three notes for anyone extending it

- **Layout is measured, not computed.** Chips flow in ordinary CSS; the script
  then reads back where they landed and draws the curves to match. A
  `ResizeObserver` redraws when images load late or the window changes. This
  is why it reflows cleanly — and it is exactly what was impossible while the
  layout lived inside a 3-D scene.
- **Never set `stroke-opacity` on `.link` in CSS.** A CSS declaration outranks
  an SVG presentation attribute, so a rule there silently pins every link and
  nothing lights up. The script owns it.
- **Three.js must be the UMD build.** r147's `build/three.min.js` still ships
  one; later releases are ESM-only, which cannot be inlined into a single
  offline file without a bundler.

---

## Legacy

The Plotly build is still in the tree (`AI_ML_3D_CLayers_v2.py`,
`ailayers/render3d.py`, `ailayers/page.py`) and still works. It shares the
same `taxonomy.py`, so curating the data updates both.

## Demo View

[AL_ML_V2_Demo](media/AL_ML_V2_Demo.mp4)
![AL_ML_V2_Demo](media/AL_ML_V2_Demo.gif)

## License

GNU General Public License v3 or later.
Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi.

Vendor logos are the trademarks of their respective owners, fetched at build
time for identification only; they are not redistributed with the source.

<p>
<a href="https://github.com/yarpose" rel="nofollow noreferrer">
    <img src="media/GH.png" alt="github"> YARPOSE - A Dejavu project in EDA
  </a><br>
  <a href="https://www.linkedin.com/in/ghaznavi-ghoushchi" rel="nofollow noreferrer">
    <img src="media/LI.png" alt="linkedin"> M. B. Ghaznavi-Ghoushchi
  </a> &nbsp; 
  <a href="https://github.com/ghoushchi" rel="nofollow noreferrer">
    <img src="media/GH.png" alt="github"> ghoushchi
  </a>
</p>

