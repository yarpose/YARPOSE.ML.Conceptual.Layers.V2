#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
glyphs.py -- vector figures for the top layer.

v1 drew "Human" and "Smart Humanoid" as two identical scatter dots.  The whole
point of v2's top layer is that you can *see* at a glance which node is a
person and which is a machine, so these are real silhouettes built from convex
polygon parts and triangulated into Mesh3d geometry.

Each figure is authored in a local 2-D frame:
      x in [-0.5, 0.5]   (width)
      y in [ 0.0, 1.0]   (feet at 0, top of head at 1)
and is then placed in 3-D as a *cross billboard* -- two copies at 90 degrees --
so the figure still reads as a figure from any camera azimuth, which a single
flat quad would not.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from __future__ import annotations

import math
from typing import List, Tuple

import numpy as np

Part = Tuple[np.ndarray, str]          # (polygon Nx2, colour hex)


# --------------------------------------------------------------------------- #
#  Convex primitives
# --------------------------------------------------------------------------- #

def _circ(cx: float, cy: float, r: float, n: int = 22,
          ry: float = None) -> np.ndarray:
    ry = r if ry is None else ry
    a = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return np.column_stack([cx + r * np.cos(a), cy + ry * np.sin(a)])


def _rr(x0: float, y0: float, x1: float, y1: float, r: float,
        n: int = 5) -> np.ndarray:
    """Rounded rectangle as a convex polygon."""
    r = max(0.0, min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
    if r <= 1e-9:
        return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2),
                       (x1 - r, y1 - r, 0.0),
                       (x0 + r, y1 - r, math.pi / 2),
                       (x0 + r, y0 + r, math.pi)):
        for a in np.linspace(a0, a0 + math.pi / 2, n):
            pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return np.array(pts)


def _limb(p0, p1, w0: float, w1: float) -> np.ndarray:
    """A tapered capsule-ish quad from p0 (width w0) to p1 (width w1)."""
    p0 = np.asarray(p0, float)
    p1 = np.asarray(p1, float)
    d = p1 - p0
    L = math.hypot(d[0], d[1]) or 1.0
    nx, ny = -d[1] / L, d[0] / L
    return np.array([
        [p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2],
        [p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2],
        [p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2],
        [p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2],
    ])


# --------------------------------------------------------------------------- #
#  Figures
# --------------------------------------------------------------------------- #

def human(skin: str = "#D9A520", accent: str = "#F3D37A") -> List[Part]:
    """A clean human pictogram in gold: round head, organic tapered limbs."""
    return [
        (_circ(0.0, 0.875, 0.108, 26), skin),                      # head
        (_limb((0.0, 0.775), (0.0, 0.745), 0.075, 0.095), skin),   # neck
        (_rr(-0.150, 0.420, 0.150, 0.760, 0.105), skin),           # torso
        (_limb((-0.140, 0.735), (-0.255, 0.545), 0.072, 0.052), skin),
        (_limb((-0.255, 0.545), (-0.300, 0.350), 0.052, 0.044), skin),
        (_limb((0.140, 0.735), (0.255, 0.545), 0.072, 0.052), skin),
        (_limb((0.255, 0.545), (0.300, 0.350), 0.052, 0.044), skin),
        (_circ(-0.308, 0.330, 0.036, 14), accent),                 # hands
        (_circ(0.308, 0.330, 0.036, 14), accent),
        (_limb((-0.072, 0.440), (-0.098, 0.215), 0.108, 0.078), skin),
        (_limb((-0.098, 0.215), (-0.105, 0.025), 0.078, 0.062), skin),
        (_limb((0.072, 0.440), (0.098, 0.215), 0.108, 0.078), skin),
        (_limb((0.098, 0.215), (0.105, 0.025), 0.078, 0.062), skin),
        (_rr(-0.155, 0.000, -0.055, 0.042, 0.020), accent),        # feet
        (_rr(0.055, 0.000, 0.155, 0.042, 0.020), accent),
    ]


def engineer(skin: str = "#BE8E1C", accent: str = "#EBC66A",
             screen: str = "#3B82F6") -> List[Part]:
    """A human holding a panel -- the one who steers the agents."""
    parts = [
        (_circ(0.0, 0.880, 0.105, 26), skin),
        (_rr(-0.132, 0.826, 0.132, 0.900, 0.030), accent),         # headset band
        (_limb((0.0, 0.782), (0.0, 0.752), 0.072, 0.092), skin),
        (_rr(-0.148, 0.430, 0.148, 0.764, 0.100), skin),
        (_rr(-0.088, 0.600, 0.088, 0.700, 0.022), accent),         # badge
        (_limb((-0.138, 0.730), (-0.228, 0.572), 0.070, 0.050), skin),
        (_limb((-0.228, 0.572), (-0.178, 0.470), 0.050, 0.042), skin),
        (_limb((0.138, 0.730), (0.228, 0.572), 0.070, 0.050), skin),
        (_limb((0.228, 0.572), (0.178, 0.470), 0.050, 0.042), skin),
        (_rr(-0.235, 0.398, 0.235, 0.470, 0.016), "#CBD5E1"),      # laptop base
        (_rr(-0.215, 0.470, 0.215, 0.468, 0.0), "#94A3B8"),
        (_limb((-0.070, 0.420), (-0.096, 0.205), 0.106, 0.076), skin),
        (_limb((-0.096, 0.205), (-0.103, 0.025), 0.076, 0.060), skin),
        (_limb((0.070, 0.420), (0.096, 0.205), 0.106, 0.076), skin),
        (_limb((0.096, 0.205), (0.103, 0.025), 0.076, 0.060), skin),
        (_rr(-0.152, 0.000, -0.052, 0.042, 0.020), accent),
        (_rr(0.052, 0.000, 0.152, 0.042, 0.020), accent),
    ]
    # the screen the engineer is looking at, floating above the laptop
    parts.insert(-6, (_rr(-0.205, 0.468, 0.205, 0.610, 0.018), screen))
    return parts


def humanoid(body: str = "#AAB4C0", plate: str = "#E6ECF2",
             eye: str = "#2563EB", joint: str = "#6E7B8A") -> List[Part]:
    """A silver robot: squared head, visor, segmented limbs, visible joints."""
    return [
        (_limb((0.0, 0.960), (0.0, 1.000), 0.016, 0.016), plate),  # antenna
        (_circ(0.0, 1.010, 0.030, 14), eye),                       # antenna tip
        (_rr(-0.140, 0.780, 0.140, 0.960, 0.052), body),           # head
        (_rr(-0.108, 0.838, 0.108, 0.906, 0.026), eye),            # visor
        (_rr(-0.052, 0.746, 0.052, 0.790, 0.014), joint),          # neck
        (_rr(-0.192, 0.432, 0.192, 0.752, 0.046), body),           # torso
        (_rr(-0.108, 0.560, 0.108, 0.690, 0.022), plate),          # chest panel
        (_circ(0.0, 0.625, 0.040, 16), eye),                       # core light
        (_rr(-0.130, 0.470, 0.130, 0.516, 0.016), joint),          # waist
        (_circ(-0.205, 0.722, 0.052, 16), joint),                  # shoulders
        (_circ(0.205, 0.722, 0.052, 16), joint),
        (_limb((-0.205, 0.722), (-0.268, 0.560), 0.080, 0.064), body),
        (_circ(-0.268, 0.548, 0.040, 14), joint),                  # elbows
        (_limb((-0.268, 0.548), (-0.300, 0.368), 0.064, 0.052), plate),
        (_rr(-0.340, 0.300, -0.262, 0.368, 0.022), body),          # hands
        (_limb((0.205, 0.722), (0.268, 0.560), 0.080, 0.064), body),
        (_circ(0.268, 0.548, 0.040, 14), joint),
        (_limb((0.268, 0.548), (0.300, 0.368), 0.064, 0.052), plate),
        (_rr(0.262, 0.300, 0.340, 0.368, 0.022), body),
        (_circ(-0.098, 0.452, 0.050, 16), joint),                  # hips
        (_circ(0.098, 0.452, 0.050, 16), joint),
        (_limb((-0.098, 0.452), (-0.112, 0.248), 0.112, 0.086), body),
        (_circ(-0.112, 0.238, 0.046, 14), joint),                  # knees
        (_limb((-0.112, 0.238), (-0.118, 0.052), 0.086, 0.070), plate),
        (_limb((0.098, 0.452), (0.112, 0.248), 0.112, 0.086), body),
        (_circ(0.112, 0.238, 0.046, 14), joint),
        (_limb((0.112, 0.238), (0.118, 0.052), 0.086, 0.070), plate),
        (_rr(-0.180, 0.000, -0.056, 0.058, 0.022), joint),         # feet
        (_rr(0.056, 0.000, 0.180, 0.058, 0.022), joint),
    ]


def robot_fleet(body: str = "#97A2AE", plate: str = "#D3DBE3",
                eye: str = "#2563EB", joint: str = "#5D6975") -> List[Part]:
    """Three humanoids abreast: many bodies, one policy."""
    base = humanoid(body=body, plate=plate, eye=eye, joint=joint)
    out: List[Part] = []
    for dx, s, dim in ((-0.29, 0.66, 0.60), (0.29, 0.66, 0.60), (0.0, 1.0, 1.0)):
        for poly, col in base:
            p = poly.copy()
            p[:, 0] = p[:, 0] * s + dx
            p[:, 1] = p[:, 1] * s
            out.append((p, col if dim >= 1.0 else _dim(col, dim)))
    return out


def _dim(hexcol: str, f: float) -> str:
    h = hexcol.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    bg = (100, 116, 139)
    r = int(bg[0] + (r - bg[0]) * f)
    g = int(bg[1] + (g - bg[1]) * f)
    b = int(bg[2] + (b - bg[2]) * f)
    return "#%02X%02X%02X" % (r, g, b)


#: name in taxonomy -> builder
FIGURES = {
    "Human": human,
    "Engineer": engineer,
    "Smart Humanoid": humanoid,
    "Robot Fleet": robot_fleet,
}


# --------------------------------------------------------------------------- #
#  2-D parts -> 3-D cross-billboard geometry
# --------------------------------------------------------------------------- #

def figure_geometry(parts: List[Part], center, height: float,
                    azimuth: float = 0.0, cross: bool = True,
                    v0: int = 0):
    """
    Triangulate `parts` and place them in 3-D standing on z = center[2].

    Returns (xs, ys, zs, i, j, k, colors) with face indices offset by `v0`.
    Every part is a convex polygon, so a triangle fan from its first vertex
    is a valid triangulation.
    """
    cx, cy, cz = center
    xs: List[float] = []
    ys: List[float] = []
    zs: List[float] = []
    fi: List[int] = []
    fj: List[int] = []
    fk: List[int] = []
    cols: List[str] = []

    planes = [azimuth]
    if cross:
        planes.append(azimuth + math.pi / 2.0)

    n = v0
    for ang in planes:
        ux, uy = math.cos(ang), math.sin(ang)       # in-plane horizontal axis
        for poly, col in parts:
            start = n
            for px, py in poly:
                xs.append(cx + ux * px * height)
                ys.append(cy + uy * px * height)
                zs.append(cz + py * height)
                n += 1
            m = len(poly)
            for t in range(1, m - 1):
                fi.append(start)
                fj.append(start + t)
                fk.append(start + t + 1)
                cols.append(col)
    return xs, ys, zs, fi, fj, fk, cols
