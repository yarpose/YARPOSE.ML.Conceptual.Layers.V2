#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI_ML_3D_CLayers_v2.py
3-D Visualization of AI/ML Ecosystem Conceptual Layers -- version 2.

Version 2 of https://github.com/yarpose/YARPOSE.ML.Conceptual.Layers

    python AI_ML_3D_CLayers_v2.py                  # build + open in a browser
    python AI_ML_3D_CLayers_v2.py --theme light    # start on the light theme
    python AI_ML_3D_CLayers_v2.py --png            # also write static PNGs
    python AI_ML_3D_CLayers_v2.py --assets local   # plotly.js as a sibling file
    python AI_ML_3D_CLayers_v2.py --refresh-logos  # re-fetch every vendor logo

The exported HTML is a complete document -- header, layer legend, styled
controls, footer -- not a bare Plotly div, and it is fully self-contained by
default: plotly.js is inlined from the installed package, the fonts are system
fonts, and nothing is ever requested from a CDN. It works offline.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version.

This program is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with
this program.  If not, see <http://www.gnu.org/licenses/>.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from ailayers import logos, page, render3d                # noqa: E402
from ailayers import taxonomy as tx                       # noqa: E402

OUT = os.path.join(HERE, "out")
VENDOR = os.path.join(HERE, "assets", "vendor")
CDN = "https://cdn.plot.ly/plotly-3.0.1.min.js"


def plotly_source() -> str:
    import plotly
    p = os.path.join(os.path.dirname(plotly.__file__),
                     "package_data", "plotly.min.js")
    if not os.path.exists(p):
        raise FileNotFoundError(
            "plotly.min.js not found in the installed plotly package")
    return p


def vendored_plotly() -> str:
    """Copy plotly.min.js out of the installed package into assets/vendor."""
    src = plotly_source()
    os.makedirs(VENDOR, exist_ok=True)
    dst = os.path.join(VENDOR, "plotly.min.js")
    if (not os.path.exists(dst)
            or os.path.getsize(dst) != os.path.getsize(src)):
        shutil.copyfile(src, dst)
    return dst


def plotly_tag(mode: str, out_path: str) -> tuple:
    """Return (script tag, human description)."""
    if mode == "inline":
        with open(plotly_source(), encoding="utf-8") as fh:
            return "<script>%s</script>" % fh.read(), "self-contained"
    if mode == "local":
        vendored_plotly()
        rel = os.path.relpath(os.path.join(VENDOR, "plotly.min.js"),
                              os.path.dirname(os.path.abspath(out_path)))
        rel = rel.replace("\\", "/")
        return ('<script src="%s"></script>' % rel), "local script: %s" % rel
    return ('<script src="%s"></script>' % CDN), "CDN (requires internet)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="3-D visualization of AI/ML ecosystem conceptual layers, v2")
    ap.add_argument("--theme", choices=("dark", "light"), default="dark",
                    help="theme the page opens on; both are always available "
                         "from the in-page Theme control")
    ap.add_argument("--assets", choices=("inline", "local", "cdn"),
                    default="inline",
                    help="inline = one self-contained HTML file (default); "
                         "local = <script src='vendor/plotly.min.js'>; "
                         "cdn = load plotly.js from the internet")
    ap.add_argument("--card-px", type=int, default=render3d.CARD_PX,
                    help="logo raster size in pixels (default %(default)s)")
    ap.add_argument("--grid", type=int, default=render3d.CARD_GRID,
                    help="mesh cells per card edge; higher = sharper logos "
                         "and a bigger file (default %(default)s)")
    ap.add_argument("--png", action="store_true",
                    help="also export static PNGs of both themes (kaleido)")
    ap.add_argument("--png-width", type=int, default=2200,
                    help="PNG width in pixels (default %(default)s)")
    ap.add_argument("--refresh-logos", action="store_true",
                    help="clear the logo cache and re-download everything")
    ap.add_argument("--no-show", action="store_true",
                    help="write files but do not open a browser")
    ap.add_argument("-o", "--out",
                    default=os.path.join(OUT, "ai_layers_v2.html"))
    args = ap.parse_args(argv)

    problems = tx.validate()
    if problems:
        print("taxonomy problems:")
        for p in problems:
            print("  -", p)
        return 2

    os.makedirs(OUT, exist_ok=True)

    if args.refresh_logos:
        for d in (logos.DIR_RAW, logos.DIR_CARD):
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d, exist_ok=True)

    print("warming logo cache (%d entities) ..." % len(tx.ENTITIES))
    report = logos.warm_cache(tx.ENTITIES, px=args.card_px, verbose=False)
    for src in sorted(report):
        print("   %-11s %3d" % (src, len(report[src])))

    render3d.CARD_GRID = args.grid

    tag, note = plotly_tag(args.assets, args.out)
    print("building figure (theme=%s, %s) ..." % (args.theme, note))
    fig, controls = render3d.build_figure(theme=args.theme,
                                          card_px=args.card_px)

    plot_html = fig.to_html(
        include_plotlyjs=False, full_html=False, div_id="chart",
        default_width="100%", default_height="100%",
        config=dict(displaylogo=False, scrollZoom=True, responsive=True,
                    toImageButtonOptions=dict(format="png", scale=2,
                                              filename="ai_layers_v2")))

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(page.render(plot_html, controls, tag))
    print("wrote %s  (%.1f MB)"
          % (args.out, os.path.getsize(args.out) / 1e6))

    if args.png:
        stem = os.path.splitext(args.out)[0]
        for th in ("dark", "light"):
            f, cc = render3d.build_figure(theme=th, card_px=args.card_px)
            render3d.decorate_for_export(f, cc, th)
            png = "%s_%s.png" % (stem, th)
            w = args.png_width
            h = int(round((w / cc["framing"]["box_aspect"]) + 188))
            try:
                # kaleido renders this tall 3-D scene with a constant
                # vertical compression that no layout setting corrects
                # (the interactive page is unaffected), so measure a known
                # square and rescale the image by what it actually measured.
                cal = os.path.join(OUT, "_calibrate.png")
                stretch = render3d.measure_export_scale(f, w, h, cal)
                f.write_image(png, width=w, height=h, scale=1)
                render3d.correct_and_crop(png, stretch)
                if os.path.exists(cal):
                    os.remove(cal)
                import PIL.Image
                print("wrote %s  (%dx%d, corrected x%.3f)"
                      % ((png,) + PIL.Image.open(png).size + (stretch,)))
            except Exception as exc:
                print("PNG export failed for %s (%s)" % (th, exc))
                print("  pip install -U kaleido")
                break

    print("\n  %d layers / %d entities / %d relations"
          % (tx.STATS["layers"], tx.STATS["entities"], tx.STATS["relations"]))

    if not args.no_show:
        import webbrowser
        webbrowser.open("file:///" + os.path.abspath(args.out).replace("\\", "/"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
