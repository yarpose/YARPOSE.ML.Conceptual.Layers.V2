/* AI / ML Ecosystem Conceptual Layers - v3
   Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi. GPL-3.0-or-later.

   Layout is done by CSS, not by hand: the chips flow in ordinary flex rows
   and the browser decides where they land. Only afterwards do we measure
   where they ended up and draw the relationship curves to match. That is
   what makes the figure reflow cleanly at any window size, and it is the
   thing that was impossible while the layout lived inside a 3-D scene. */

(function () {
  "use strict";

  var DATA = window.__AILAYERS__;
  var byId = new Map(DATA.entities.map(function (e) { return [e.id, e]; }));
  var out = new Map(), inc = new Map();
  DATA.relations.forEach(function (r) {
    (out.get(r.s) || out.set(r.s, []).get(r.s)).push(r);
    (inc.get(r.t) || inc.set(r.t, []).get(r.t)).push(r);
  });
  var famColor = new Map(DATA.families.map(function (f) {
    return [f.key, f.color];
  }));

  var stage = document.querySelector(".stage");
  var canvas = document.querySelector(".canvas");
  var svg = d3.select(canvas).select("svg");
  var aside = document.querySelector("aside");
  var pinned = null;
  var hidden = new Set();          // relationship families switched off
  var query = "";
  var showAll = false;             // draw every link, not just the focused one

  /* ------------------------------------------------------------ build */

  function monogram(e) {
    var w = e.name.replace(/[\/\-]/g, " ").split(/\s+/).filter(Boolean);
    return w.length === 1 ? w[0].slice(0, 2).toUpperCase()
                          : w.slice(0, 3).map(function (s) {
                              return s[0]; }).join("").toUpperCase();
  }

  function chipMedia(e, cls) {
    if (e.logo) {
      return '<img src="' + e.logo + '" alt="" loading="lazy">';
    }
    return '<div class="mono' + (cls || "") + '">' + monogram(e) + "</div>";
  }

  var html = DATA.layers.slice().reverse().map(function (L) {
    var ents = DATA.entities.filter(function (e) { return e.layer === L.key; });
    var groups = L.groups.map(function (g) {
      var chips = ents.filter(function (e) { return e.group === g; })
        .map(function (e) {
          return '<button class="chip' + (e.status === "rising" ? " rising" : "") +
            '" data-id="' + e.id + '" style="--c:' + e.color + '" ' +
            'title="' + e.name + '">' + chipMedia(e) +
            "<span>" + e.label + "</span></button>";
        }).join("");
      return '<div class="group" data-group="' + g + '"><h3>' + g +
             '</h3><div class="chips">' + chips + "</div></div>";
    }).join("");
    return '<section class="layer" data-layer="' + L.key +
      '" style="--c:' + L.color + '"><div class="layer-head"><h2>' +
      L.title + "</h2><p>" + L.subtitle + '</p><span class="n">' +
      L.count + "</span></div>" + '<div class="groups">' + groups +
      "</div></section>";
  }).join("");

  canvas.insertAdjacentHTML("beforeend", html);
  var chips = Array.prototype.slice.call(canvas.querySelectorAll(".chip"));
  var chipById = new Map(chips.map(function (c) {
    return [c.dataset.id, c]; }));

  /* ------------------------------------------------- measure and draw */

  var pos = new Map();

  function measure() {
    var base = canvas.getBoundingClientRect();
    pos.clear();
    chips.forEach(function (c) {
      if (c.classList.contains("hidden")) return;
      var r = c.getBoundingClientRect();
      pos.set(c.dataset.id, {
        x: r.left - base.left + r.width / 2,
        y: r.top - base.top + r.height / 2
      });
    });
  }

  var TRIM = 30;        // stop short of the chip so a curve never crosses it

  function path(d) {
    var a = pos.get(d.s), b = pos.get(d.t);
    if (!a || !b) return null;
    var s = b.y < a.y ? -1 : 1;
    // the tangent at each end is vertical, so trimming is a vertical nudge
    var trim = Math.min(TRIM, Math.max(0, Math.abs(b.y - a.y) / 2 - 4));
    var ay = a.y + s * trim, by = b.y - s * trim;
    // a vertical-flow cubic: control points pull along the stack, so a link
    // reads as "this layer feeds that one" rather than a straight chord
    var dy = Math.max(30, Math.abs(by - ay) * 0.38);
    return "M" + a.x + "," + ay +
           " C" + a.x + "," + (ay + s * dy) +
           " " + b.x + "," + (by - s * dy) +
           " " + b.x + "," + by;
  }

  var links = svg.selectAll("path.link")
    .data(DATA.relations.filter(function (r) {
      return byId.has(r.s) && byId.has(r.t); }))
    .join("path")
      .attr("class", "link")
      .attr("stroke", function (d) { return famColor.get(d.fam); });

  function draw() {
    measure();
    links
      .attr("d", path)
      .attr("display", function (d) {
        return (!path(d) || hidden.has(d.fam)) ? "none" : null;
      });
    applyFocus();
  }

  /* --------------------------------------------------------- focusing */

  function neighbours(id) {
    var ids = new Set([id]), rel = [];
    (out.get(id) || []).forEach(function (r) {
      if (!hidden.has(r.fam)) { ids.add(r.t); rel.push(r); } });
    (inc.get(id) || []).forEach(function (r) {
      if (!hidden.has(r.fam)) { ids.add(r.s); rel.push(r); } });
    return { ids: ids, rel: rel };
  }

  var active = null;

  function applyFocus() {
    var id = pinned || active;
    document.body.classList.toggle("focusing", !!id);
    if (!id) {
      links.attr("stroke-opacity", showAll ? 0.17 : 0)
           .attr("stroke-width", 1);
      chips.forEach(function (c) {
        c.classList.remove("on", "root"); });
      return;
    }
    var n = neighbours(id);
    chips.forEach(function (c) {
      c.classList.toggle("on", n.ids.has(c.dataset.id));
      c.classList.toggle("root", c.dataset.id === id);
    });
    links
      .attr("stroke-opacity", function (d) {
        return (d.s === id || d.t === id) ? 0.95
                                          : (showAll ? 0.05 : 0); })
      .attr("stroke-width", function (d) {
        return (d.s === id || d.t === id) ? 2.1 : 1; })
      .filter(function (d) { return d.s === id || d.t === id; })
      .raise();
  }

  /* ------------------------------------------------------------ panel */

  function relRow(r, otherId, dir) {
    var o = byId.get(otherId);
    if (!o) return "";
    return '<div class="rel" data-goto="' + o.id + '" style="--c:' +
      famColor.get(r.fam) + '"><i></i>' +
      (dir === "out" ? "" : "← ") + o.name +
      (dir === "out" ? " →" : "") + "<em>" + r.kind + "</em></div>";
  }

  function openPanel(id) {
    var e = byId.get(id);
    if (!e) return;
    var o = (out.get(id) || []), i = (inc.get(id) || []);
    aside.innerHTML =
      '<button class="close" title="Close">×</button>' +
      '<div class="card-head">' + chipMedia(e, "") +
      '<div><h2>' + e.name + "</h2><div class='sub' style='color:" +
      e.color + "'>" +
      (DATA.layers.find(function (L) { return L.key === e.layer; }) || {}).title +
      " · " + e.group + "</div></div></div>" +
      '<p class="note">' + e.note + "</p>" +
      (e.domain ? '<div class="sub" style="font-family:var(--mono);font-size:11px;color:var(--muted)">' +
        e.domain + "</div>" : "") +
      (i.length ? "<h4>Depends on · " + i.length + "</h4>" +
        i.map(function (r) { return relRow(r, r.s, "in"); }).join("") : "") +
      (o.length ? "<h4>Feeds · " + o.length + "</h4>" +
        o.map(function (r) { return relRow(r, r.t, "out"); }).join("") : "");
    aside.classList.remove("empty");
  }

  function closePanel() {
    aside.classList.add("empty");
    aside.innerHTML = "";
    pinned = null;
    applyFocus();
  }

  aside.addEventListener("click", function (ev) {
    if (ev.target.closest(".close")) { closePanel(); return; }
    var row = ev.target.closest("[data-goto]");
    if (row) {
      var id = row.dataset.goto;
      pinned = id;
      openPanel(id);
      applyFocus();
      var c = chipById.get(id);
      if (c) c.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  });

  /* ----------------------------------------------------- interactions */

  canvas.addEventListener("mouseover", function (ev) {
    var c = ev.target.closest(".chip");
    if (!c || pinned) return;
    active = c.dataset.id;
    applyFocus();
  });
  canvas.addEventListener("mouseout", function (ev) {
    if (pinned) return;
    if (ev.relatedTarget && ev.relatedTarget.closest &&
        ev.relatedTarget.closest(".chip")) return;
    active = null;
    applyFocus();
  });
  canvas.addEventListener("click", function (ev) {
    var c = ev.target.closest(".chip");
    if (!c) return;
    pinned = (pinned === c.dataset.id) ? null : c.dataset.id;
    if (pinned) { openPanel(pinned); } else { closePanel(); }
    applyFocus();
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") closePanel();
  });

  /* ---------------------------------------------------------- filters */

  document.querySelector(".filters").addEventListener("click", function (ev) {
    var tg = ev.target.closest(".toggle");
    if (tg) {
      showAll = tg.getAttribute("aria-pressed") !== "true";
      tg.setAttribute("aria-pressed", String(showAll));
      applyFocus();
      return;
    }
    var b = ev.target.closest(".fam");
    if (!b) return;
    var k = b.dataset.fam;
    var on = b.getAttribute("aria-pressed") === "true";
    b.setAttribute("aria-pressed", String(!on));
    if (on) { hidden.add(k); } else { hidden.delete(k); }
    draw();
  });

  /* ----------------------------------------------------------- search */

  function runSearch() {
    var q = query.trim().toLowerCase();
    chips.forEach(function (c) {
      var e = byId.get(c.dataset.id);
      var hit = !q || (e.name + " " + e.group + " " + e.note)
        .toLowerCase().indexOf(q) >= 0;
      c.classList.toggle("hidden", !hit);
    });
    canvas.querySelectorAll(".group").forEach(function (g) {
      g.classList.toggle("empty",
        !g.querySelector(".chip:not(.hidden)"));
    });
    canvas.querySelectorAll(".layer").forEach(function (L) {
      L.classList.toggle("empty", !L.querySelector(".chip:not(.hidden)"));
    });
    draw();
  }

  var input = document.querySelector(".search input");
  input.addEventListener("input", function () {
    query = input.value; runSearch();
  });
  document.querySelector(".search button").addEventListener("click", function () {
    input.value = ""; query = ""; runSearch(); input.focus();
  });

  /* ------------------------------------------------------------ theme */

  // The theme is shared with the 3-D view: it is stored, and a tiny script
  // in <head> applies it before first paint so neither page flashes.
  var themeBox = document.getElementById("theme");
  function syncTheme() {
    var cur = document.documentElement.dataset.theme || "dark";
    themeBox.querySelectorAll("button").forEach(function (x) {
      x.setAttribute("aria-pressed", String(x.dataset.theme === cur)); });
  }
  themeBox.addEventListener("click", function (ev) {
    var b = ev.target.closest("button");
    if (!b) return;
    document.documentElement.dataset.theme = b.dataset.theme;
    try { localStorage.setItem("aiLayersTheme", b.dataset.theme); } catch (e) {}
    syncTheme();
  });
  syncTheme();

  /* ----------------------------------------------------- chrome ---- */

  var toggle = document.querySelector(".chrome-toggle");
  function setCollapsed(on) {
    document.body.classList.toggle("collapsed", on);
    toggle.title = on ? "Show the header (F)" : "Collapse the header (F)";
    setTimeout(draw, 360);          // the stage resizes, so re-measure
  }
  toggle.addEventListener("click", function () {
    setCollapsed(!document.body.classList.contains("collapsed"));
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "f" && !/^(INPUT|TEXTAREA)$/.test(ev.target.tagName)) {
      setCollapsed(!document.body.classList.contains("collapsed"));
    }
  });

  /* ------------------------------------------------------------- boot */

  var t;
  function schedule() { clearTimeout(t); t = setTimeout(draw, 90); }
  window.addEventListener("resize", schedule);
  if (window.ResizeObserver) {
    new ResizeObserver(schedule).observe(canvas);
  }
  canvas.querySelectorAll("img").forEach(function (im) {
    if (!im.complete) im.addEventListener("load", schedule, { once: true });
  });
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(draw);
  }
  draw();
  window.addEventListener("load", draw);
})();
