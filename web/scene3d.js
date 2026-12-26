/* AI / ML Ecosystem Conceptual Layers - v3, three-dimensional view
   Copyright (C) 2026 M. B. Ghaznavi-Ghoushchi. GPL-3.0-or-later.

   The whole reason this view exists and the Plotly one could not: a logo
   here is a TEXTURE on a billboard sprite. A sprite always faces the
   camera, so every logo is square and crisp from any angle, at any zoom,
   with no counter-stretching and no camera-elevation bookkeeping. That was
   impossible in Plotly's 3-D scene, which cannot place an image at all. */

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
    return [f.key, f.color]; }));

  var host = document.getElementById("scene");
  var overlay = document.getElementById("labels");
  var aside = document.querySelector("aside");

  /* ------------------------------------------------------- geometry */

  var R_OUT = 8.6, R_IN = 4.6, GAP = 5.3, CHIP = 1.75;
  var layerZ = new Map();
  DATA.layers.forEach(function (L, i) { layerZ.set(L.key, i * GAP); });
  var TOP = (DATA.layers.length - 1) * GAP;

  var place = new Map();          // id -> THREE.Vector3
  DATA.layers.forEach(function (L) {
    var ents = DATA.entities.filter(function (e) { return e.layer === L.key; });
    var capOut = Math.min(ents.length, 14);
    var rings = [[ents.slice(0, capOut), R_OUT], [ents.slice(capOut), R_IN]];
    rings.forEach(function (pair) {
      var list = pair[0], r = pair[1], n = list.length;
      list.forEach(function (e, i) {
        var a = (2 * Math.PI * i) / n - Math.PI / 2;
        place.set(e.id, new THREE.Vector3(r * Math.cos(a),
                                          layerZ.get(L.key),
                                          r * Math.sin(a)));
      });
    });
  });

  /* --------------------------------------------------------- scene */

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(40, 1, 0.5, 900);
  var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  host.appendChild(renderer.domElement);

  var world = new THREE.Group();
  world.position.y = -TOP / 2;
  scene.add(world);

  function theme() {
    return document.documentElement.dataset.theme === "light" ? "light" : "dark";
  }
  var SKIN = {
    dark:  { card: "#F7FAFF", text: "#0B1220", fog: 0x080C16, plate: 0.10,
             rim: 0.85, dim: 0.09 },
    light: { card: "#FFFFFF", text: "#0B1220", fog: 0xEEF2F8, plate: 0.14,
             rim: 0.95, dim: 0.12 }
  };

  /* ------------------------------------------------- chip textures */
  /* Each sprite carries a small canvas: a rounded card, the logo, and an
     accent bar in the entity's colour -- the same chip as the 2-D view, so
     the two reads of the data look like one product. */

  var texCache = new Map();

  function chipTexture(e, img) {
    var S = 192, c = document.createElement("canvas");
    c.width = c.height = S;
    var g = c.getContext("2d"), sk = SKIN[theme()];
    var pad = 10, r = 26;
    g.save();
    g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = 12; g.shadowOffsetY = 4;
    g.fillStyle = sk.card;
    g.beginPath();
    g.moveTo(pad + r, pad);
    g.arcTo(S - pad, pad, S - pad, S - pad, r);
    g.arcTo(S - pad, S - pad, pad, S - pad, r);
    g.arcTo(pad, S - pad, pad, pad, r);
    g.arcTo(pad, pad, S - pad, pad, r);
    g.closePath(); g.fill();
    g.restore();
    if (img) {
      var box = S - 2 * pad - 34, sc = Math.min(box / img.width, box / img.height);
      var w = img.width * sc, h = img.height * sc;
      try { g.drawImage(img, (S - w) / 2, (S - h) / 2 - 6, w, h); } catch (_) {}
    } else {
      g.fillStyle = e.color; g.font = "700 56px ui-sans-serif, Segoe UI, sans-serif";
      g.textAlign = "center"; g.textBaseline = "middle";
      var w2 = e.name.replace(/[\/\-]/g, " ").split(/\s+/).filter(Boolean);
      g.fillText(w2.length === 1 ? w2[0].slice(0, 2).toUpperCase()
                 : w2.slice(0, 3).map(function (s) { return s[0]; })
                     .join("").toUpperCase(), S / 2, S / 2 - 6);
    }
    g.fillStyle = e.color;
    g.beginPath();
    g.roundRect(pad + 16, S - pad - 13, S - 2 * pad - 32, 7, 4);
    g.fill();
    var t = new THREE.CanvasTexture(c);
    t.anisotropy = 8;
    return t;
  }

  var sprites = [], spriteById = new Map();

  DATA.entities.forEach(function (e) {
    var mat = new THREE.SpriteMaterial({ transparent: true, depthWrite: false });
    var sp = new THREE.Sprite(mat);
    sp.position.copy(place.get(e.id));
    sp.scale.set(CHIP, CHIP, 1);
    sp.userData.id = e.id;
    world.add(sp);
    sprites.push(sp); spriteById.set(e.id, sp);

    if (e.logo) {
      var img = new Image();
      img.onload = function () {
        texCache.set(e.id, img);
        mat.map = chipTexture(e, img); mat.needsUpdate = true; dirty = true;
      };
      img.onerror = function () {
        mat.map = chipTexture(e, null); mat.needsUpdate = true; dirty = true;
      };
      img.src = e.logo;
    } else {
      mat.map = chipTexture(e, null);
    }
  });

  function restyleChips() {
    DATA.entities.forEach(function (e) {
      var sp = spriteById.get(e.id);
      if (sp) {
        sp.material.map = chipTexture(e, texCache.get(e.id) || null);
        sp.material.needsUpdate = true;
      }
    });
    dirty = true;
  }

  /* --------------------------------------------------------- plates */

  var plates = [];
  DATA.layers.forEach(function (L) {
    var col = new THREE.Color(L.color), y = layerZ.get(L.key);
    var disc = new THREE.Mesh(
      new THREE.CircleGeometry(R_OUT + 1.9, 96),
      new THREE.MeshBasicMaterial({ color: col, transparent: true,
        opacity: SKIN[theme()].plate, side: THREE.DoubleSide,
        depthWrite: false }));
    disc.rotation.x = -Math.PI / 2; disc.position.y = y;
    var rim = new THREE.Mesh(
      new THREE.RingGeometry(R_OUT + 1.76, R_OUT + 1.9, 96),
      new THREE.MeshBasicMaterial({ color: col, transparent: true,
        opacity: SKIN[theme()].rim, side: THREE.DoubleSide,
        depthWrite: false }));
    rim.rotation.x = -Math.PI / 2; rim.position.y = y + 0.01;
    world.add(disc); world.add(rim);
    plates.push({ disc: disc, rim: rim });
  });

  /* ---------------------------------------------------------- links */

  var curves = [];
  DATA.relations.forEach(function (r) {
    var a = place.get(r.s), b = place.get(r.t);
    if (!a || !b) return;
    var mid = a.clone().add(b).multiplyScalar(0.5);
    mid.x *= 0.34; mid.z *= 0.34;            // bow through the core
    var pts = new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(26);
    var geo = new THREE.BufferGeometry().setFromPoints(pts);
    var mat = new THREE.LineBasicMaterial({
      color: new THREE.Color(famColor.get(r.fam)), transparent: true,
      opacity: 0, depthWrite: false });
    var line = new THREE.Line(geo, mat);
    line.userData = r;
    world.add(line); curves.push(line);
  });

  /* ------------------------------------------------- orbit controls */
  /* Hand-rolled: the stock addon is a separate ES module and this needs to
     stay one offline file. Spherical drag, wheel dolly, inertia. */

  var sph = { r: 72, theta: Math.PI * 0.25, phi: Math.PI * 0.40 };
  var hidden = new Set();        // relationship families switched off
  var showAll = false;           // draw the whole web, not just the focus
  var spin = false;              // slow auto-rotation
  var activeLayer = null;        // null = looking at the whole stack
  var tw = null;                 // in-flight camera tween

  /* Travelling to a layer moves the world under a fixed camera rather than
     the camera through the world: the stack stays centred on screen and the
     orbit controls keep working mid-flight. */
  function tweenTo(to, dur) {
    tw = { t0: performance.now(), dur: dur || 700,
           from: { y: world.position.y, phi: sph.phi, r: sph.r }, to: to };
  }
  function stepTween() {
    if (!tw) return;
    var k = Math.min(1, (performance.now() - tw.t0) / tw.dur);
    var e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    var f = tw.from, t = tw.to;
    if (t.y !== undefined) world.position.y = f.y + (t.y - f.y) * e;
    if (t.phi !== undefined) sph.phi = f.phi + (t.phi - f.phi) * e;
    if (t.r !== undefined) sph.r = f.r + (t.r - f.r) * e;
    if (k >= 1) tw = null;
    dirty = true;
  }
  var vel = { t: 0, p: 0 }, drag = null, dirty = true;

  function applyCamera() {
    var r = sph.r, p = Math.max(0.12, Math.min(Math.PI - 0.12, sph.phi));
    camera.position.set(r * Math.sin(p) * Math.sin(sph.theta),
                        r * Math.cos(p),
                        r * Math.sin(p) * Math.cos(sph.theta));
    camera.lookAt(0, 0, 0);
  }

  renderer.domElement.addEventListener("pointerdown", function (ev) {
    drag = { x: ev.clientX, y: ev.clientY, moved: 0 };
    tw = null;
    renderer.domElement.setPointerCapture(ev.pointerId);
  });
  renderer.domElement.addEventListener("pointermove", function (ev) {
    if (!drag) { hoverAt(ev); return; }
    var dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
    drag.x = ev.clientX; drag.y = ev.clientY;
    drag.moved += Math.abs(dx) + Math.abs(dy);
    vel.t = -dx * 0.006; vel.p = -dy * 0.005;
    sph.theta += vel.t; sph.phi += vel.p;
    dirty = true;
  });
  renderer.domElement.addEventListener("pointerup", function (ev) {
    var tap = drag && drag.moved < 5;
    drag = null;
    if (tap) clickAt(ev);
  });
  renderer.domElement.addEventListener("wheel", function (ev) {
    ev.preventDefault();
    tw = null;
    sph.r = Math.max(16, Math.min(220, sph.r * (1 + Math.sign(ev.deltaY) * 0.09)));
    dirty = true;
  }, { passive: false });

  /* ------------------------------------------------------- picking */

  var ray = new THREE.Raycaster();
  var ndc = new THREE.Vector2();
  var hovered = null, pinned = null;

  function pick(ev) {
    var r = renderer.domElement.getBoundingClientRect();
    ndc.x = ((ev.clientX - r.left) / r.width) * 2 - 1;
    ndc.y = -((ev.clientY - r.top) / r.height) * 2 + 1;
    ray.setFromCamera(ndc, camera);
    var hits = ray.intersectObjects(sprites, false);
    for (var i = 0; i < hits.length; i++) {
      var eid = hits[i].object.userData.id;
      if (!activeLayer || byId.get(eid).layer === activeLayer) return eid;
    }
    return null;
  }
  function hoverAt(ev) {
    var id = pick(ev);
    renderer.domElement.style.cursor = id ? "pointer" : "grab";
    if (id === hovered) return;
    hovered = id;
    if (!pinned) focus(hovered);
  }
  function clickAt(ev) {
    var id = pick(ev);
    if (!id) { pinned = null; closePanel(); focus(null); return; }
    pinned = (pinned === id) ? null : id;
    if (pinned) { openPanel(pinned); focus(pinned); }
    else { closePanel(); focus(null); }
  }

  /* --------------------------------------------------------- focus */

  var litIds = new Set(), litRel = [];

  function focus(id) {
    litIds = new Set(); litRel = [];
    if (id) {
      litIds.add(id);
      (out.get(id) || []).forEach(function (r) {
        if (!hidden.has(r.fam)) { litIds.add(r.t); litRel.push(r); } });
      (inc.get(id) || []).forEach(function (r) {
        if (!hidden.has(r.fam)) { litIds.add(r.s); litRel.push(r); } });
    }
    var sk = SKIN[theme()];
    sprites.forEach(function (sp) {
      var here = !activeLayer || byId.get(sp.userData.id).layer === activeLayer;
      var on = !id || litIds.has(sp.userData.id);
      sp.material.opacity = !here ? 0.07 : (on ? 1 : sk.dim);
      var big = id && sp.userData.id === id;
      sp.scale.set(big ? CHIP * 1.5 : CHIP, big ? CHIP * 1.5 : CHIP, 1);
      sp.renderOrder = (here && on) ? 2 : 1;
    });
    plates.forEach(function (p, i) {
      var here = !activeLayer || DATA.layers[i].key === activeLayer;
      p.disc.material.opacity = sk.plate * (here ? 1 : 0.3);
      p.rim.material.opacity = sk.rim * (here ? 1 : 0.22);
    });
    curves.forEach(function (ln) {
      var r = ln.userData;
      if (hidden.has(r.fam)) { ln.visible = false; return; }
      var on = id && (r.s === id || r.t === id);
      /* "Show all" while parked on a layer means that layer's web, which is
         the only way 236 curves at once stays readable. */
      var amb = showAll && !id && (!activeLayer ||
        byId.get(r.s).layer === activeLayer ||
        byId.get(r.t).layer === activeLayer);
      ln.material.opacity = on ? 0.95 : (amb ? 0.14 : 0);
      ln.visible = !!(on || amb);
    });
    buildLabels(id);
    dirty = true;
  }

  /* -------------------------------------------------------- labels */
  /* Projected DOM text rather than canvas sprites: real text, real CSS,
     crisp at any zoom, and only drawn for what is actually in focus. */

  var labelEls = [];
  function buildLabels(id) {
    overlay.innerHTML = ""; labelEls = [];
    /* Parked on one layer with nothing picked, name everything on it --
       that is the whole point of stopping there. */
    var show = id ? litIds : (activeLayer ? new Set(DATA.entities
      .filter(function (e) { return e.layer === activeLayer; })
      .map(function (e) { return e.id; })) : null);
    if (!show) return;
    show.forEach(function (eid) {
      var e = byId.get(eid);
      var d = document.createElement("div");
      d.className = "lbl3" + (eid === id ? " root" : "");
      d.textContent = e.label;
      d.style.setProperty("--c", e.color);
      overlay.appendChild(d);
      labelEls.push({ el: d, id: eid });
    });
  }
  var tmp = new THREE.Vector3();
  function placeLabels() {
    if (!labelEls.length) return;
    var r = renderer.domElement.getBoundingClientRect();
    labelEls.forEach(function (L) {
      var sp = spriteById.get(L.id);
      tmp.copy(sp.position); world.localToWorld(tmp); tmp.project(camera);
      var x = (tmp.x * 0.5 + 0.5) * r.width;
      var y = (-tmp.y * 0.5 + 0.5) * r.height;
      L.el.style.transform = "translate(-50%,-50%) translate(" +
        x.toFixed(1) + "px," + (y - 32).toFixed(1) + "px)";
      L.el.style.display = (tmp.z > 1) ? "none" : "";
    });
  }

  /* --------------------------------------------------------- panel */

  function media(e) {
    return e.logo ? '<img src="' + e.logo + '" alt="">'
      : '<div class="mono" style="background:' + e.color + '">' +
        e.name.slice(0, 2).toUpperCase() + "</div>";
  }
  function relRow(r, otherId, dir) {
    var o = byId.get(otherId); if (!o) return "";
    return '<div class="rel" data-goto="' + o.id + '" style="--c:' +
      famColor.get(r.fam) + '"><i></i>' + (dir === "out" ? "" : "← ") +
      o.name + (dir === "out" ? " →" : "") + "<em>" + r.kind + "</em></div>";
  }
  function openPanel(id) {
    var e = byId.get(id); if (!e) return;
    var o = out.get(id) || [], i = inc.get(id) || [];
    aside.innerHTML = '<button class="close" title="Close">×</button>' +
      '<div class="card-head">' + media(e) + "<div><h2>" + e.name +
      "</h2><div class='sub' style='color:" + e.color + "'>" +
      (DATA.layers.find(function (L) { return L.key === e.layer; }) || {}).title +
      " · " + e.group + "</div></div></div>" +
      '<p class="note">' + e.note + "</p>" +
      (i.length ? "<h4>Depends on · " + i.length + "</h4>" +
        i.map(function (r) { return relRow(r, r.s, "in"); }).join("") : "") +
      (o.length ? "<h4>Feeds · " + o.length + "</h4>" +
        o.map(function (r) { return relRow(r, r.t, "out"); }).join("") : "");
    aside.classList.remove("empty");
  }
  function closePanel() {
    aside.classList.add("empty"); aside.innerHTML = "";
  }
  aside.addEventListener("click", function (ev) {
    if (ev.target.closest(".close")) { pinned = null; closePanel(); focus(null); return; }
    var row = ev.target.closest("[data-goto]");
    if (row) { pinned = row.dataset.goto; openPanel(pinned); focus(pinned); flyTo(pinned); }
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") { pinned = null; closePanel(); focus(null); }
  });

  function flyTo(id) {
    var p = place.get(id); if (!p) return;
    tw = null;
    sph.theta = Math.atan2(p.x, p.z);
    sph.phi = Math.PI * 0.42;
    world.position.y = -p.y;                  // bring that layer to eye level
    dirty = true;
  }

  /* ------------------------------------------------------ controls */

  /* The choice is shared with the 2-D view through localStorage, and a
     script in <head> puts it on <html> before first paint. The scene must
     therefore adopt whatever is already there rather than assume dark --
     that mismatch is why the 2-D theme used to be ignored here. */
  var themeBox = document.getElementById("theme");
  function syncTheme() {
    var cur = theme(), sk = SKIN[cur];
    themeBox.querySelectorAll("button").forEach(function (x) {
      x.setAttribute("aria-pressed", String(x.dataset.theme === cur)); });
    plates.forEach(function (p) {
      p.disc.material.opacity = sk.plate; p.rim.material.opacity = sk.rim; });
    restyleChips();
    focus(pinned || hovered);
  }
  themeBox.addEventListener("click", function (ev) {
    var b = ev.target.closest("button"); if (!b) return;
    document.documentElement.dataset.theme = b.dataset.theme;
    try { localStorage.setItem("aiLayersTheme", b.dataset.theme); } catch (e) {}
    syncTheme();
  });

  var chrome = document.querySelector(".chrome-toggle");
  function setCollapsed(on) {
    document.body.classList.toggle("collapsed", on);
    chrome.title = on ? "Show the header (F)" : "Collapse the header (F)";
    setTimeout(size, 360);          // after the CSS transition settles
  }
  chrome.addEventListener("click", function () {
    setCollapsed(!document.body.classList.contains("collapsed"));
  });

  /* ----------------------------------------------------- filters */

  document.querySelector(".filters").addEventListener("click", function (ev) {
    var tg = ev.target.closest(".toggle");
    if (tg) {
      showAll = tg.getAttribute("aria-pressed") !== "true";
      tg.setAttribute("aria-pressed", String(showAll));
      focus(pinned || hovered);
      return;
    }
    var b = ev.target.closest(".fam"); if (!b) return;
    var on = b.getAttribute("aria-pressed") === "true";
    b.setAttribute("aria-pressed", String(!on));
    if (on) { hidden.add(b.dataset.fam); } else { hidden.delete(b.dataset.fam); }
    focus(pinned || hovered);
  });

  /* ------------------------------------------------------- rotation */

  var spinBtn = document.querySelector(".toggle.spin");
  function setSpin(on) {
    spin = on;
    spinBtn.setAttribute("aria-pressed", String(spin));
    if (spin) { vel.t = 0; vel.p = 0; }   // don't fight leftover inertia
    dirty = true;
  }
  spinBtn.addEventListener("click", function () { setSpin(!spin); });

  /* ------------------------------------------------- layer travel */

  var rail = document.querySelector(".rail");
  var KEYS = DATA.layers.map(function (L) { return L.key; });   // bottom -> top

  function setLayer(key) {
    activeLayer = key || null;
    rail.querySelectorAll("button[data-layer]").forEach(function (b) {
      b.setAttribute("aria-pressed",
        String((b.dataset.layer || "") === (activeLayer || ""))); });
    if (activeLayer) {
      // bring that plate to eye level and settle just above its rim
      tweenTo({ y: -layerZ.get(activeLayer), phi: Math.PI * 0.43, r: 30 });
    } else {
      tweenTo({ y: -TOP / 2, phi: Math.PI * 0.40, r: 72 });
    }
    focus(pinned || hovered);
  }
  function step(dir) {
    var i = activeLayer ? KEYS.indexOf(activeLayer)
                        : (dir > 0 ? -1 : KEYS.length);
    setLayer(KEYS[Math.max(0, Math.min(KEYS.length - 1, i + dir))]);
  }
  rail.addEventListener("click", function (ev) {
    var b = ev.target.closest("button"); if (!b) return;
    if (b.dataset.step) { step(b.dataset.step === "up" ? 1 : -1); return; }
    if (b.dataset.layer !== undefined) setLayer(b.dataset.layer);
  });

  document.addEventListener("keydown", function (ev) {
    if (/^(INPUT|TEXTAREA)$/.test(ev.target.tagName)) return;
    if (ev.key === "ArrowUp") { ev.preventDefault(); step(1); }
    else if (ev.key === "ArrowDown") { ev.preventDefault(); step(-1); }
    else if (ev.key === "r" || ev.key === "R") { setSpin(!spin); }
    else if (ev.key === "f" || ev.key === "F") {
      setCollapsed(!document.body.classList.contains("collapsed"));
    }
  });

  document.querySelector(".view3d").addEventListener("click", function (ev) {
    var b = ev.target.closest("button[data-act]"); if (!b) return;
    var a = b.dataset.act;
    if (a === "reset") { sph.theta = Math.PI * 0.25; setLayer(""); return; }
    if (a === "top")   { sph.phi = 0.2; }
    if (a === "side")  { sph.phi = Math.PI * 0.5; }
    dirty = true;
  });

  /* ----------------------------------------------------------- loop */

  function size() {
    var w = host.clientWidth, h = host.clientHeight;
    renderer.setSize(w, h);
    camera.aspect = w / h; camera.updateProjectionMatrix();
    dirty = true;
  }
  window.addEventListener("resize", size);

  function tick() {
    requestAnimationFrame(tick);
    stepTween();
    if (!drag && !tw) {
      if (Math.abs(vel.t) > 1e-4 || Math.abs(vel.p) > 1e-4) {
        sph.theta += vel.t; sph.phi += vel.p;
        vel.t *= 0.92; vel.p *= 0.92; dirty = true;
      } else if (spin) {
        sph.theta += 0.0024; dirty = true;
      }
    }
    if (!dirty) { placeLabels(); return; }
    dirty = false;
    applyCamera();
    renderer.render(scene, camera);
    placeLabels();
  }

  size(); applyCamera(); syncTheme(); tick();
  renderer.domElement.style.cursor = "grab";
})();
