#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
page.py -- the HTML document the figure lives in.

Plotly's own `write_html` emits a bare <div> plus its default updatemenus,
which look like a 2014 dashboard and, worse, put the layer names *inside* the
3-D scene so they rotate with the canvas.  A layer name is a key, not an
object in the world.

So this module owns the page: a header, a fixed layer legend, styled controls
that call Plotly's API directly, the plot, and a footer.  Nothing is fetched
from the network -- plotly.js is inlined or vendored, the fonts are system
fonts, and the only script besides plotly is the one written below.

Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi
Licensed under the GNU General Public License v3 or later.
"""

from __future__ import annotations

import json

TITLE = "AI / ML Ecosystem Conceptual Layers"

FONT = ("ui-sans-serif, 'Segoe UI', system-ui, -apple-system, Roboto, "
        "Helvetica, Arial, sans-serif")
MONO = ("ui-monospace, 'Cascadia Mono', 'SF Mono', Consolas, "
        "'Liberation Mono', monospace")

CSS = """
*,*::before,*::after{box-sizing:border-box}
:root{
  --paper:#0B1120; --scene:#0B1120; --fg:#E8EEF6; --muted:#94A3B8;
  --panel:#111A2E; --border:#1E2B45; --accent:#EC4899; --radius:10px;
}
html,body{height:100%}
body{
  margin:0; background:var(--paper); color:var(--fg);
  font-family:__FONT__; font-size:14px; line-height:1.45;
  -webkit-font-smoothing:antialiased;
  display:flex; flex-direction:column;
  transition:background .25s ease,color .25s ease;
}
a{color:inherit}

header{
  display:flex; align-items:baseline; gap:18px; flex-wrap:wrap;
  padding:18px 24px 14px; border-bottom:1px solid var(--border);
}
header h1{margin:0; font-size:20px; font-weight:650; letter-spacing:-.01em}
header h1 em{font-style:normal; color:var(--accent); font-weight:750}
header .sub{color:var(--muted); font-size:13px}
header .stats{margin-left:auto; display:flex; gap:8px; flex-wrap:wrap}
.chip{
  font-family:__MONO__; font-size:11.5px; color:var(--muted);
  border:1px solid var(--border); border-radius:999px;
  padding:3px 11px; white-space:nowrap;
}
.chip b{color:var(--fg); font-weight:600}

.bar{
  display:flex; gap:22px; flex-wrap:wrap; align-items:center;
  padding:11px 24px; border-bottom:1px solid var(--border);
}
.group{display:flex; align-items:center; gap:9px}
.group>span{
  font-size:10.5px; letter-spacing:.09em; text-transform:uppercase;
  color:var(--muted); font-weight:600;
}
.seg{display:flex; border:1px solid var(--border); border-radius:var(--radius);
     overflow:hidden; background:var(--panel)}
.seg button{
  appearance:none; border:0; background:transparent; color:var(--muted);
  font:inherit; font-size:12.5px; padding:6px 13px; cursor:pointer;
  border-right:1px solid var(--border); transition:background .15s,color .15s;
  white-space:nowrap;
}
.seg button:last-child{border-right:0}
.seg button:hover{background:rgba(127,127,127,.12); color:var(--fg)}
.seg button[aria-pressed="true"]{background:var(--accent); color:#fff}

main{flex:1; display:flex; min-height:0}

aside{
  width:258px; flex:0 0 258px; padding:16px 10px 16px 24px;
  border-right:1px solid var(--border); overflow:auto;
}
aside h2{
  margin:0 0 4px; font-size:10.5px; letter-spacing:.09em;
  text-transform:uppercase; color:var(--muted); font-weight:600;
}
aside .note{margin:0 0 12px; font-size:11.5px; color:var(--muted)}
.layer{
  display:grid; grid-template-columns:4px 1fr auto; column-gap:10px;
  align-items:start; padding:8px 0; border-bottom:1px solid var(--border);
}
.layer:last-child{border-bottom:0}
.layer i{grid-column:1; grid-row:1/3; width:4px; border-radius:2px;
         background:var(--c); display:block; align-self:stretch}
.layer b{grid-column:2; grid-row:1; font-size:12.5px; font-weight:600;
         color:var(--fg); line-height:1.3}
.layer small{grid-column:2; grid-row:2; font-size:11px; color:var(--muted);
             line-height:1.35}
.layer u{
  grid-column:3; grid-row:1; text-decoration:none; font-family:__MONO__;
  font-size:11px; color:var(--muted); padding-top:1px;
}

#chart{flex:1; min-width:0}

footer{
  padding:10px 24px; border-top:1px solid var(--border);
  color:var(--muted); font-size:11.5px;
  display:flex; gap:16px; flex-wrap:wrap;
}
footer .right{margin-left:auto}

@media (max-width:900px){
  main{flex-direction:column}
  aside{width:auto; flex:none; border-right:0;
        border-bottom:1px solid var(--border); padding:14px 20px; max-height:34vh}
  #chart{min-height:62vh}
  header,.bar,footer{padding-left:20px; padding-right:20px}
}
"""

JS = """
(function(){
  var C = JSON.parse(document.getElementById('controls').textContent);
  var gd = document.getElementById('chart');

  function press(group, btn){
    group.querySelectorAll('button').forEach(function(b){
      b.setAttribute('aria-pressed', String(b === btn));
    });
  }
  function wire(id, fn){
    var g = document.getElementById(id);
    if(!g) return;
    g.addEventListener('click', function(ev){
      var b = ev.target.closest('button');
      if(!b) return;
      press(g, b);
      fn(b.dataset.key, b);
    });
  }

  wire('cam', function(k){ stop(); Plotly.relayout(gd, {'scene.camera': C.cameras[k]}); });
  wire('view', function(k){ Plotly.restyle(gd, {visible: C.views[k]}); });

  // ---- theme: repaints the figure and the page from one payload ----------
  function applyTheme(name){
    var t = C.themes[name];
    if(!t) return;
    Plotly.restyle(gd, t.restyle, t.indices);
    Plotly.relayout(gd, t.relayout);
    var r = document.documentElement.style;
    r.setProperty('--paper', t.page.paper);
    r.setProperty('--scene', t.page.scene);
    r.setProperty('--fg',    t.page.fg);
    r.setProperty('--muted', t.page.muted);
    r.setProperty('--panel', t.page.panel);
    r.setProperty('--border',t.page.border);
    document.documentElement.dataset.theme = name;
  }
  wire('theme', applyTheme);

  // ---- sweep -------------------------------------------------------------
  // Cards are built parallel to the default view, so a full 360 spin would
  // turn every logo edge-on. A sweep keeps them readable throughout.
  var raf = null, t0 = null;
  function stop(){
    if(raf){ cancelAnimationFrame(raf); raf = null; }
    var g = document.getElementById('motion');
    if(g) g.querySelectorAll('button').forEach(function(b){
      b.setAttribute('aria-pressed', String(b.dataset.key === 'stop'));
    });
  }
  function frame(ts){
    if(t0 === null) t0 = ts;
    var s = C.sweep;
    var a = (s.az + s.span * Math.sin(2*Math.PI*(ts - t0)/s.period)) * Math.PI/180;
    Plotly.relayout(gd, {'scene.camera.eye': {
      x: s.radius*Math.cos(a), y: s.radius*Math.sin(a), z: s.z
    }});
    raf = requestAnimationFrame(frame);
  }
  wire('motion', function(k){
    if(k === 'sweep'){ if(!raf){ t0 = null; raf = requestAnimationFrame(frame); } }
    else { stop(); }
  });
  gd.addEventListener('mousedown', stop);

  window.addEventListener('resize', function(){ Plotly.Plots.resize(gd); });
  if(C.theme !== 'dark') applyTheme(C.theme);
})();
"""


def _seg(group_id, label, items, active=0):
    bs = "".join(
        '<button type="button" data-key="%s" aria-pressed="%s">%s</button>'
        % (k, "true" if i == active else "false", v)
        for i, (k, v) in enumerate(items))
    return ('<div class="group"><span>%s</span>'
            '<div class="seg" id="%s">%s</div></div>' % (label, group_id, bs))


def render(plot_html: str, controls: dict, plotly_tag: str,
           title: str = TITLE) -> str:
    """Assemble the full document around Plotly's figure <div>."""
    st = controls["stats"]
    t0 = controls["themes"][controls["theme"]]["page"]

    layers = "".join(
        '<div class="layer" style="--c:%s"><i></i><b>%s</b>'
        '<u>%d</u><small>%s</small></div>'
        % (L["color"], L["title"], L["count"],
           " &middot; ".join(L.get("groups") or [L["subtitle"]]))
        for L in controls["layers"])

    bar = "".join([
        _seg("view", "View", [(k, k) for k in controls["views"]]),
        _seg("cam", "Camera", [(k, k) for k in controls["cameras"]]),
        _seg("motion", "Motion", [("sweep", "Sweep"), ("stop", "Stop")], 1),
        _seg("theme", "Theme",
             [("dark", "Dark"), ("light", "Light")],
             0 if controls["theme"] == "dark" else 1),
    ])

    css = (CSS.replace("__FONT__", FONT).replace("__MONO__", MONO)
           .replace("--paper:#0B1120", "--paper:%s" % t0["paper"])
           .replace("--scene:#0B1120", "--scene:%s" % t0["scene"])
           .replace("--fg:#E8EEF6", "--fg:%s" % t0["fg"])
           .replace("--muted:#94A3B8", "--muted:%s" % t0["muted"])
           .replace("--panel:#111A2E", "--panel:%s" % t0["panel"])
           .replace("--border:#1E2B45", "--border:%s" % t0["border"]))

    payload = json.dumps(controls, separators=(",", ":")).replace("</", "<\\/")

    return """<!doctype html>
<html lang="en" data-theme="%(theme)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s &mdash; v2</title>
<style>%(css)s</style>
%(plotly)s
</head>
<body>

<header>
  <h1>%(title)s <em>v2</em></h1>
  <div class="sub">a survey of who is in the stack, and what depends on what</div>
  <div class="stats">
    <span class="chip"><b>%(layers)d</b> layers</span>
    <span class="chip"><b>%(entities)d</b> entities</span>
    <span class="chip"><b>%(relations)d</b> relationships</span>
  </div>
</header>

<div class="bar">%(bar)s</div>

<main>
  <aside>
    <h2>Layers</h2>
    <p class="note">Top of the stack first. Hover any logo, figure or deck
       in the chart for detail; click a relationship in the chart legend to
       isolate it.</p>
    %(layers_html)s
  </aside>
  %(plot)s
</main>

<footer>
  <span>Drag to orbit &middot; scroll to zoom &middot; double-click to reset</span>
  <span class="right">GPL-3.0-or-later &middot; &copy; 2026
    M. B. Ghaznavi-Ghoushchi &middot; YARPOSE</span>
</footer>

<script type="application/json" id="controls">%(payload)s</script>
<script>%(js)s</script>
</body>
</html>
""" % dict(theme=controls["theme"], title=title, css=css, bar=bar,
           layers=st["layers"], entities=st["entities"],
           relations=st["relations"], layers_html=layers,
           plot=plot_html, payload=payload, plotly=plotly_tag, js=JS)
