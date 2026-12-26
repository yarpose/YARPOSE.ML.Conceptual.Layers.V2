#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
render3d.py -- the v2 interactive 3-D figure.

What changed versus v1
----------------------
* Real vendor logos.  Plotly cannot place an <img> in a 3-D scene, so each
  logo is rasterised into a small card (logos.py) and painted onto a
  Mesh3d quad via per-vertex colours.  All cards live in ONE merged mesh.
* Cards lean outward like lecterns, so whichever side of the ring faces the
  camera is always the readable side -- a flat-on-the-floor layout would be
  badly foreshortened, and a fixed-facing billboard would vanish edge-on when
  you orbit.
* Humans (gold) and humanoids (silver) are drawn as actual vector figures
  (glyphs.py), as cross-billboards so they read from any azimuth.
* Every layer gets a solid coloured deck -- fill, bright edge band and a thick
  rim in its own hue -- so the seven strata are unmistakably separate floors
  rather than one cloud of points.
* Edges are curated relationships bowed through the core, not v1's complete
  bipartite hairball, and are grouped into togglable semantic families.
* Dark and light themes, switchable in the page.  Logo cards sit on a
  brand-tinted plate rather than on the scene background, which is what lets a
  single card mesh serve both themes.
* No external assets: system fonts only, and plotly.js is vendored locally.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np
import plotly.graph_objects as go

from . import glyphs, logos
from . import taxonomy as tx

# --------------------------------------------------------------------------- #
#  Theme
# --------------------------------------------------------------------------- #

#: Local system fonts only -- no webfont is ever requested, so the exported
#: HTML renders identically with the network switched off.
FONT = "Segoe UI, system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif"

THEMES: Dict[str, dict] = {
    "dark": dict(
        paper="#0B1120", scene="#0B1120",
        fg="#E8EEF6", muted="#94A3B8",
        rim_mix=0.00, spoke="#334155",
        spine="#1E293B",
        legend_bg="rgba(15,23,42,0.80)", legend_border="#334155",
        hover_bg="#1E293B", hover_border="#475569",
        menu_bg="#1E293B", menu_border="#334155",
        edge_opacity=0.20,
    ),
    "light": dict(
        paper="#EEF2F7", scene="#F4F7FB",
        fg="#0F172A", muted="#475569",
        rim_mix=0.22, spoke="#CBD5E1",
        spine="#CBD5E1",
        legend_bg="rgba(255,255,255,0.90)", legend_border="#CBD5E1",
        hover_bg="#FFFFFF", hover_border="#94A3B8",
        menu_bg="#FFFFFF", menu_border="#CBD5E1",
        edge_opacity=0.32,
    ),
}
DEFAULT_THEME = "dark"

#: Camera of the default view, in degrees. Cards are built parallel to this
#: view's screen plane, and the layers are laid out in its basis, so every
#: logo reads square and nothing hides behind anything.
DEFAULT_AZ = -90.0
DEFAULT_EL = 7.5

def ring_pitch() -> float:
    """Arc spacing between tiles. Generous on purpose: it also sets the
    plate radius, and a wider plate is what gives each logo room to be big."""
    return RING_SPREAD * CARD_BASE


def ring_radii():
    """(outer, inner) ring radii, sized to hold the busiest layer."""
    r_out = 14.0 * ring_pitch() / (2.0 * math.pi)
    return r_out, r_out * 0.52



RING_SPREAD = 2.60          # pitch as a multiple of tile size
PLATE_PAD = 0.80           # plate margin beyond the outermost tile edge
BAND_W = 0.30              # width of the bright rim band
R_HUMAN_RING = 5.00        # ring radius for the four top-layer figures

#: A deck is opaque enough to read as a floor on either theme, so it never
#: needs restyling when the theme changes.
DECK_FILL_OPACITY = 0.13
DECK_BAND_OPACITY = 0.52

CARD_BASE = 1.30
CARD_PX = 128               # raster resolution of each logo card
CARD_GRID = 28             # mesh cells per card edge (quality vs file size)

FIG_HEIGHT = 2.80          # height of the human / humanoid figures
EDGE_PULL = 0.34           # 0 = edges collapse onto the axis, 1 = straight

#: relation kind -> (family label, dark colour, light colour)
EDGE_FAMILIES: Dict[str, Tuple[str, str, str]] = {
    "supplies":     ("Supply chain", "#67E8F9", "#0E7490"),
    "fabricates":   ("Supply chain", "#67E8F9", "#0E7490"),
    "codesigns":    ("Supply chain", "#67E8F9", "#0E7490"),
    "powers":       ("Power & hosting", "#60A5FA", "#1D4ED8"),
    "hosts":        ("Power & hosting", "#60A5FA", "#1D4ED8"),
    "trains":       ("Data & retrieval", "#A3E635", "#4D7C0F"),
    "labels":       ("Data & retrieval", "#A3E635", "#4D7C0F"),
    "indexes":      ("Data & retrieval", "#A3E635", "#4D7C0F"),
    "benchmarked":  ("Evaluation & governance", "#CBD5E1", "#475569"),
    "instrumented": ("Evaluation & governance", "#CBD5E1", "#475569"),
    "audited":      ("Evaluation & governance", "#CBD5E1", "#475569"),
    "in_scope":     ("Evaluation & governance", "#CBD5E1", "#475569"),
    "regulates":    ("Evaluation & governance", "#CBD5E1", "#475569"),
    "informs":      ("Evaluation & governance", "#CBD5E1", "#475569"),
    "authored":     ("Lab output", "#C084FC", "#7E22CE"),
    "builds":       ("Lab output", "#C084FC", "#7E22CE"),
    "publishes":    ("Lab output", "#C084FC", "#7E22CE"),
    "serves":       ("Model serving", "#F472B6", "#BE185D"),
    "basis":        ("Model serving", "#F472B6", "#BE185D"),
    "adjacent":     ("Model serving", "#F472B6", "#BE185D"),
    "standardises": ("Protocol (MCP / A2A)", "#A78BFA", "#5B21B6"),
    "underlies":    ("Protocol (MCP / A2A)", "#A78BFA", "#5B21B6"),
    "extends":      ("Protocol (MCP / A2A)", "#A78BFA", "#5B21B6"),
    "operates":     ("Domain operation", "#34D399", "#047857"),
    "curates":      ("Domain operation", "#34D399", "#047857"),
    "implements":   ("Domain operation", "#34D399", "#047857"),
    "enables":      ("Embodiment", "#FB923C", "#C2410C"),
    "policies":     ("Embodiment", "#FB923C", "#C2410C"),
    "minds":        ("Embodiment", "#FB923C", "#C2410C"),
    "embodies":     ("Embodiment", "#FB923C", "#C2410C"),
    "assists":      ("Human loop", "#FBBF24", "#A16207"),
    "reports":      ("Human loop", "#FBBF24", "#A16207"),
    "designs":      ("Human loop", "#FBBF24", "#A16207"),
    "research":     ("Human loop", "#FBBF24", "#A16207"),
    "tooling":      ("Human loop", "#FBBF24", "#A16207"),
}
FAMILY_ORDER = ["Supply chain", "Power & hosting", "Data & retrieval",
                "Lab output", "Model serving", "Protocol (MCP / A2A)",
                "Domain operation", "Embodiment",
                "Evaluation & governance", "Human loop"]
FAMILY_COLORS = {f: (d, l) for (f, d, l) in EDGE_FAMILIES.values()}


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _shade(color: str, toward: str, t: float) -> str:
    a, b = _hex(color), _hex(toward)
    return "#%02X%02X%02X" % tuple(
        int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# --------------------------------------------------------------------------- #
#  Layout
# --------------------------------------------------------------------------- #

def _basis():
    """(screen-right, toward-the-viewer) unit vectors, both horizontal."""
    a = math.radians(DEFAULT_AZ)
    return (np.array([-math.sin(a), math.cos(a), 0.0]),
            np.array([math.cos(a), math.sin(a), 0.0]))


def _ring_capacity(r: float) -> int:
    return max(1, int((2.0 * math.pi * r) // ring_pitch()))


def _plate(items, r_out: float, r_in: float):
    """
    Place `items` on concentric rings, outer ring first.

    Entities arrive ordered by sub-group, and each ring is filled in that
    order starting at the back and running clockwise, so a group stays a
    contiguous arc.

    Returns {name: (u, v)} with u across the screen and v toward the viewer.
    """
    if not items:
        return {}
    cap = _ring_capacity(r_out)
    rings = [(items[:cap], r_out), (items[cap:], r_in)]
    pos = {}
    for members, r in rings:
        n = len(members)
        if not n:
            continue
        for i, e in enumerate(members):
            a = 2.0 * math.pi * i / n
            pos[e.name] = (r * math.sin(a), -r * math.cos(a))
    return pos


def _uv(x: float, y: float):
    """World (x, y) back to plate coordinates (u across, v toward viewer)."""
    right, viewer = _basis()
    return (x * right[0] + y * right[1], x * viewer[0] + y * viewer[1])


def _world(u: float, v: float, z: float):
    right, viewer = _basis()
    p = right * u + viewer * v
    return float(p[0]), float(p[1]), z


def build_layout():
    """{name: (x, y, z, 0)} for every entity, laid flat on its plate."""
    pos, sectors = {}, {}
    for L in tx.LAYERS:
        ents = tx.entities_of(L.key)
        if L.key == "human":
            p = _plate(ents, R_HUMAN_RING, R_HUMAN_RING)
        else:
            p = _plate(ents, *ring_radii())
        for n, (u, v) in p.items():
            x, y, _ = _world(u, v, L.z)
            pos[n] = (x, y, L.z, 0.0)
        sectors[L.key] = []
    return pos, sectors


def plate_radius() -> float:
    """Plate radius: the outer ring plus half a tile plus a margin."""
    r_out, _r_in = ring_radii()
    return r_out + CARD_BASE * 0.5 + PLATE_PAD


# --------------------------------------------------------------------------- #
#  Geometry helpers
# --------------------------------------------------------------------------- #

def _view_axes(az_deg: float = None, el_deg: float = None):
    """Screen right / up / normal of the default camera, in world coords."""
    a = math.radians(DEFAULT_AZ if az_deg is None else az_deg)
    e = math.radians(DEFAULT_EL if el_deg is None else el_deg)
    right = np.array([-math.sin(a), math.cos(a), 0.0])
    up = np.array([-math.cos(a) * math.sin(e),
                   -math.sin(a) * math.sin(e), math.cos(e)])
    return right, up, np.cross(right, up)


def tile_size(entity) -> float:
    return CARD_BASE * (0.86 + 0.14 * entity.weight)


def _card_geometry(arr: np.ndarray, anchor, size: float, v0: int):
    """
    One logo tile, standing on the plate and parallel to the screen plane.

    This is deliberately NOT a flat tile lying on the plate. A flat tile has
    to be counter-stretched by 1/sin(elevation) to come back out square, and
    that only works if the stretch matches the camera exactly -- it is
    fragile, and it made every logo render at roughly half width. A quad
    built in the view's own basis is square under this projection no matter
    what the elevation is.
    """
    n = CARD_GRID
    px = arr.shape[0]
    right, up, _n = _view_axes()
    centre = np.asarray(anchor, dtype=float) + up * (size * 0.5)

    gi = np.linspace(-0.5, 0.5, n + 1)
    gx, gy = np.meshgrid(gi, gi)
    fx = gx.ravel()
    fy = gy.ravel()
    verts = (centre[None, :]
             + right[None, :] * (fx * size)[:, None]
             + up[None, :] * (fy * size)[:, None])

    cols = np.clip(((fx + 0.5) * (px - 1)).round().astype(int), 0, px - 1)
    rows = np.clip(((0.5 - fy) * (px - 1)).round().astype(int), 0, px - 1)
    colors = ["#%02X%02X%02X" % tuple(c) for c in arr[rows, cols]]

    idx = np.arange((n + 1) * (n + 1)).reshape(n + 1, n + 1)
    a = idx[:-1, :-1].ravel()
    b = idx[:-1, 1:].ravel()
    c = idx[1:, 1:].ravel()
    d = idx[1:, :-1].ravel()
    return (verts, np.concatenate([a, a]) + v0,
            np.concatenate([b, c]) + v0, np.concatenate([c, d]) + v0, colors)


def _circle(r: float, z: float, n: int = 220):
    """A circle in PLAN, in world coordinates."""
    right, viewer = _basis()
    a = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    u = r * np.sin(a)
    v = -r * np.cos(a)
    return np.column_stack([right[0] * u + viewer[0] * v,
                            right[1] * u + viewer[1] * v,
                            np.full(n, z)])


def _circle_fill(r: float, z: float, n: int = 220):
    ring = _circle(r, z, n)
    verts = np.vstack([[0.0, 0.0, z], ring])
    i = np.zeros(n, dtype=int)
    j = np.arange(1, n + 1)
    k = np.concatenate([np.arange(2, n + 1), [1]])
    return verts, i, j, k


def _circle_band(r: float, w: float, z: float, n: int = 220):
    outer = _circle(r, z, n)
    inner = _circle(max(0.1, r - w), z, n)
    verts = np.vstack([inner, outer])
    i, j, k = [], [], []
    for a in range(n):
        b = (a + 1) % n
        i += [a, a]
        j += [b, n + b]
        k += [n + b, n + a]
    return verts, np.array(i), np.array(j), np.array(k)


def _bezier(p0, p1, segments: int = 16, pull: float = EDGE_PULL):
    """
    Quadratic Bezier bowed toward the central axis.

    Drawing every edge through the core turns what would be a straight-line
    tangle into a legible vortex, and makes the layer-to-layer flow visible.
    """
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    ctrl = (p0 + p1) / 2.0
    ctrl[0] *= pull
    ctrl[1] *= pull
    t = np.linspace(0.0, 1.0, segments)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * ctrl + t ** 2 * p1


# --------------------------------------------------------------------------- #
#  Trace builders
# --------------------------------------------------------------------------- #

BAND_W = 0.46


def _deck_traces(T):
    """Per-layer decks: a shallow filled ellipse plus a bright edge band."""
    out = []
    for L in tx.LAYERS:
        v, i, j, k = _circle_fill(plate_radius() - BAND_W, L.z)
        out.append(go.Mesh3d(
            x=v[:, 0], y=v[:, 1], z=v[:, 2], i=i, j=j, k=k,
            color=L.color, opacity=DECK_FILL_OPACITY, flatshading=True,
            lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0),
            text=("<b>%s</b><br><span style='color:%s'>%s</span>"
                  % (L.title, T["muted"], L.subtitle)),
            hoverinfo="text", hovertemplate="%{text}<extra></extra>",
            showlegend=False, name="deck %s" % L.key))
        v, i, j, k = _circle_band(plate_radius(), BAND_W, L.z)
        out.append(go.Mesh3d(
            x=v[:, 0], y=v[:, 1], z=v[:, 2], i=i, j=j, k=k,
            color=L.color, opacity=DECK_BAND_OPACITY, flatshading=True,
            lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0),
            hoverinfo="skip", showlegend=False, name="band %s" % L.key))
    return out


def _rim_traces(T):
    """A crisp outline on each canvas, in that layer's own hue."""
    out = []
    for L in tx.LAYERS:
        r = _circle(plate_radius(), L.z)
        out.append(go.Scatter3d(
            x=np.append(r[:, 0], r[0, 0]), y=np.append(r[:, 1], r[0, 1]),
            z=np.append(r[:, 2], r[0, 2]), mode="lines",
            line=dict(color=_shade(L.color, "#0F172A", T["rim_mix"]), width=4),
            hoverinfo="skip", showlegend=False, name="rim %s" % L.key))
    return out


def _spine_trace(T):
    return go.Scatter3d(
        x=[0, 0], y=[0, 0],
        z=[tx.LAYERS[0].z - 0.35, tx.LAYERS[-1].z + 0.35],
        mode="lines", line=dict(color=T["spine"], width=5),
        hoverinfo="skip", showlegend=False, name="spine")


def _hover_html(e, layer_title):
    wrapped, line = [], ""
    for w in e.note.split():
        if len(line) + len(w) > 52:
            wrapped.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    wrapped.append(line)
    tag = ("<br><b style='color:#FBBF24'>RISING</b>"
           if e.status == "rising" else "")
    return ("<b>%s</b><br><span style='color:%s'>%s · %s</span><br>%s%s"
            % (e.name, e.color, layer_title, e.group,
               "<br>".join(wrapped), tag))


def _card_traces(T, pos, entities, card_px: int):
    """
    One Mesh3d per entity, plus a single text trace for the labels.

    Why not one merged mesh?  Because Plotly's 3-D picker returns only the
    front-most object, and a merged mesh can carry just one hover string --
    so the card itself would swallow every hover and show nothing.  Giving
    each card its own trace with a scalar `text` costs no extra geometry
    (the string is broadcast, not repeated per vertex) and makes the whole
    logo a hover target instead of an invisible dot behind it.
    """
    meshes = []
    lx, ly, lz, ltxt = [], [], [], []

    for n_card, e in enumerate(entities):
        if e.name not in pos:
            continue
        x, y, z, _a = pos[e.name]
        size = tile_size(e)
        verts, i, j, k, cols = _card_geometry(
            logos.card_array(e, px=card_px), (x, y, z + 0.02), size, 0)
        meshes.append(go.Mesh3d(
            x=verts[:, 0], y=verts[:, 1], z=verts[:, 2],
            i=i, j=j, k=k, vertexcolor=cols, flatshading=False,
            lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0,
                          roughness=1.0),
            text=_hover_html(e, tx.LAYER_BY_KEY[e.layer].title),
            hoverinfo="text", hovertemplate="%{text}<extra></extra>",
            showlegend=False, name=e.name))

        _r, up, _nn = _view_axes()
        top = np.array([x, y, z + 0.02]) + up * (size * 1.12)
        lx.append(top[0])
        ly.append(top[1])
        lz.append(top[2])
        ltxt.append(e.label)

    labels = go.Scatter3d(
        x=lx, y=ly, z=lz, mode="text", text=ltxt,
        textfont=dict(size=8, color=T["fg"], family=FONT),
        hoverinfo="skip", showlegend=False, name="labels")

    return meshes, labels


def _figure_traces(T, pos):
    """Gold humans and silver humanoids: one cross-billboard mesh each."""
    meshes = []
    lx, ly, lz, ltxt, lcol = [], [], [], [], []

    for n_fig, e in enumerate(tx.entities_of("human")):
        if e.name not in pos:
            continue
        x, y, z, ang = pos[e.name]
        h = FIG_HEIGHT * (e.weight / 2.4)
        xs, ys, zs, i, j, k, c = glyphs.figure_geometry(
            glyphs.FIGURES[e.name](), (x, y, z + 0.04), h,
            azimuth=ang + math.pi / 2.0, cross=True, v0=0)
        meshes.append(go.Mesh3d(
            x=xs, y=ys, z=zs, i=i, j=j, k=k, facecolor=c, flatshading=True,
            lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0),
            text=_hover_html(e, "Humans & Humanoids"),
            hoverinfo="text", hovertemplate="%{text}<extra></extra>",
            showlegend=False, name=e.name))

        # pulled toward the axis: a long label centred on the outermost
        # figure runs past the scene box and plotly drops it entirely
        lx.append(x * 0.80)
        ly.append(y * 0.80)
        lz.append(z + FIG_HEIGHT * (1.30 + 0.17 * (n_fig % 2)))
        ltxt.append("<b>%s</b>" % e.label)
        lcol.append(_shade(e.color, "#0F172A", 0.30))

    # One trace per label.  Sharing a single scatter3d trace loses one of
    # them on render; four single-point traces always draw.
    labels = [
        go.Scatter3d(
            x=[lx[i]], y=[ly[i]], z=[lz[i]], mode="text", text=[ltxt[i]],
            textfont=dict(size=13, color=lcol[i], family=FONT),
            hoverinfo="skip", showlegend=False,
            name="label %s" % ltxt[i])
        for i in range(len(ltxt))
    ]
    return meshes, labels


def _edge_traces(T, pos, theme_name: str):
    """Curved relationship edges, one togglable trace per semantic family."""
    ci = 1 if theme_name == "dark" else 2
    buckets: Dict[str, dict] = {}
    for r in tx.RELATIONS:
        if r.src not in pos or r.dst not in pos:
            continue
        fam = EDGE_FAMILIES.get(r.kind, ("Human loop", "#64748B", "#475569"))
        b = buckets.setdefault(fam[0], {"x": [], "y": [], "z": [],
                                        "c": fam[ci], "n": 0})
        p0 = np.array(pos[r.src][:3], float)
        p1 = np.array(pos[r.dst][:3], float)
        p0[2] += 0.12
        p1[2] += 0.12
        curve = _bezier(p0, p1)
        b["x"] += list(curve[:, 0]) + [None]
        b["y"] += list(curve[:, 1]) + [None]
        b["z"] += list(curve[:, 2]) + [None]
        b["n"] += 1

    traces, families = [], []
    for fam in FAMILY_ORDER:
        if fam not in buckets:
            continue
        b = buckets[fam]
        traces.append(go.Scatter3d(
            x=b["x"], y=b["y"], z=b["z"], mode="lines",
            line=dict(color=b["c"], width=1.1),
            opacity=T["edge_opacity"], hoverinfo="skip",
            name="%s (%d)" % (fam, b["n"]), legendgroup=fam, showlegend=True))
        families.append(fam)
    return traces, families


# --------------------------------------------------------------------------- #
#  Layout chrome
# --------------------------------------------------------------------------- #

def _layer_legend():
    """Layer key for the HTML page -- deliberately NOT a scene annotation."""
    return [dict(key=L.key, title=L.title, subtitle=L.subtitle,
                 color=L.color, count=len(tx.entities_of(L.key)),
                 groups=tx.groups_of(L.key))
            for L in reversed(tx.LAYERS)]


def _title_html(T, title):
    sub = ("%d entities · %d curated relationships · %d layers "
           "&nbsp;|&nbsp; drag to orbit · hover any logo · "
           "click the legend to filter"
           % (tx.STATS["entities"], tx.STATS["relations"], tx.STATS["layers"]))
    return ("<span style='font-size:26px'><b>%s</b></span><br>"
            "<span style='font-size:12px;color:%s'>%s</span>"
            % (title, T["muted"], sub))


_ORTHO = dict(center=dict(x=0, y=0, z=-0.03), up=dict(x=0, y=0, z=1),
              projection=dict(type="orthographic"))

def _camera(dist: float, el: float = None, az: float = None):
    """
    A camera at a given distance, DERIVED from the layout's own elevation.

    This must never be hard-coded. The tiles are stretched by
    1 / sin(DEFAULT_EL) so that they project as squares, so a camera at any
    other elevation both skews every logo and makes the plates taller than
    the layer spacing allows for. Deriving it keeps the two in lock-step.
    """
    e = math.radians(DEFAULT_EL if el is None else el)
    a = math.radians(DEFAULT_AZ if az is None else az)
    return dict(eye=dict(x=dist * math.cos(a) * math.cos(e),
                         y=dist * math.sin(a) * math.cos(e),
                         z=dist * math.sin(e)), **_ORTHO)


CAMERAS = {
    "Cinematic": _camera(0.95),
    "Angled": _camera(0.95, az=DEFAULT_AZ + 22.0),
    "Close": _camera(0.70),
    "Top-down": dict(eye=dict(x=0.01, y=-0.01, z=0.98),
                     center=dict(x=0, y=0, z=0), up=dict(x=0, y=1, z=0),
                     projection=dict(type="orthographic")),
}


# --------------------------------------------------------------------------- #
#  Public API
# --------------------------------------------------------------------------- #

def _box_aspect(sx: float, sy: float, sz: float) -> float:
    """Width / height of the scene box as it projects to the screen."""
    e = math.radians(DEFAULT_EL)
    return sx / (sy * math.sin(e) + sz * math.cos(e))


def build_figure(theme: str = DEFAULT_THEME, card_px: int = CARD_PX):
    """Return (figure, controls).  The page drives every control."""
    if theme not in THEMES:
        raise ValueError("unknown theme %r (have %s)"
                         % (theme, ", ".join(THEMES)))
    T = THEMES[theme]
    pos, sectors = build_layout()

    traces: List[go.BaseTraceType] = []
    index: Dict[str, List[int]] = {}

    def add(tr, bucket):
        traces.append(tr)
        index.setdefault(bucket, []).append(len(traces) - 1)

    for t in _deck_traces(T):
        add(t, "decks")
    for t in _rim_traces(T):
        add(t, "rims")
    add(_spine_trace(T), "spine")

    edge_traces, _fams = _edge_traces(T, pos, theme)
    for t in edge_traces:
        add(t, "edges")

    card_ents = [e for e in tx.ENTITIES if e.layer != "human"]
    card_meshes, labels = _card_traces(T, pos, card_ents, card_px)
    for t in card_meshes:
        add(t, "cards")
    add(labels, "labels")

    fig_meshes, flabels = _figure_traces(T, pos)
    for t in fig_meshes:
        add(t, "figures")
    for t in flabels:
        add(t, "figlabels")

    fig = go.Figure(data=traces)
    n_traces = len(traces)

    # ---- theme switching --------------------------------------------------
    # Every trace touched here is a Scatter3d, so each accepts both line.color
    # and textfont.color; one restyle can therefore repaint all the chrome.
    # The decks and the logo cards are deliberately theme-neutral and are not
    # touched at all -- that is what keeps the toggle free of extra geometry.
    def theme_args(name):
        t = THEMES[name]
        ci = 0 if name == "dark" else 1
        idx, line_c, text_c, opac = [], [], [], []

        def push(i, lc, tc, op):
            idx.append(i)
            line_c.append(lc)
            text_c.append(tc)
            opac.append(op)

        for n, i in enumerate(index.get("rims", [])):
            push(i, _shade(tx.LAYERS[n].color, "#0F172A", t["rim_mix"]),
                 t["fg"], 1.0)
        for i in index.get("spine", []):
            push(i, t["spine"], t["fg"], 1.0)
        for i in index.get("labels", []):
            push(i, t["spoke"], t["fg"], 1.0)
        for n, i in enumerate(index.get("edges", [])):
            fam = FAMILY_ORDER[n] if n < len(FAMILY_ORDER) else None
            push(i, FAMILY_COLORS.get(fam, ("#64748B", "#475569"))[ci],
                 t["fg"], t["edge_opacity"])

        restyle = {"line.color": line_c, "textfont.color": text_c,
                   "opacity": opac}
        relayout = {
            "paper_bgcolor": t["paper"],
            "plot_bgcolor": t["scene"],
            "font.color": t["fg"],
            "scene.bgcolor": t["scene"],
            "legend.bgcolor": t["legend_bg"],
            "legend.bordercolor": t["legend_border"],
            "legend.font.color": t["fg"],
            "legend.title.font.color": t["muted"],
            "hoverlabel.bgcolor": t["hover_bg"],
            "hoverlabel.bordercolor": t["hover_border"],
            "hoverlabel.font.color": t["fg"],
        }
        return dict(restyle=restyle, relayout=relayout, indices=idx,
                    page=dict(paper=t["paper"], scene=t["scene"],
                              fg=t["fg"], muted=t["muted"],
                              panel=t["menu_bg"], border=t["menu_border"]))

    # ---- menus ------------------------------------------------------------
    def vis_for(hidden):
        hide = set()
        for b in hidden:
            hide.update(index.get(b, []))
        return [i not in hide for i in range(n_traces)]

    # ---- deterministic framing -------------------------------------------
    y_hi = plate_radius() + 0.85
    x_hi = plate_radius() + 3.60      # room for the layer key text
    z_lo = tx.LAYERS[0].z - 1.05
    z_hi = tx.LAYERS[-1].z + FIG_HEIGHT * 1.58 + 0.15
    sx, sy, sz = 2.0 * x_hi, 2.0 * y_hi, z_hi - z_lo
    z_aspect = sz / sx

    def axis(rng):
        return dict(showgrid=False, zeroline=False, showticklabels=False,
                    showbackground=False, title="", visible=False, range=rng)

    views = {
        "Everything": vis_for([]),
        "No edges": vis_for(["edges"]),
        "No labels": vis_for(["labels"]),
        "Logos only": vis_for(["edges", "labels"]),
        "Structure only": vis_for(["cards", "labels"]),
    }

    # The page owns every control, so the figure carries no updatemenus and
    # no animation frames; a styled HTML button calling Plotly.relayout does
    # the same job and does not look like a 2014 dashboard.
    controls = dict(
        cameras={k: v for k, v in CAMERAS.items()},
        views=views,
        themes={n: theme_args(n) for n in THEMES},
        layers=_layer_legend(),
        stats=dict(entities=tx.STATS["entities"],
                   relations=tx.STATS["relations"],
                   layers=tx.STATS["layers"]),
        # Cards are built parallel to the default view, so the page sweeps
        # rather than spinning: past ~30 degrees the logos start to skew.
        sweep=dict(az=DEFAULT_AZ, span=26.0, radius=0.930,
                   z=0.193, period=15000),
        theme=theme,
        framing=dict(z_lo=z_lo, z_hi=z_hi, z_aspect=z_aspect,
                     az=DEFAULT_AZ, el=DEFAULT_EL,
                     box_aspect=_box_aspect(sx, sy, sz)),
    )

    fig.update_layout(
        paper_bgcolor=T["paper"], plot_bgcolor=T["scene"],
        font=dict(color=T["fg"], family=FONT),
        margin=dict(l=0, r=0, t=8, b=8),
        showlegend=True,
        legend=dict(x=0.995, xanchor="right", y=0.5, yanchor="middle",
                    bgcolor=T["legend_bg"], bordercolor=T["legend_border"],
                    borderwidth=1,
                    font=dict(size=11, color=T["fg"], family=FONT),
                    title=dict(text="<b>Relationships</b>",
                               font=dict(size=12, color=T["muted"],
                                         family=FONT))),
        scene=dict(
            xaxis=axis([-x_hi, x_hi]), yaxis=axis([-y_hi, y_hi]),
            zaxis=axis([z_lo, z_hi]),
            bgcolor=T["scene"],
            aspectmode="manual",
            aspectratio=dict(x=1.0, y=sy / sx, z=z_aspect),
            camera=CAMERAS["Cinematic"],
            dragmode="orbit"),
        hoverlabel=dict(bgcolor=T["hover_bg"], bordercolor=T["hover_border"],
                        font=dict(color=T["fg"], size=12, family=FONT)),
    )
    return fig, controls


# --------------------------------------------------------------------------- #
#  Static export
# --------------------------------------------------------------------------- #

def decorate_for_export(fig, controls, theme: str = DEFAULT_THEME,
                        title: str = "AI / ML Ecosystem Conceptual Layers"):
    """
    Add the page furniture to a figure destined for PNG.

    The layer names are anchored to their decks here, which is exact: plotly
    insets the 3-D scene inside the plot area by an amount no paper-space
    formula can predict, so only a data anchor lines up. That is safe for a
    static export because the camera never moves. The interactive page keeps
    them in its sidebar instead, where they can never rotate.
    """
    T = THEMES[theme]
    st = controls["stats"]

    fig.update_layout(annotations=[dict(
        xref="paper", yref="paper", x=0.5, y=1.030,
        xanchor="center", yanchor="top", showarrow=False, align="center",
        text=("<span style='font-size:30px'><b>%s</b> "
              "<span style='color:#EC4899'>v2</span></span><br>"
              "<span style='font-size:13px;color:%s'>"
              "%d layers &#183; %d entities &#183; %d relationships</span>"
              % (title, T["muted"], st["layers"], st["entities"],
                 st["relations"])),
        font=dict(color=T["fg"], family=FONT))])
    # The layer key is a Scatter3d TEXT TRACE, not a scene annotation.
    # A single scene annotation silently wrecks the static export's framing:
    # with one present, a tile that measures 127x127 px -- an exact square --
    # renders 384x240 instead. Paper annotations and margins are harmless;
    # scene annotations are not. A text trace is ordinary data, so it keeps
    # the data anchoring that makes the key line up with each plate.
    right, _viewer = _basis()
    anchor = right * -(plate_radius() + 0.55)
    fig.add_trace(go.Scatter3d(
        x=[float(anchor[0])] * len(tx.LAYERS),
        y=[float(anchor[1])] * len(tx.LAYERS),
        z=[L.z + 0.34 for L in tx.LAYERS],
        mode="text", text=["<b>%s</b>" % L.title for L in tx.LAYERS],
        textposition="middle left",
        textfont=dict(size=15, color=[L.color for L in tx.LAYERS], family=FONT),
        hoverinfo="skip", showlegend=False, name="layer key"))
    fig.add_trace(go.Scatter3d(
        x=[float(anchor[0])] * len(tx.LAYERS),
        y=[float(anchor[1])] * len(tx.LAYERS),
        z=[L.z - 0.42 for L in tx.LAYERS],
        mode="text", text=[L.subtitle for L in tx.LAYERS],
        textposition="middle left",
        textfont=dict(size=11, color=T["muted"], family=FONT),
        hoverinfo="skip", showlegend=False, name="layer key sub"))


    fig.update_layout(margin=dict(l=0, r=0, t=150, b=18))
    return fig


def _reference_square(z: float = None):
    """A magenta quad that is EXACTLY square in the view basis.

    Used to calibrate the static export: kaleido renders this very tall 3-D
    scene with a constant vertical compression (a true square comes out
    about 1.25:1), which neither the aspectratio nor the canvas size
    corrects. The interactive HTML is unaffected. Measuring a known square
    and rescaling the PNG by what it actually measured fixes it without
    having to model whatever kaleido is doing.
    """
    right, up, _n = _view_axes()
    S = CARD_BASE
    base = np.array([0.0, 0.0,
                     (tx.LAYERS[len(tx.LAYERS)//2].z if z is None else z) + 0.5])
    C = np.array([base + right*(a*S) + up*(b*S)
                  for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))])
    return go.Mesh3d(x=C[:, 0], y=C[:, 1], z=C[:, 2], i=[0, 0], j=[1, 2], k=[2, 3],
                     color="#FF00FF", flatshading=True,
                     lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0),
                     hoverinfo="skip", showlegend=False, name="__ref__")


def measure_export_scale(fig, width: int, height: int, tmp: str) -> float:
    """Render once with the reference square and report height/width of it.

    Multiply the exported image's height by this to make squares square.
    """
    import numpy as _np
    from PIL import Image as _Image
    fig.add_trace(_reference_square())
    try:
        fig.write_image(tmp, width=width, height=height, scale=1)
    finally:
        fig.data = tuple(t for t in fig.data if t.name != "__ref__")
    a = _np.asarray(_Image.open(tmp).convert("RGB")).astype(int)
    m = (a[:, :, 0] > 200) & (a[:, :, 1] < 60) & (a[:, :, 2] > 200)
    ys, xs = _np.nonzero(m)
    if not len(xs):
        return 1.0
    w = xs.max() - xs.min() + 1
    h = ys.max() - ys.min() + 1
    return float(w) / float(h)


def correct_and_crop(path: str, stretch: float, pad: int = 26):
    """Undo the export's vertical compression, then trim to content."""
    try:
        from PIL import Image
    except ImportError:
        return path
    if abs(stretch - 1.0) > 0.01:
        im = Image.open(path)
        im = im.resize((im.width, int(round(im.height * stretch))),
                       Image.LANCZOS)
        im.save(path)
    return autocrop(path, pad=pad)


def autocrop(path: str, pad: int = 26, keep_gap: int = 54):
    """
    Trim the exported PNG to its content, then close any dead band inside it.

    Plotly letterboxes a 3-D scene inside the plot area by an amount that no
    analytic sizing predicts, and the title -- which sits above the scene --
    pins the top of a naive crop, so the dead band survives. Collapsing runs
    of entirely-background rows removes it whatever plotly decided to do.
    Rows between the decks are never empty (edges cross them), so only the
    genuinely blank bands collapse.
    """
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return path

    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    bg = a[1, 1]
    content = np.abs(a - bg).sum(axis=2) > 26

    cols = np.flatnonzero(content.any(axis=0))
    rows = np.flatnonzero(content.any(axis=1))
    if cols.size == 0 or rows.size == 0:
        return path
    x0 = max(0, cols[0] - pad)
    x1 = min(im.width, cols[-1] + pad + 1)
    y0 = max(0, rows[0] - pad)
    y1 = min(im.height, rows[-1] + pad + 1)

    # NOTE: this used to also collapse runs of blank rows to close dead
    # bands. It distorted the figure -- rows were removed unevenly across
    # the stack, which squashed the tiles out of square -- so it only trims
    # to the content bounding box now.
    im = im.crop((x0, y0, x1, y1))
    im.save(path)
    return path
