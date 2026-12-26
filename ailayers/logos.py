#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
logos.py -- vendor logo acquisition, caching and "card" compositing.

Plotly's 3-D scene cannot place an <img> at a 3-D point, so every vendor logo
is turned into a small opaque RGB raster ("card") which render3d then paints
onto a flat Mesh3d quad.  That is the only way to get real brand marks into a
rotatable Plotly 3-D figure.

Acquisition for each entity: every source below is tried and the one with
the LARGEST trimmed artwork wins, because the first hit is routinely a 16x16
favicon while a better mark sits one URL away.

    1.  assets/logos/override/<slug>.(png|jpg|webp)   <- you drop files here
    2.  <domain>/apple-touch-icon.png                  (usually 180 px)
    3.  Google favicon service at 256 px               (colour, very wide coverage)
    4.  DuckDuckGo icon service                        (fallback)

Then a quality floor (MIN_MARK_PX). Some vendors -- TSMC, AMD, Synopsys,
Cadence and SK hynix among them -- publish NOTHING but a 16x16 favicon; every
source returns the same ICO. Stretching 16 px across a 112 px chip is the
ugliest thing in the diagram, so below the floor the name is set in type
instead, which is crisp and looks deliberate rather than broken.

    5.  a typographic wordmark in the brand colour     (always succeeds)

Everything is cached on disk, so the network is touched once per logo per
machine.  Run `python -m ailayers.logos` to pre-warm the cache and see a report.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from __future__ import annotations

import hashlib
import io
import os
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import requests
except ImportError:                                        # pragma: no cover
    requests = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets", "logos")
DIR_RAW = os.path.join(ASSETS, "raw")
DIR_CARD = os.path.join(ASSETS, "card")
DIR_OVERRIDE = os.path.join(ASSETS, "override")

for _d in (DIR_RAW, DIR_CARD, DIR_OVERRIDE):
    os.makedirs(_d, exist_ok=True)

OVERRIDE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp")

UA = {"User-Agent": "Mozilla/5.0 (YARPOSE-AI-Layers/2.0; logo-cache)"}
TIMEOUT = 12

#: Google serves a generic globe for domains it has no icon for.  We fetch it
#: once for a deliberately invalid domain and reject anything that matches.
_GENERIC_DIGESTS: Optional[set] = None
_SENTINELS = (
    "yarpose-no-such-domain-zzzz.invalid",
    "another-nonexistent-domain-qqqq.invalid",
)


# --------------------------------------------------------------------------- #
#  Network
# --------------------------------------------------------------------------- #

def _get(url: str) -> Optional[bytes]:
    if requests is None:
        return None
    try:
        r = requests.get(url, headers=UA, timeout=TIMEOUT)
        if r.status_code == 200 and r.content and len(r.content) > 120:
            return r.content
    except Exception:
        pass
    return None


def _digest(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def _generic_digests() -> set:
    """Digests of the provider placeholder icons, so we can reject them."""
    global _GENERIC_DIGESTS
    if _GENERIC_DIGESTS is not None:
        return _GENERIC_DIGESTS

    cache = os.path.join(DIR_RAW, "_generic_digests.txt")
    if os.path.exists(cache):
        with open(cache, "r", encoding="utf-8") as fh:
            _GENERIC_DIGESTS = {ln.strip() for ln in fh if ln.strip()}
        return _GENERIC_DIGESTS

    found = set()
    for dom in _SENTINELS:
        for url in (
            "https://www.google.com/s2/favicons?domain=%s&sz=256" % dom,
            "https://icons.duckduckgo.com/ip3/%s.ico" % dom,
        ):
            blob = _get(url)
            if blob:
                found.add(_digest(blob))
                # also record a normalised-pixel digest, since the services
                # sometimes re-encode the same placeholder
                norm = _normalised_digest(blob)
                if norm:
                    found.add(norm)
    _GENERIC_DIGESTS = found
    try:
        with open(cache, "w", encoding="utf-8") as fh:
            fh.write("\n".join(sorted(found)))
    except OSError:
        pass
    return _GENERIC_DIGESTS


def _normalised_digest(blob: bytes) -> Optional[str]:
    try:
        im = Image.open(io.BytesIO(blob)).convert("RGBA").resize((32, 32))
        return "px:" + hashlib.sha1(im.tobytes()).hexdigest()
    except Exception:
        return None


def _is_generic(blob: bytes) -> bool:
    gen = _generic_digests()
    if not gen:
        return False
    if _digest(blob) in gen:
        return True
    norm = _normalised_digest(blob)
    return bool(norm and norm in gen)


# --------------------------------------------------------------------------- #
#  Raw logo acquisition
# --------------------------------------------------------------------------- #

def _override_path(slug: str) -> Optional[str]:
    for ext in OVERRIDE_EXTS:
        p = os.path.join(DIR_OVERRIDE, slug + ext)
        if os.path.exists(p):
            return p
    return None


#: Longest trimmed edge, in px, below which a fetched mark is worse than
#: setting the name in type. 16 px blown up to a 112 px chip is a 7x smear
#: and nothing survives it. A simple glyph still reads at ~20 px, which is
#: why the floor sits here rather than higher: Physical Intelligence's "pi"
#: is 23 px and keeps its mark, while the 16 px cohort does not.
MIN_MARK_PX = 20

#: Stop paying for more requests once a candidate is this good.
GOOD_ENOUGH_PX = 180


def mark_px(img: Image.Image) -> int:
    """Longest edge of the artwork itself, ignoring transparent padding."""
    bb = img.split()[-1].getbbox()
    return max(bb[2] - bb[0], bb[3] - bb[1]) if bb else 0


def _sources(domain: str):
    yield "https://%s/apple-touch-icon.png" % domain, "wellknown"
    yield "https://www.google.com/s2/favicons?domain=%s&sz=256" % domain, "google"
    yield "https://icons.duckduckgo.com/ip3/%s.ico" % domain, "duckduckgo"


def _best_remote(domain: str) -> Tuple[Optional[Image.Image], str]:
    """Try every source, keep the one with the most actual artwork."""
    best, tag, score = None, "none", 0
    for url, name in _sources(domain):
        blob = _get(url)
        if not blob or _is_generic(blob):
            continue
        try:
            cand = Image.open(io.BytesIO(blob)).convert("RGBA")
        except Exception:
            continue
        s = mark_px(cand)
        if s < 12:
            continue
        if s > score:
            best, tag, score = cand, name, s
        if score >= GOOD_ENOUGH_PX:
            break
    return best, tag


def fetch_raw(slug: str, domain: Optional[str],
              refresh: bool = False) -> Tuple[Optional[Image.Image], str]:
    """Return (RGBA logo image or None, source tag)."""
    ov = _override_path(slug)
    if ov:
        try:
            return Image.open(ov).convert("RGBA"), "override"
        except Exception:
            pass

    cached = os.path.join(DIR_RAW, slug + ".png")
    tagfile = os.path.join(DIR_RAW, slug + ".src")
    if os.path.exists(cached) and not refresh:
        tag = "cache"
        if os.path.exists(tagfile):
            with open(tagfile, "r", encoding="utf-8") as fh:
                tag = fh.read().strip() or "cache"
        # A cached "none" is only honoured when there was nothing to try.
        # Otherwise a single transient network failure would poison the
        # cache permanently, which is how four logos silently regressed.
        if tag == "none" and not domain:
            return None, "none"
        if tag == "none":
            pass                      # fall through and retry the network
        else:
            try:
                return Image.open(cached).convert("RGBA"), tag
            except Exception:
                pass

    img, tag = (_best_remote(domain) if domain else (None, "none"))

    try:
        if img is not None:
            img.save(cached)
        with open(tagfile, "w", encoding="utf-8") as fh:
            fh.write(tag)
    except OSError:
        pass
    return img, tag


# --------------------------------------------------------------------------- #
#  Card compositing
# --------------------------------------------------------------------------- #

def _hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _font(size: int):
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf",
                 "Helvetica.ttc", "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _monogram(name: str, color: str, px: int) -> Image.Image:
    """Fallback mark: 1-3 brand-coloured initials on a tinted chip."""
    words = [w for w in name.replace("/", " ").replace("-", " ").split() if w]
    if not words:
        letters = "?"
    elif len(words) == 1:
        w = words[0]
        letters = w[:2].upper() if len(w) > 1 else w[:1].upper()
    else:
        letters = "".join(w[0] for w in words[:3]).upper()

    im = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rgb = _hex_to_rgb(color)
    pad = int(px * 0.08)
    dr.rounded_rectangle([pad, pad, px - pad, px - pad],
                         radius=int(px * 0.22),
                         fill=rgb + (38,), outline=rgb + (235,),
                         width=max(2, px // 36))
    fnt = _font(int(px * (0.46 if len(letters) <= 2 else 0.34)))
    box = dr.textbbox((0, 0), letters, font=fnt)
    dr.text(((px - (box[2] - box[0])) / 2 - box[0],
             (px - (box[3] - box[1])) / 2 - box[1]),
            letters, font=fnt, fill=rgb + (255,))
    return im


def _fit_font(draw, lines, box: int):
    """Largest font size at which `lines` fits inside a `box` square."""
    lo, hi, best = 6, box, None
    while lo <= hi:
        mid = (lo + hi) // 2
        fnt = _font(mid)
        w = max(draw.textlength(ln, font=fnt) for ln in lines)
        h = len(lines) * mid * 1.16
        if w <= box and h <= box:
            best = (mid, fnt)
            lo = mid + 1
        else:
            hi = mid - 1
    return best or (6, _font(6))


def _split_two(text: str):
    """Break a name into the most balanced two lines, or None if it is one word."""
    words = text.split()
    if len(words) < 2:
        return None
    best, score = None, 1e9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        d = abs(len(a) - len(b))
        if d < score:
            best, score = [a, b], d
    return best


def wordmark(text: str, color: str, px: int = 224) -> Image.Image:
    """
    A crisp typographic mark, on transparency.

    This is the answer to a vendor that publishes only a 16x16 favicon. The
    chip around it (white card, accent bar) is drawn by the renderer, so all
    that is needed here is the name, set as large as it will go. Rendered at
    2x the chip size so the final downsample is a sharpening one.
    """
    im = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    box = int(px * 0.90)

    layouts = [[text]]
    two = _split_two(text)
    if two:
        layouts.append(two)
    size, fnt, lines = 0, None, [text]
    for cand in layouts:
        s, f = _fit_font(dr, cand, box)
        if s > size:
            size, fnt, lines = s, f, cand

    rgb = _hex_to_rgb(color)
    lh = size * 1.16
    y = (px - lh * len(lines)) / 2
    for ln in lines:
        w = dr.textlength(ln, font=fnt)
        dr.text(((px - w) / 2, y), ln, font=fnt, fill=rgb + (255,))
        y += lh
    return im


def best_mark(entity, px: int = 224) -> Tuple[Image.Image, str]:
    """
    The mark to actually draw for `entity`: the fetched logo when it carries
    enough pixels to survive the chip, otherwise its name in type.
    """
    img, src = fetch_raw(entity.slug, entity.domain)
    if img is not None and mark_px(img) >= MIN_MARK_PX:
        return img, src
    return wordmark(entity.label, entity.color, px), "wordmark"


#: Plate colour = brand mixed toward slate.  The plate fills the whole quad,
#: so the raster carries no scene background and the SAME card mesh works on
#: both the dark and the light theme.  That is what makes a runtime theme
#: toggle possible without doubling the geometry in the HTML.
PLATE_SLATE = "#334155"
PLATE_MIX = 0.50


def build_card(entity, px: int = 96, card_bg: str = "#F8FAFC") -> np.ndarray:
    """
    Composite one opaque RGB card for `entity`.

    Layout: a brand-tinted plate filling the quad, a rounded near-white card
    inset on top of it, and the logo centred in that card.  Deliberately
    theme-independent -- nothing here depends on the scene background.
    """
    brand = _hex_to_rgb(entity.color)
    plate = _mix(brand, _hex_to_rgb(PLATE_SLATE), PLATE_MIX)
    face = _hex_to_rgb(card_bg)

    canvas = Image.new("RGBA", (px, px), plate + (255,))
    dr = ImageDraw.Draw(canvas)

    radius = int(px * 0.15)
    inset = max(2, int(px * 0.075))
    dr.rounded_rectangle([inset, inset, px - 1 - inset, px - 1 - inset],
                         radius=radius, fill=face + (255,))

    # status accent: a brand-coloured bar along the bottom of the card
    if entity.status == "rising":
        bar_h = max(3, int(px * 0.075))
        dr.rounded_rectangle(
            [inset + radius // 2, px - 1 - inset - bar_h,
             px - 1 - inset - radius // 2, px - 1 - inset],
            radius=bar_h // 2, fill=brand + (255,))

    logo, _src = best_mark(entity, px=px * 2)

    pad = int(px * (0.23 if entity.status == "rising" else 0.195))
    box = px - 2 * pad
    lw, lh = logo.size
    scale = min(box / lw, box / lh)
    logo = logo.resize((max(1, int(lw * scale)), max(1, int(lh * scale))),
                       Image.LANCZOS)
    oy = pad - (int(px * 0.03) if entity.status == "rising" else 0)
    canvas.alpha_composite(
        logo, (pad + (box - logo.size[0]) // 2,
               oy + (box - logo.size[1]) // 2))

    return np.asarray(canvas.convert("RGB"), dtype=np.uint8)


def card_array(entity, px: int = 96, card_bg: str = "#F8FAFC",
               use_cache: bool = True) -> np.ndarray:
    """Disk-cached wrapper around build_card."""
    key = "%s_%d_%s_%s" % (entity.slug, px, card_bg.lstrip("#"), entity.status)
    path = os.path.join(DIR_CARD, key + ".png")
    if use_cache and os.path.exists(path):
        try:
            return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
        except Exception:
            pass
    arr = build_card(entity, px=px, card_bg=card_bg)
    try:
        Image.fromarray(arr).save(path)
    except OSError:
        pass
    return arr


def warm_cache(entities, px: int = 96, card_bg: str = "#F8FAFC",
               verbose: bool = True):
    """Pre-fetch every logo.  Returns {source_tag: [names]}."""
    report = {}
    for i, e in enumerate(entities, 1):
        _img, src = fetch_raw(e.slug, e.domain)
        if _img is None:
            src = "monogram"
        report.setdefault(src, []).append(e.name)
        card_array(e, px=px, card_bg=card_bg)
        if verbose:
            print("  [%3d/%3d] %-32s %s" % (i, len(entities), e.name, src))
    return report


def upgrade_cache(entities, floor: int = 120, workers: int = 12,
                  verbose: bool = True):
    """
    Re-run acquisition for every entity whose cached mark is small, keeping
    the result only when it is actually bigger.

    Worth doing once after the source list changes: the old chain stopped at
    the first hit, so plenty of 32 px icons are cached next to a 180 px
    apple-touch-icon that was never asked for. Threaded because this is all
    network latency.
    """
    from concurrent.futures import ThreadPoolExecutor

    todo = []
    for e in entities:
        if _override_path(e.slug) or not e.domain:
            continue
        img, _src = fetch_raw(e.slug, e.domain)
        if img is None or mark_px(img) < floor:
            todo.append((e, mark_px(img) if img is not None else 0))

    if verbose:
        print("re-checking %d of %d entities ..." % (len(todo), len(entities)))
    gains = []

    def work(item):
        e, before = item
        img, tag = _best_remote(e.domain)
        if img is None or mark_px(img) <= before:
            return None
        try:
            img.save(os.path.join(DIR_RAW, e.slug + ".png"))
            with open(os.path.join(DIR_RAW, e.slug + ".src"), "w",
                      encoding="utf-8") as fh:
                fh.write(tag)
        except OSError:
            return None
        return (e.name, before, mark_px(img), tag)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(work, todo):
            if res:
                gains.append(res)
                if verbose:
                    print("  %-32s %3d -> %3d px  (%s)" % res)
    return gains


def audit(entities):
    """Report every entity's mark and how it will be drawn."""
    from . import glyphs

    rows = []
    for e in entities:
        if e.name in glyphs.FIGURES:
            continue            # people and machines are drawn, not fetched
        img, src = fetch_raw(e.slug, e.domain)
        px = mark_px(img) if img is not None else 0
        how = "logo" if px >= MIN_MARK_PX else "wordmark"
        rows.append((px, e.name, e.slug, src, how))
    rows.sort()
    return rows


if __name__ == "__main__":
    import argparse

    from ailayers import taxonomy as tx

    ap = argparse.ArgumentParser(description="logo cache: warm, upgrade, audit")
    ap.add_argument("--upgrade", action="store_true",
                    help="re-check small cached marks against every source")
    ap.add_argument("--audit", action="store_true",
                    help="print each entity's mark size and how it is drawn")
    ap.add_argument("--floor", type=int, default=120)
    args = ap.parse_args()

    ents = tx.entities()

    if args.upgrade:
        gains = upgrade_cache(ents, floor=args.floor)
        print("\nupgraded %d marks" % len(gains))
    elif args.audit:
        rows = audit(ents)
        print("%-32s %-22s %5s  %-11s %s"
              % ("entity", "slug", "px", "source", "drawn as"))
        for px, name, slug, src, how in rows:
            print("%-32s %-22s %5d  %-11s %s" % (name, slug, px, src, how))
        weak = [r for r in rows if r[4] == "wordmark"]
        print("\n%d of %d set in type (no usable mark published)."
              % (len(weak), len(rows)))
        print("Drop assets/logos/override/<slug>.png to replace any of them:")
        for px, name, slug, src, how in weak:
            print("    %-32s -> %s.png" % (name, slug))
    else:
        print("warming logo cache for %d entities ..." % len(ents))
        rep = warm_cache(ents)
        print("\nsummary:")
        for s in sorted(rep):
            print("  %-11s %3d" % (s, len(rep[s])))
