#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
dataset.py -- turn the curated taxonomy into one JSON payload for the web app.

v3 renders in the browser with SVG, so a logo is a real <image> element and
stays crisp at any zoom. That is the whole reason for moving off Plotly: its
3-D scene cannot place an image at all, so every logo had to be rasterised
onto a mesh, which is why they were soft and small.

Logos are emitted as trimmed, transparent PNG data URIs. No card plate is
baked in any more -- the chip around a logo is drawn with CSS, so it can be
themed, hovered and animated.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from __future__ import annotations

import base64
import io
import json
import os

from . import glyphs
from . import logos
from . import taxonomy as tx

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

#: relation kind -> (family key, label)
FAMILIES = {
    "supplies": ("supply", "Supply chain"),
    "fabricates": ("supply", "Supply chain"),
    "codesigns": ("supply", "Supply chain"),
    "powers": ("power", "Power & hosting"),
    "hosts": ("power", "Power & hosting"),
    "trains": ("data", "Data & retrieval"),
    "labels": ("data", "Data & retrieval"),
    "indexes": ("data", "Data & retrieval"),
    "authored": ("lab", "Lab output"),
    "builds": ("lab", "Lab output"),
    "publishes": ("lab", "Lab output"),
    "serves": ("serving", "Model serving"),
    "basis": ("serving", "Model serving"),
    "adjacent": ("serving", "Model serving"),
    "standardises": ("protocol", "Protocol (MCP / A2A)"),
    "underlies": ("protocol", "Protocol (MCP / A2A)"),
    "extends": ("protocol", "Protocol (MCP / A2A)"),
    "operates": ("domain", "Domain & design loop"),
    "curates": ("domain", "Domain & design loop"),
    "implements": ("domain", "Domain & design loop"),
    "enables": ("embody", "Embodiment"),
    "policies": ("embody", "Embodiment"),
    "minds": ("embody", "Embodiment"),
    "embodies": ("embody", "Embodiment"),
    "benchmarked": ("gov", "Evaluation & governance"),
    "instrumented": ("gov", "Evaluation & governance"),
    "audited": ("gov", "Evaluation & governance"),
    "in_scope": ("gov", "Evaluation & governance"),
    "regulates": ("gov", "Evaluation & governance"),
    "informs": ("gov", "Evaluation & governance"),
    "assists": ("human", "Human loop"),
    "reports": ("human", "Human loop"),
    "designs": ("human", "Human loop"),
    "research": ("human", "Human loop"),
    "tooling": ("human", "Human loop"),
}

FAMILY_ORDER = ["supply", "power", "data", "lab", "serving", "protocol",
                "domain", "embody", "gov", "human"]

FAMILY_COLORS = {
    "supply":   "#22D3EE",
    "power":    "#3B82F6",
    "data":     "#84CC16",
    "lab":      "#A855F7",
    "serving":  "#EC4899",
    "protocol": "#8B5CF6",
    "domain":   "#10B981",
    "embody":   "#F97316",
    "gov":      "#94A3B8",
    "human":    "#EAB308",
}


# --------------------------------------------------------------------------- #
#  Logos
# --------------------------------------------------------------------------- #

def logo_data_uri(entity, px: int = 112):
    """
    Trimmed, transparent PNG data URI for one entity, as (uri, how).

    `how` is the acquisition source, or "wordmark" when the vendor publishes
    nothing bigger than a favicon and the name was set in type instead --
    see logos.best_mark. Either way something is always returned.

    The source icons arrive with wildly different padding; trimming to the
    alpha bounding box and re-centring makes every chip optically consistent,
    which is most of what separates a tidy grid of logos from a messy one.
    """
    from PIL import Image

    img, how = logos.best_mark(entity, px=px * 2)
    img = img.convert("RGBA")
    box = img.split()[-1].getbbox()
    if box:
        img = img.crop(box)
    w, h = img.size
    if max(w, h) == 0:
        return "", how
    scale = (px * 0.92) / max(w, h)
    img = img.resize((max(1, int(round(w * scale))),
                      max(1, int(round(h * scale)))), Image.LANCZOS)
    canvas = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    canvas.alpha_composite(img, ((px - img.size[0]) // 2,
                                 (px - img.size[1]) // 2))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG", optimize=True)
    return ("data:image/png;base64,"
            + base64.b64encode(buf.getvalue()).decode(), how)


def glyph_data_uri(entity) -> str:
    """
    The four top-layer entities are people and machines, not brands, so they
    are drawn rather than fetched -- gold humans, silver humanoids, as SVG
    so they stay sharp at any size.

    glyphs.py authors them with y pointing up and the feet at 0; SVG's y
    points down, so the transform flips and centres them.
    """
    build = glyphs.FIGURES.get(entity.name)
    if build is None:
        return ""
    parts = build()
    paths = []
    for poly, col in parts:
        d = "M" + " L".join("%.4f,%.4f" % (x, y) for x, y in poly) + " Z"
        paths.append('<path d="%s" fill="%s"/>' % (d, col))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-0.55 -0.06 1.1 1.14">'
           '<g transform="scale(1,-1) translate(0,-1.02)">%s</g></svg>'
           % "".join(paths))
    return "data:image/svg+xml;base64," + base64.b64encode(
        svg.encode("utf-8")).decode()


# --------------------------------------------------------------------------- #
#  Payload
# --------------------------------------------------------------------------- #

def build(px: int = 112, verbose: bool = True) -> dict:
    by_name = tx.by_name()

    degree = {}
    for r in tx.RELATIONS:
        degree[r.src] = degree.get(r.src, 0) + 1
        degree[r.dst] = degree.get(r.dst, 0) + 1

    entities = []
    typeset = []
    for i, e in enumerate(tx.ENTITIES, 1):
        uri, how = glyph_data_uri(e), "glyph"
        if not uri:
            uri, how = logo_data_uri(e, px=px)
        if how == "wordmark":
            typeset.append(e.name)
        entities.append(dict(
            id=e.slug, name=e.name, label=e.label, layer=e.layer,
            group=e.group, note=e.note, status=e.status, color=e.color,
            weight=round(e.weight, 3), domain=e.domain or "",
            degree=degree.get(e.name, 0), logo=uri))
        if verbose and i % 25 == 0:
            print("   logos %d/%d" % (i, len(tx.ENTITIES)))

    layers = [dict(key=L.key, title=L.title, subtitle=L.subtitle,
                   color=L.color, index=i,
                   groups=tx.groups_of(L.key),
                   count=len(tx.entities_of(L.key)))
              for i, L in enumerate(tx.LAYERS)]

    fam_count = {}
    relations = []
    for r in tx.RELATIONS:
        fam = FAMILIES.get(r.kind, ("human", "Human loop"))[0]
        fam_count[fam] = fam_count.get(fam, 0) + 1
        relations.append(dict(s=by_name[r.src].slug, t=by_name[r.dst].slug,
                              kind=r.kind, fam=fam, w=round(r.weight, 2)))

    families = [dict(key=k, label=next(v[1] for v in FAMILIES.values()
                                       if v[0] == k),
                     color=FAMILY_COLORS[k], count=fam_count.get(k, 0))
                for k in FAMILY_ORDER if fam_count.get(k)]

    return dict(
        meta=dict(title="AI / ML Ecosystem Conceptual Layers", version="v3",
                  layers=len(layers), entities=len(entities),
                  relations=len(relations), typeset=typeset),
        layers=layers, entities=entities, relations=relations,
        families=families)


def write(path: str = None, px: int = 112) -> str:
    path = path or os.path.join(ROOT, "out", "dataset.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = build(px=px)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))
    return path


if __name__ == "__main__":
    p = write()
    size = os.path.getsize(p) / 1e6
    d = json.load(open(p, encoding="utf-8"))
    print("wrote %s (%.1f MB)" % (p, size))
    print("  %d layers / %d entities / %d relations / %d families"
          % (len(d["layers"]), len(d["entities"]), len(d["relations"]),
             len(d["families"])))
    ts = d["meta"]["typeset"]
    print("  name set in type (no usable mark): %d %s" % (len(ts), ts))
