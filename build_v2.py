#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
build_v2.py
AI / ML Ecosystem Conceptual Layers -- v2, rendered in the browser.

v1 was built on Plotly's 3-D scene, which cannot place an image at a point
in space at all. Every logo therefore had to be rasterised onto a mesh,
which is why they were soft, small, and why the static export kept coming
out distorted. v2 draws in SVG instead: a logo is a real <image>, so it is
crisp at any zoom, and the layout is ordinary CSS flow, so it reflows.

    python build_v2.py                 # build + open
    python build_v2.py --refresh       # re-fetch logos and rebuild the data
    python build_v2.py --no-show

The output is one self-contained HTML file: d3, the stylesheet, the script
and all 110 logos are inlined, so it works with the network switched off.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from ailayers import dataset                                   # noqa: E402
from ailayers import taxonomy as tx                            # noqa: E402

WEB = os.path.join(HERE, "web")
OUT = os.path.join(HERE, "out")
VENDOR = os.path.join(HERE, "assets", "vendor", "d3.min.js")
CACHE = os.path.join(OUT, "dataset.json")

VIEWS = ('<div class="seg">'
         '<a href="ai_layers_v2.html" class="%s">2D</a>'
         '<a href="ai_layers_v2_3d.html" class="%s">3D</a></div>')

SHELL = """<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s &mdash; v2</title>
<meta name="description" content="%(entities)d entities, %(relations)d curated relationships, %(layers)d conceptual layers.">
<style>%(css)s</style>
<script>/* set the saved theme before first paint so the two views
   never flash a different one at each other */
try{var _t=localStorage.getItem('aiLayersTheme');
if(_t)document.documentElement.dataset.theme=_t;}catch(e){}</script>
</head>
<body>

<button class="chrome-toggle" type="button" title="Collapse the header (F)"
        aria-label="Collapse header"><svg width="14" height="14"
        viewBox="0 0 24 24" fill="none" stroke="currentColor"
        stroke-width="2.6" stroke-linecap="round"><path d="M6 15l6-6 6 6"/>
        </svg></button>

<header>
  <div class="brand">
    <h1>%(title)s <em>v2</em></h1>
    <p>who is in the stack, and what depends on what</p>
  </div>

  <div class="search">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
         stroke="currentColor" stroke-width="2.4"><circle cx="11" cy="11" r="7"/>
      <path d="M20 20l-3.6-3.6"/></svg>
    <input type="search" placeholder="Search entities&hellip;"
           aria-label="Search entities" spellcheck="false">
    <button type="button" title="Clear">&times;</button>
  </div>

  <div class="stats">
    <span class="stat"><b>%(layers)d</b> layers</span>
    <span class="stat"><b>%(entities)d</b> entities</span>
    <span class="stat"><b>%(relations)d</b> links</span>
  </div>

  %(views)s

  <div class="seg" id="theme">
    <button type="button" data-theme="dark" aria-pressed="true">Dark</button>
    <button type="button" data-theme="light" aria-pressed="false">Light</button>
  </div>
</header>

<div class="filters"><span>Relationships</span>%(families)s<button type="button" class="toggle" aria-pressed="false"><i></i>Show all links</button></div>

<main>
  <div class="stage">
    <div class="canvas"><svg aria-hidden="true"></svg></div>
  </div>
  <aside class="empty"></aside>
</main>

<footer>
  <span>Hover a logo to trace its links &middot; click to pin &middot; Esc to close</span>
  <span class="right">GPL-3.0-or-later &middot; &copy; 2026
    M. B. Ghaznavi-Ghoushchi &middot;</span>
</footer>

<script>window.__AILAYERS__=%(data)s;</script>
<script>%(d3)s</script>
<script>%(app)s</script>
</body>
</html>
"""


SHELL3D = """<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s &mdash; v2 &middot; 3D</title>
<style>%(css)s</style>
<script>/* set the saved theme before first paint so the two views
   never flash a different one at each other */
try{var _t=localStorage.getItem('aiLayersTheme');
if(_t)document.documentElement.dataset.theme=_t;}catch(e){}</script>
</head>
<body>

<button class="chrome-toggle" type="button" title="Collapse the header (F)"
        aria-label="Collapse header"><svg width="14" height="14"
        viewBox="0 0 24 24" fill="none" stroke="currentColor"
        stroke-width="2.6" stroke-linecap="round"><path d="M6 15l6-6 6 6"/>
        </svg></button>

<header>
  <div class="brand">
    <h1>%(title)s <em>v2</em></h1>
    <p>nine stacked layers &middot; drag to orbit, scroll to zoom</p>
  </div>
  %(views)s
  <div class="stats">
    <span class="stat"><b>%(layers)d</b> layers</span>
    <span class="stat"><b>%(entities)d</b> entities</span>
    <span class="stat"><b>%(relations)d</b> links</span>
  </div>
  <div class="seg" id="theme">
    <button type="button" data-theme="dark" aria-pressed="true">Dark</button>
    <button type="button" data-theme="light" aria-pressed="false">Light</button>
  </div>
</header>

<div class="bar3">
  <div class="seg view3d">
    <button type="button" data-act="reset">Reset</button>
    <button type="button" data-act="top">Top</button>
    <button type="button" data-act="side">Side</button>
  </div>
  <button type="button" class="toggle spin" aria-pressed="false"
          title="Turn the stack slowly (R)"><i></i>Rotate</button>
  <span class="hint">Hover a logo to trace its links &middot; click to pin
    &middot; drag to take over</span>
</div>

<div class="filters"><span>Relationships</span>%(families)s<button type="button" class="toggle" aria-pressed="false"><i></i>Show all links</button></div>

<main>
%(rail)s
  <div id="scene"><div id="labels"></div></div>
  <aside class="empty"></aside>
</main>

<footer>
  <span>Logos are billboard sprites &mdash; square and crisp from any angle</span>
  <span class="right">GPL-3.0-or-later &middot; &copy; 2026
    M. B. Ghaznavi-Ghoushchi &middot;</span>
</footer>

<script>window.__AILAYERS__=%(data)s;</script>
<script>%(three)s</script>
<script>%(app)s</script>
</body>
</html>
"""


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[2])
    ap.add_argument("--refresh", action="store_true",
                    help="rebuild the dataset (re-reads every logo)")
    ap.add_argument("--logo-px", type=int, default=112)
    ap.add_argument("--no-show", action="store_true")
    ap.add_argument("-o", "--out",
                    default=os.path.join(OUT, "ai_layers_v2.html"))
    args = ap.parse_args(argv)

    problems = tx.validate()
    if problems:
        for p in problems:
            print("taxonomy:", p)
        return 2

    os.makedirs(OUT, exist_ok=True)
    if args.refresh or not os.path.exists(CACHE):
        print("building dataset (reads every logo once) ...")
        dataset.write(CACHE, px=args.logo_px)
    data = json.load(open(CACHE, encoding="utf-8"))
    meta = data["meta"]

    fams = "".join(
        '<button type="button" class="fam" data-fam="%s" '
        'aria-pressed="true" style="--c:%s"><i></i>%s<u>%d</u></button>'
        % (f["key"], f["color"], f["label"], f["count"])
        for f in data["families"])

    page = SHELL % dict(
        views=VIEWS % ("on", ""),
        title=meta["title"],
        layers=meta["layers"], entities=meta["entities"],
        relations=meta["relations"], families=fams,
        css=read(os.path.join(WEB, "style.css")),
        app=read(os.path.join(WEB, "app.js")),
        d3=read(VENDOR),
        data=json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("wrote %s  (%.1f MB, self-contained)"
          % (args.out, os.path.getsize(args.out) / 1e6))
    print("  %d layers / %d entities / %d relations"
          % (meta["layers"], meta["entities"], meta["relations"]))
    if meta["typeset"]:
        print("  name set in type (vendor publishes no usable mark): %s"
              % ", ".join(meta["typeset"]))

    out3d = os.path.join(os.path.dirname(args.out), "ai_layers_v2_3d.html")
    rail = ('<nav class="rail"><h3>Layers</h3>'
            '<button type="button" class="all" data-layer="" '
            'aria-pressed="true">All layers</button>'
            + "".join(
                '<button type="button" data-layer="%s" aria-pressed="false" '
                'style="--c:%s"><i></i>%s<u>%d</u></button>'
                % (L["key"], L["color"], L["title"], L["count"])
                for L in reversed(data["layers"]))
            + '<div class="step">'
              '<button type="button" data-step="up">↑ Up</button>'
              '<button type="button" data-step="down">↓ Down</button>'
              "</div></nav>")

    page3d = SHELL3D % dict(
        rail=rail, families=fams,
        views=VIEWS % ("", "on"),
        title=meta["title"], layers=meta["layers"],
        entities=meta["entities"], relations=meta["relations"],
        css=read(os.path.join(WEB, "style.css")),
        app=read(os.path.join(WEB, "scene3d.js")),
        three=read(os.path.join(HERE, "assets", "vendor", "three.min.js")),
        data=json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    with open(out3d, "w", encoding="utf-8") as fh:
        fh.write(page3d)
    print("wrote %s  (%.1f MB, self-contained)"
          % (out3d, os.path.getsize(out3d) / 1e6))

    if not args.no_show:
        import webbrowser
        webbrowser.open("file:///" + os.path.abspath(args.out).replace("\\", "/"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
