/* Hospital EV hubs, Greater Cairo. Plain script, no build step. MapLibre GL + deck.gl overlay. */
(function () {
'use strict';

var STYLES = {
  dark: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
  light: 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json'
};
var OSM_FALLBACK = { version: 8, sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, attribution: '&copy; OpenStreetMap contributors' } }, layers: [{ id: 'osm', type: 'raster', source: 'osm' }] };
var CASES = [
  { id: 'base', name: 'Base', sub: 'base inputs' },
  { id: 'upside', name: 'Upside', sub: 'faster EVs' },
  { id: 'upside_cheap', name: 'Upside', sub: 'capex -30%' }
];
var STRUCTS = [
  { id: 's1', name: 'S1', sub: 'Operator owns', long: 'Operator-owned' },
  { id: 's2', name: 'S2', sub: 'Host funds canopy', long: 'Host-financed canopy (PPA)' },
  { id: 's3', name: 'S3', sub: 'Hospital owns', long: 'Hospital-owned' }
];
var BUDGETS = [2, 4, 8, 16];
var YEARS = [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034];
var YCOL = ['#8b6cf0', '#6c86f2', '#3f9fe0', '#21b2b4', '#2fbf86', '#6dcb5a', '#b5d332', '#f2d21f', '#ffb000'];
var METRICS = { kwh_2026: 'kWh/day in 2026', kwh_2030: 'kWh/day in 2030', kwh_2035: 'kWh/day in 2035', beds_est: 'estimated beds', veh_day: 'vehicles/day' };

var S = { theme: 'dark', view: 'map', tab: 'explore', cse: 'base', struct: 's2', metric: 'kwh_2030', budgetIdx: 2, obj: 'v', chargers: false, subs: false, sel: null, hover: null };
var D = {};            // loaded data
var H = [];            // hospital properties + coords
var HBY = {};          // cid -> hospital
var map, overlay, mapReady = false, site = null, siteFor = null;
var $ = function (id) { return document.getElementById(id); };
var isDesk = function () { return window.matchMedia('(min-width: 900px)').matches; };

/* ---------- formatting ---------- */
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function sgn(v) { return v < 0 ? '−' : v > 0 ? '+' : ''; }
function usd(v, plus) {
  if (v == null || isNaN(v)) return 'n/a';
  var a = Math.abs(v), s = plus ? sgn(v) : (v < 0 ? '−' : '');
  if (a >= 1e6) return s + '$' + (a / 1e6).toFixed(2) + 'M';
  if (a >= 1e3) return s + '$' + Math.round(a / 1e3) + 'k';
  return s + '$' + Math.round(a);
}
function n0(v) { return v == null ? 'n/a' : Math.round(v).toLocaleString('en-US'); }
function n1(v) { return v == null ? 'n/a' : (+v).toFixed(1); }
function pct(v) { return v == null ? 'n/a' : (v * 100).toFixed(1) + '%'; }
function cls(v) { return v < 0 ? 'cellneg' : v > 0 ? 'cellpos' : ''; }
function csvg(c) { return CASES.filter(function (x) { return x.id === c; })[0]; }

/* ---------- data ---------- */
function getJSON(url) {
  return fetch(url).then(function (r) {
    if (!r.ok) throw new Error(url + ' returned HTTP ' + r.status);
    return r.text();
  }).then(function (t) { return JSON.parse(t.replace(/\bNaN\b/g, 'null')); });
}
var ESSENTIAL = ['hospitals.geojson', 'portfolio.json', 'meta.json', 'sensitivity.json', 'unit_economics.json'];
var OPTIONAL = ['existing_chargers.json', 'substations.geojson', 'buildings.geojson', 'parking.geojson'];

function loadAll() {
  var failed = [];
  var keyOf = function (f) { return f.replace(/\..*/, ''); };
  var jobs = ESSENTIAL.concat(OPTIONAL.slice(0, 2)).map(function (f) {
    return getJSON('data/' + f).then(function (d) { D[keyOf(f)] = d; }).catch(function (e) { failed.push({ f: f, e: e }); });
  });
  return Promise.all(jobs).then(function () {
    var bad = failed.filter(function (x) { return ESSENTIAL.indexOf(x.f) >= 0; });
    if (bad.length) throw { failed: bad };
    D.optFailed = failed.map(function (x) { return x.f; });
  });
}
var bigP = null;
function loadBig() {
  if (bigP) return bigP;
  bigP = Promise.all(['buildings.geojson', 'parking.geojson'].map(function (f) {
    return getJSON('data/' + f).then(function (d) { return d; }).catch(function (e) { console.warn('optional data missing', f, e); return null; });
  })).then(function (r) { D.buildings = r[0] ? prepPolys(r[0]) : null; D.parking = r[1] ? prepPolys(r[1]) : null; });
  return bigP;
}
function prepPolys(gj) {
  // flatten (Multi)Polygons to {ring, c:[lon,lat], area_m2}
  var out = [];
  gj.features.forEach(function (f) {
    var g = f.geometry; if (!g) return;
    var polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
    polys.forEach(function (p) {
      var ring = p[0], sx = 0, sy = 0;
      for (var i = 0; i < ring.length - 1; i++) { sx += ring[i][0]; sy += ring[i][1]; }
      var n = Math.max(1, ring.length - 1), c = [sx / n, sy / n];
      out.push({ ring: ring, c: c, a: ringArea(ring, c[1]) });
    });
  });
  return out;
}
function ringArea(ring, lat) {
  var mx = 111320 * Math.cos(lat * Math.PI / 180), my = 110540, a = 0;
  for (var i = 0; i < ring.length - 1; i++) a += ring[i][0] * mx * ring[i + 1][1] * my - ring[i + 1][0] * mx * ring[i][1] * my;
  return Math.abs(a) / 2;
}

/* ---------- scales ---------- */
function hex2rgb(h) { return [parseInt(h.substr(1, 2), 16), parseInt(h.substr(3, 2), 16), parseInt(h.substr(5, 2), 16)]; }
var RAMPS = {
  dark: { neutral: hex2rgb('#8fa19c'), loss: hex2rgb('#ff5a47'), gain: hex2rgb('#3ee09f') },
  light: { neutral: hex2rgb('#aab4ae'), loss: hex2rgb('#b8200f'), gain: hex2rgb('#0b8a58') }
};
function mix(a, b, t) { return [Math.round(a[0] + (b[0] - a[0]) * t), Math.round(a[1] + (b[1] - a[1]) * t), Math.round(a[2] + (b[2] - a[2]) * t)]; }
function npvScale() {
  var v = H.map(function (h) { return Math.abs(h.fin[S.cse][S.struct].npv); }).sort(function (a, b) { return a - b; });
  return Math.max(10000, v[Math.floor(v.length * 0.97)]);
}
var curScale = 1;
function npvColor(npv) {
  var R = RAMPS[S.theme], t = Math.min(1, Math.abs(npv) / curScale);
  t = Math.pow(t, 0.6);
  return mix(R.neutral, npv < 0 ? R.loss : R.gain, 0.25 + 0.75 * t);
}
var curMax = 1;
function radius(h) { return 3 + 12 * Math.sqrt(Math.max(0, h[S.metric]) / curMax); }

/* ---------- portfolio ---------- */
function portfolio() {
  var b = BUDGETS[S.budgetIdx], key = (S.obj === 'v' ? 'v_' + S.struct : 'cov') + '|' + b;
  var p = D.portfolio[S.cse][key];
  if (!p) return null;
  var yr = {}; p.sel.forEach(function (s) { yr[s[0]] = s[1]; });
  var raw = 0; p.sel.forEach(function (s) { raw += HBY[s[0]].fin[S.cse].capex; });
  return { p: p, yr: yr, scale: raw ? p.capex / raw : 1, key: key, budget: b };
}

/* ---------- map ---------- */
function initMap() {
  var mob = !isDesk();
  map = new maplibregl.Map({ container: 'map', style: STYLES[S.theme], center: [31.3, 30.03], zoom: mob ? 8.4 : 9.3, attributionControl: { compact: true }, maxPitch: 70, dragRotate: true });
  map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'bottom-right');
  overlay = new deck.MapboxOverlay({ interleaved: false, layers: [], onHover: onHover, onClick: onClick, getCursor: function (s) { return s.isHovering ? 'pointer' : 'grab'; } });
  map.addControl(overlay);
  var fell = false;
  map.on('error', function (e) {
    if (!fell && e && e.error && /style|fetch|Failed/i.test(String(e.error.message || '')) && !map.isStyleLoaded()) {
      fell = true; console.warn('Basemap style failed, using OSM raster fallback'); map.setStyle(OSM_FALLBACK);
    }
  });
  map.on('move', function () { if (S.hover != null) hideTip(); });
  return new Promise(function (res) { map.on('load', function () { mapReady = true; res(); }); });
}

function onHover(info) {
  var o = info && info.object, tip = $('tooltip');
  if (o && info.layer && info.layer.id === 'hospitals') {
    S.hover = o.cid;
    var f = o.fin[S.cse][S.struct];
    tip.innerHTML = '<b dir="auto">' + esc(o.name) + '</b>' + (o.name_ar && o.name_ar !== o.name ? '<span class="ar" lang="ar">' + esc(o.name_ar) + '</span>' : '') +
      '<div class="row"><span>' + METRICS[S.metric] + '</span><span class="num">' + n0(o[S.metric]) + '</span></div>' +
      '<div class="row"><span>NPV, ' + STRUCTS.filter(function (x) { return x.id === S.struct; })[0].name + '</span><span class="num ' + (f.npv < 0 ? 'neg' : 'pos') + '">' + usd(f.npv, true) + '</span></div>' +
      '<div class="row"><span>Click for details</span><span></span></div>';
    tip.hidden = false;
    var w = $('stage').clientWidth, x = info.x + 14, y = info.y + 14;
    if (x + 270 > w) x = info.x - 274; if (x < 4) x = 4;
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  } else hideTip();
}
function hideTip() { S.hover = null; $('tooltip').hidden = true; }
function onClick(info) {
  if (info && info.object && info.layer && info.layer.id === 'hospitals') select(info.object.cid);
}

/* ---------- layers ---------- */
function layers() {
  var L = [], dark = S.theme === 'dark', pf = (S.tab === 'portfolio' && S.view === 'map') ? portfolio() : null;
  var zoomed = S.sel != null;
  if (S.chargers && D.existing_chargers) {
    L.push(new deck.ScatterplotLayer({ id: 'chargers', data: D.existing_chargers, getPosition: function (d) { return [d.lon, d.lat]; }, getRadius: function (d) { return d.dc ? 4.5 : 3.2; }, radiusUnits: 'pixels', getFillColor: function (d) { return d.dc ? [111, 176, 242, 235] : [111, 176, 242, 150]; }, stroked: true, getLineColor: dark ? [8, 20, 30, 220] : [255, 255, 255, 230], lineWidthMinPixels: 1, pickable: false }));
  }
  if (S.subs && D.substations) {
    L.push(new deck.ScatterplotLayer({ id: 'subs', data: D.substations.features, getPosition: function (d) { return d.geometry.coordinates; }, getRadius: 4.5, radiusUnits: 'pixels', filled: false, stroked: true, getLineColor: [183, 147, 240, 255], lineWidthMinPixels: 2, pickable: false }));
  }
  var sel = S.sel != null ? HBY[S.sel] : null;
  if (sel) {
    var pos = [sel.lon, sel.lat];
    L.push(new deck.ScatterplotLayer({ id: 'ring3', data: [sel], getPosition: function () { return pos; }, getRadius: 3000, radiusUnits: 'meters', filled: true, getFillColor: dark ? [102, 203, 216, 14] : [14, 90, 102, 14], stroked: true, getLineColor: dark ? [102, 203, 216, 200] : [14, 90, 102, 200], lineWidthMinPixels: 1.5, pickable: false }));
    L.push(new deck.ScatterplotLayer({ id: 'ring1', data: [sel], getPosition: function () { return pos; }, getRadius: 1000, radiusUnits: 'meters', filled: false, stroked: true, getLineColor: dark ? [102, 203, 216, 150] : [14, 90, 102, 150], lineWidthMinPixels: 1, pickable: false }));
  }
  var sorted = H.slice().sort(function (a, b) { return radius(b) - radius(a); });
  var inPf = pf ? pf.yr : null;
  L.push(new deck.ScatterplotLayer({
    id: 'hospitals', data: sorted, pickable: true, autoHighlight: true, highlightColor: [255, 255, 255, 90],
    getPosition: function (d) { return [d.lon, d.lat]; }, getRadius: radius, radiusUnits: 'pixels',
    getFillColor: function (d) {
      var c = npvColor(d.fin[S.cse][S.struct].npv), a = zoomed ? 150 : 225;
      if (inPf && pf.p.sel.length && inPf[d.cid] == null) a = 90;
      return [c[0], c[1], c[2], a];
    },
    stroked: true, getLineColor: dark ? [8, 18, 20, 230] : [255, 255, 255, 240], lineWidthMinPixels: 1,
    updateTriggers: { getRadius: [S.metric], getFillColor: [S.cse, S.struct, S.theme, S.tab, S.budgetIdx, S.obj, zoomed, curScale] }
  }));
  if (pf && pf.p.sel.length) {
    var pts = pf.p.sel.map(function (s) { return { h: HBY[s[0]], y: s[1] }; });
    L.push(new deck.ScatterplotLayer({ id: 'pf-halo', data: pts, getPosition: function (d) { return [d.h.lon, d.h.lat]; }, getRadius: function (d) { return radius(d.h) + 4; }, radiusUnits: 'pixels', filled: false, stroked: true, getLineColor: dark ? [8, 18, 20, 255] : [255, 255, 255, 255], lineWidthMinPixels: 6, pickable: false, updateTriggers: { getRadius: [S.metric] } }));
    L.push(new deck.ScatterplotLayer({ id: 'pf-ring', data: pts, getPosition: function (d) { return [d.h.lon, d.h.lat]; }, getRadius: function (d) { return radius(d.h) + 4; }, radiusUnits: 'pixels', filled: false, stroked: true, getLineColor: function (d) { var c = hex2rgb(YCOL[Math.max(0, Math.min(8, d.y - 2026))]); return [c[0], c[1], c[2], 255]; }, lineWidthMinPixels: 3.5, pickable: false, updateTriggers: { getRadius: [S.metric], getLineColor: [S.cse, S.struct, S.budgetIdx, S.obj] } }));
  }
  if (sel) {
    L.push(new deck.ScatterplotLayer({ id: 'sel', data: [sel], getPosition: function (d) { return [d.lon, d.lat]; }, getRadius: 11, radiusUnits: 'pixels', filled: false, stroked: true, getLineColor: dark ? [255, 255, 255, 255] : [10, 30, 30, 255], lineWidthMinPixels: 3, pickable: false }));
  }
  if (site && siteFor === S.sel) {
    L.push(new deck.PolygonLayer({ id: 'bld', data: site.buildings, getPolygon: function (d) { return d.ring; }, extruded: true, getElevation: function (d) { return d.h; }, getFillColor: function (d) { return d.main ? (dark ? [196, 214, 222, 255] : [88, 122, 132, 255]) : (dark ? [92, 108, 116, 255] : [196, 204, 204, 255]); }, getLineColor: dark ? [20, 30, 34, 255] : [255, 255, 255, 255], lineWidthMinPixels: 0.5, material: { ambient: 0.55, diffuse: 0.6, shininess: 20 }, pickable: false }));
    L.push(new deck.SolidPolygonLayer({ id: 'park', data: site.parking, getPolygon: function (d) { return d; }, getFillColor: dark ? [60, 72, 78, 255] : [176, 184, 186, 255], pickable: false }));
    L.push(new deck.SolidPolygonLayer({ id: 'shadow', data: site.shadow, getPolygon: function (d) { return d; }, getFillColor: [0, 0, 0, dark ? 120 : 70], pickable: false }));
    L.push(new deck.SolidPolygonLayer({ id: 'posts', data: site.posts, getPolygon: function (d) { return d; }, extruded: true, getElevation: 4.2, getFillColor: dark ? [150, 160, 166, 255] : [110, 120, 126, 255], pickable: false }));
    L.push(new deck.SolidPolygonLayer({ id: 'canopy', data: site.canopy, getPolygon: function (d) { return d; }, getFillColor: [255, 194, 71, 245], getLineColor: [120, 80, 0, 255], pickable: false }));
    if (site.label) L.push(new deck.TextLayer({ id: 'canopy-label', data: [site.label], getPosition: function (d) { return d.p; }, getText: function (d) { return d.t; }, getSize: 13, sizeUnits: 'pixels', getColor: dark ? [255, 214, 120, 255] : [120, 70, 0, 255], background: true, getBackgroundColor: dark ? [10, 20, 22, 230] : [255, 255, 255, 235], backgroundPadding: [6, 3], fontFamily: 'Hanken Grotesk, system-ui, sans-serif', fontWeight: 600, getPixelOffset: [0, -34], billboard: true, pickable: false }));
    L.push(new deck.PathLayer({ id: 'canopy-edge', data: site.canopy, getPath: function (d) { return d; }, getColor: [140, 90, 0, 255], getWidth: 0.35, widthUnits: 'meters', pickable: false }));
  }
  return L;
}
function render() { if (overlay) overlay.setProps({ layers: layers() }); }

/* ---------- site geometry (buildings + canopy) ---------- */
function mperdeg(lat) { return [111320 * Math.cos(lat * Math.PI / 180), 110540]; }
function buildSite(h) {
  var m = mperdeg(h.lat), mx = m[0], my = m[1];
  var dist = function (c) { var dx = (c[0] - h.lon) * mx, dy = (c[1] - h.lat) * my; return Math.sqrt(dx * dx + dy * dy); };
  var out = { buildings: [], parking: [], canopy: [], shadow: [], posts: [] };
  var near = (D.buildings || []).filter(function (b) { return dist(b.c) < 650; });
  var mainB = null, mainD = 1e9;
  near.forEach(function (b) { var d = dist(b.c); if (b.a > 500 && d < 180) { var score = d - Math.sqrt(b.a) * 1.5; if (score < mainD) { mainD = score; mainB = b; } } });
  near.forEach(function (b) {
    var d = dist(b.c), hh = b.a > 2500 ? 20 : b.a > 800 ? 13 : b.a > 250 ? 8 : 5;
    out.buildings.push({ ring: b.ring, h: hh, main: d < 140 && b.a > 900 || b === mainB });
  });
  var kwp = h.fin.base.kwp || 0, needA = kwp * 5.5;
  var real = (D.parking || []).filter(function (p) { return dist(p.c) < 320 && p.a > 40; }).sort(function (a, b) { return dist(a.c) - dist(b.c); });
  var got = 0;
  for (var i = 0; i < real.length && got < needA; i++) {
    var r = real[i], z = r.ring.map(function (p) { return [p[0], p[1], 4.5]; });
    out.canopy.push(z); out.shadow.push(r.ring.map(function (p) { return [p[0] + 3 / mx, p[1] - 3 / my, 0.2]; }));
    out.parking.push(r.ring.map(function (p) { return [p[0], p[1], 0.1]; }));
    got += r.a;
  }
  out.realParking = got > 0; out.realArea = got; out.needArea = needA;
  var rem = needA - got;
  if (rem > 30) {
    // illustrative rows next to the main building, aligned to its long axis
    var cx = h.lon, cy = h.lat, ang = 0, depth = 30;
    if (mainB) {
      cx = mainB.c[0]; cy = mainB.c[1]; depth = Math.sqrt(mainB.a);
      var best = 0, ring = mainB.ring;
      for (var k = 0; k < ring.length - 1; k++) {
        var dx = (ring[k + 1][0] - ring[k][0]) * mx, dy = (ring[k + 1][1] - ring[k][1]) * my, l = Math.hypot(dx, dy);
        if (l > best) { best = l; ang = Math.atan2(dy, dx); }
      }
    }
    var ux = Math.cos(ang), uy = Math.sin(ang), px = -uy, py = ux;
    if (py > 0) { px = -px; py = -py; } // push to the south side
    var Lr = Math.min(70, Math.max(18, Math.sqrt(rem * 2.2))), W = 5.2, gap = 1.6;
    var rows = Math.max(1, Math.ceil(rem / (Lr * W))), blockH = rows * (W + gap);
    var off = depth / 2 + 16 + blockH / 2;
    var ox = cx * mx + px * off, oy = cy * my + py * off;
    for (var j = 0; j < rows; j++) {
      var t = (j - (rows - 1) / 2) * (W + gap);
      var ccx = ox + px * t, ccy = oy + py * t, hl = Lr / 2, hw = W / 2;
      var pts = [[-hl, -hw], [hl, -hw], [hl, hw], [-hl, hw]].map(function (q) { return [(ccx + ux * q[0] + px * q[1]) / mx, (ccy + uy * q[0] + py * q[1]) / my]; });
      out.canopy.push(pts.map(function (p) { return [p[0], p[1], 4.5]; }));
      out.shadow.push(pts.map(function (p) { return [p[0] + 3 / mx, p[1] - 3 / my, 0.2]; }));
      out.parking.push(pts.map(function (p) { return [p[0], p[1], 0.1]; }));
      [[-hl + 1, 0], [0, 0], [hl - 1, 0]].forEach(function (q) {
        var qx = ccx + ux * q[0], qy = ccy + uy * q[0], s = 0.35;
        out.posts.push([[-s, -s], [s, -s], [s, s], [-s, s]].map(function (d) { return [(qx + d[0]) / mx, (qy + d[1]) / my]; }));
      });
    }
    out.illustrative = true;
  }
  if (out.canopy.length) {
    var sx = 0, sy = 0, cn = 0; out.canopy.forEach(function (r) { r.forEach(function (q) { sx += q[0]; sy += q[1]; cn++; }); });
    out.label = { p: [sx / cn, sy / cn, 6], t: 'Solar canopy, ' + n0(kwp) + ' kWp' + (out.illustrative ? ' (illustrative)' : '') };
  }
  return out;
}

/* ---------- selection / camera ---------- */
function mapPad() {
  if (isDesk()) {
    var l = $('dock').offsetWidth + 34, r = S.sel != null ? $('card').offsetWidth + 34 : 20;
    return { top: 20, bottom: 20, left: S.sel != null ? l : l, right: r };
  }
  var st = S.sel != null ? $('card').getAttribute('data-state') : $('dock').getAttribute('data-state');
  var f = st === 'peek' ? 0.12 : st === 'full' ? 0.4 : 0.52;
  return { top: 20, bottom: Math.round(($('stage').clientHeight) * f), left: 10, right: 10 };
}
function select(cid) {
  var h = HBY[cid]; if (!h) return;
  S.sel = cid; hideTip();
  document.body.classList.add('has-card');
  $('card').hidden = false; $('card').setAttribute('data-state', isDesk() ? 'half' : 'half');
  renderCard(); $('card-body').scrollTop = 0;
  try { history.replaceState(null, '', '#h=' + cid); } catch (e) {}
  site = null; siteFor = null; render();
  map.flyTo({ center: [h.lon, h.lat], zoom: 17, pitch: 58, bearing: -22, padding: mapPad(), duration: 1600, essential: true });
  var go = function () { if (S.sel !== cid) return; site = buildSite(h); siteFor = cid; render(); renderCard(true);
    if (site.label) { var mid = [(h.lon + site.label.p[0]) / 2, (h.lat + site.label.p[1]) / 2]; map.easeTo({ center: mid, zoom: 17, pitch: 58, bearing: -22, padding: mapPad(), duration: 900 }); } };
  if (D.buildings !== undefined && bigP) bigP.then(go); else loadBig().then(go);
}
function deselect() {
  S.sel = null; site = null; siteFor = null;
  document.body.classList.remove('has-card'); $('card').hidden = true;
  try { history.replaceState(null, '', location.pathname); } catch (e) {}
  render();
  overview(true);
}
function overview(animate) {
  var o = { center: [31.3, 30.03], zoom: isDesk() ? 9.3 : 8.5, pitch: 0, bearing: 0, padding: mapPad() };
  if (animate) { o.duration = 1200; map.flyTo(o); } else map.jumpTo(o);
}

/* ---------- card ---------- */
function bar(v, max, col) { return '<i style="width:' + Math.max(1, Math.min(100, v / max * 100)).toFixed(1) + '%;background:' + col + '"></i>'; }
function renderCard(sitePatched) {
  var h = HBY[S.sel]; if (!h) return;
  var f = h.fin[S.cse], pf = portfolio(), yr = pf && pf.yr[h.cid];
  var mxk = Math.max(h.kwh_2035, 1);
  var pubShare = h.kwh_2030 ? h.kwh_pub_2030 / h.kwh_2030 : 0;
  var anyPos = ['s1', 's2', 's3'].some(function (s) { return f[s].npv > 0; });
  var allNeg = !anyPos;
  var caseTxt = CASES.filter(function (c) { return c.id === S.cse; })[0];
  var flags = [];
  var A0 = D.meta.assumptions, FL = { gba_height: 'floors from a GlobalBuildingAtlas building height of ' + n1(h.height_m) + ' m at an assumed ' + A0.storey_h + ' m per storey', overture_floors: 'floors from Overture Maps', 'default': 'no height data, ' + A0.floors + ' floors assumed' };
  flags.push('<span class="chip warn" title="Beds are estimated, not taken from a hospital register: building footprint x floors / ' + A0.gfa_per_bed + ' m2 per bed (assumed ratio); ' + (FL[h.floors_src] || '') + '.">Beds estimated</span>');
  var SPSRC = { satellite: n0(h.parking_sat_m2) + ' m2 measured on satellite imagery', osm: n0(h.parking_osm_m2) + ' m2 mapped in OSM', assumed: 'assumed: ' + A0.bays_per_bed + ' per estimated bed, no parking mapped' };
  if (h.spaces_src === 'assumed') flags.push('<span class="chip warn" title="No parking is mapped or measured for this site, so the number of bays and the canopy size are assumptions.">Parking assumed</span>');
  var hasFlow = h.ff_speed != null && h.ff_speed > 0;
  var be0 = D.meta.breakeven_kwh_day;
  flags.push('<span class="chip">' + (h.src === 'OSM' ? 'Mapped in OSM' : 'Added from Overture') + '</span>');
  if (yr) flags.push('<span class="chip in">In ' + pf.budget + ' M plan, build ' + yr + '</span>');
  var illus = site && siteFor === h.cid ? (site.illustrative ? 'Canopy shown on the map is illustrative: ' + (site.realParking ? 'part on mapped parking, part' : '') + ' drawn as rows beside the main building, sized from ' + n0(f.kwp) + ' kWp (about 5.5 m2 per kWp). Building heights are assumed.' : 'Canopy shown on mapped OSM parking. Building heights are assumed.') : (D.buildings === null ? 'Building footprints could not be loaded.' : 'Loading building footprints...');
  var fin = ['s1', 's2', 's3'].map(function (s) { return f[s]; });
  var html = '' +
    '<div class="card-head"><button class="x" id="card-x" aria-label="Close hospital card">×</button>' +
    '<h2 dir="auto">' + esc(h.name) + '</h2>' + (h.name_ar && h.name_ar !== h.name ? '<div class="ar" lang="ar" dir="rtl">' + esc(h.name_ar) + '</div>' : '') +
    '<div class="chips">' + flags.join('') + '</div></div>' +
    '<div class="sec"><h3>The site</h3><div class="grid2">' +
    fact('Beds (estimated)', n0(h.beds_est), 'from ' + n0(h.footprint_m2) + ' m2 footprint x ' + n1(h.floors) + ' floors' + (h.floors_src === 'default' ? ' (assumed)' : '')) +
    fact('Vehicles per day', n0(h.veh_day), n0(h.veh_day_pat) + ' patients and visitors, ' + n0(h.veh_day_staff) + ' staff') +
    fact('Average stay', n1(h.dwell_h) + ' h', 'time cars are parked') +
    fact('Parking spaces' + (h.spaces_src === 'assumed' ? ' (assumed)' : ''), n0(h.spaces_est), SPSRC[h.spaces_src] || 'n/a') +
    '</div></div>' +
    '<div class="sec"><h3>Charging demand, kWh per day</h3>' +
    '<div class="dem"><span>2026</span><div class="b">' + bar(h.kwh_2026, mxk, 'var(--accent)') + '</div><span class="v">' + n0(h.kwh_2026) + '</span></div>' +
    '<div class="dem"><span>2030</span><div class="b"><i style="width:' + (h.kwh_vis_2030 / mxk * 100).toFixed(1) + '%;background:var(--solar)"></i><i style="width:' + (h.kwh_pub_2030 / mxk * 100).toFixed(1) + '%;background:var(--accent)"></i></div><span class="v">' + n0(h.kwh_2030) + '</span></div>' +
    '<div class="dem"><span>2035</span><div class="b">' + bar(h.kwh_2035, mxk, 'var(--accent)') + '</div><span class="v">' + n0(h.kwh_2035) + '</span></div>' +
    '<div class="key"><span><i style="background:var(--solar)"></i>Hospital visitors and staff, 2030: ' + n0(h.kwh_vis_2030) + '</span><span><i style="background:var(--accent)"></i>Catchment public, 2030: ' + n0(h.kwh_pub_2030) + ' (' + Math.round(pubShare * 100) + '%)</span></div>' +
    '<p class="fine">Demand is modelled, not measured. Break-even needs roughly ' + n0(be0['chargers_only|op14']) + ' kWh/day for chargers alone, about ' + n0(be0['with_canopy_100kwp|op14']) + ' with a 100 kWp canopy.</p></div>' +
    '<div class="sec"><h3>Solar and chargers</h3><div class="grid2">' +
    fact('Canopy size', n0(f.kwp) + ' kWp', 'half of the ' + (h.spaces_src === 'assumed' ? 'assumed' : h.spaces_src === 'osm' ? 'mapped' : 'measured') + ' bays x 2.2 kWp') +
    fact('Yield', n0(h.pv_kwh_kwp) + ' kWh/kWp/yr', n0(f.kwp * h.pv_kwh_kwp / 1000) + ' MWh per year') +
    fact('Chargers by 2030', h.q2030.n_ac + ' AC + ' + h.q2030.n_dc + ' DC', 'busy ' + pct(h.q2030.util) + ' of the time') +
    fact('Chargers by 2035', h.q2035.n_ac + ' AC + ' + h.q2035.n_dc + ' DC', 'busy ' + pct(h.q2035.util) + ' of the time') +
    '</div><p class="fine">Charger counts come from a queueing model (Erlang-C) that keeps waits short. The financial model builds ' + f.n_ac + ' AC + ' + f.n_dc + ' DC in this scenario and sells ' + n0(f.kwh_y5) + ' kWh/day by year 5.</p></div>' +
    '<div class="sec"><h3>Around the site</h3><div class="grid2">' +
    fact('Chargers within 1 km', n0(h.ev_chargers_1km), 'existing') +
    fact('Chargers within 3 km', n0(h.ev_chargers_3km), n0(h.ev_kw_3km) + ' kW installed') +
    fact('Nearest substation', n0(h.d_substation_m) + ' m', h.d_substation_m > 1500 ? 'long grid connection' : 'straight-line distance') +
    fact('People within 3 km', n0(h.pop_3km), 'WorldPop 2020; road: ' + esc(h.road_class || 'n/a')) +
    fact('Free-flow speed', hasFlow ? n0(h.ff_speed) + ' km/h' : 'n/a', hasFlow ? 'TomTom ' + esc(h.frc || 'road class n/a') + ', speed at query time ' + (h.cur_speed != null ? n0(h.cur_speed) + ' km/h' : 'n/a') : 'no TomTom traffic data at this site') +
    fact('TomTom chargers within 2 km', h.tt_ev_2km == null ? 'n/a' : n0(h.tt_ev_2km), h.tt_parking_300m == null ? 'parking POIs within 300 m: n/a' : n0(h.tt_parking_300m) + ' parking POIs within 300 m') +
    '</div></div>' +
    '<div class="sec"><h3>Does it pay?</h3>' +
    '<div class="seg" role="radiogroup" aria-label="Scenario" id="card-case">' + CASES.map(function (c) { return '<button role="radio" aria-checked="' + (c.id === S.cse) + '" data-case="' + c.id + '">' + c.name + '<small>' + c.sub + '</small></button>'; }).join('') + '</div>' +
    '<table class="fin" style="margin-top:10px"><thead><tr><th></th>' + STRUCTS.map(function (s) { return '<th title="' + esc(D.meta.structures[s.id]) + '">' + s.name + '<br>' + s.sub.split(' ')[0] + '</th>'; }).join('') + '</tr></thead><tbody>' +
    '<tr><td>NPV, 12 years</td>' + fin.map(function (x) { return '<td class="n ' + cls(x.npv) + '">' + usd(x.npv, true) + '</td>'; }).join('') + '</tr>' +
    '<tr><td>Payback</td>' + fin.map(function (x) { return '<td>' + (x.payback == null ? 'never' : n1(x.payback) + ' y') + '</td>'; }).join('') + '</tr>' +
    '<tr><td>IRR</td>' + fin.map(function (x) { return '<td class="' + (x.irr != null && x.irr < 0.14 ? 'cellneg' : 'cellpos') + '">' + pct(x.irr) + '</td>'; }).join('') + '</tr>' +
    '<tr><td>Capex</td><td colspan="3" style="text-align:right">' + usd(f.capex) + ' (chargers ' + usd(f.capex_chg) + ', canopy ' + usd(f.capex_pv) + ')</td></tr>' +
    '</tbody></table>' +
    '<p class="fine">S2 NPV is joint operator and host. Host side alone: ' + usd(f.s2h.npv, true) + ', payback ' + (f.s2h.payback == null ? 'never' : n1(f.s2h.payback) + ' y') + ', IRR ' + pct(f.s2h.irr) + (f.first_viable_year_s2 ? '. First viable start year (S2): ' + f.first_viable_year_s2 + '.' : '. No start year to 2034 makes S2 viable.') + '</p>' +
    (allNeg ? '<div class="verdict-line"><b>Loses money under all three structures</b> in the ' + caseTxt.name.toLowerCase() + (caseTxt.sub === 'base inputs' ? '' : ' (' + caseTxt.sub + ')') + ' scenario. Operator hurdle is 14%, host hurdle 10%.</div>' :
      '<div class="verdict-line ok"><b>Positive only under ' + ['s1', 's2', 's3'].filter(function (s) { return f[s].npv > 0; }).map(function (s) { return s.toUpperCase(); }).join(' and ') + '</b> and only because this scenario assumes ' + (S.cse === 'upside' ? 'faster EV growth and slower station build-out' : 'faster EV growth, slower station build-out and capex 30% lower') + '.</div>') +
    '</div>' +
    '<div class="sec"><p class="fine">' + illus + '</p><button class="cta" id="card-back">Back to the whole city</button></div>';
  var body = $('card-body'), top = body.scrollTop;
  body.innerHTML = html; if (sitePatched) body.scrollTop = top;
  $('card-x').onclick = deselect; $('card-back').onclick = deselect;
}
function fact(l, v, s) { return '<div class="fact"><span>' + l + '</span><b>' + v + '</b>' + (s ? '<br><small>' + s + '</small>' : '') + '</div>'; }

/* ---------- dock ---------- */
function posCount() { var c = 0; H.forEach(function (h) { if (h.fin[S.cse][S.struct].npv > 0) c++; }); return c; }
function renderBanner() {
  var pos = posCount(), best = Math.max.apply(null, H.map(function (h) { return h.fin[S.cse][S.struct].npv; }));
  var sc = csvg(S.cse), st = STRUCTS.filter(function (x) { return x.id === S.struct; })[0], b = $('banner');
  if (!pos) { b.className = 'banner'; b.innerHTML = '<b>No site pays.</b> In the ' + sc.name.toLowerCase() + (sc.sub === 'base inputs' ? '' : ' (' + sc.sub + ')') + ' scenario with ' + st.name + ' (' + st.sub.toLowerCase() + '), none of ' + H.length + ' hospitals earns a positive 12-year NPV. The best one still loses ' + usd(-best).replace('−', '') + '.'; }
  else { b.className = 'banner mid'; b.innerHTML = '<b>' + pos + ' of ' + H.length + ' hospitals</b> turn positive here (best ' + usd(best, true) + ' each). That needs ' + (S.cse === 'upside' ? 'faster EV growth and slower station build-out' : 'faster EV growth, slower station build-out and 30% cheaper capex') + '. Base case: none.'; }
}
function renderControls() {
  $('seg-case').innerHTML = CASES.map(function (c) { return '<button role="radio" aria-checked="' + (c.id === S.cse) + '" data-case="' + c.id + '">' + c.name + '<small>' + c.sub + '</small></button>'; }).join('');
  $('seg-struct').innerHTML = STRUCTS.map(function (c) { return '<button role="radio" aria-checked="' + (c.id === S.struct) + '" data-struct="' + c.id + '">' + c.name + '<small>' + c.sub + '</small></button>'; }).join('');
  $('case-hint').textContent = D.meta.cases[S.cse];
  $('struct-hint').textContent = D.meta.structures[S.struct];
  $('seg-obj').innerHTML = [['v', 'Best NPV'], ['cov', 'Most coverage']].map(function (o) { return '<button role="radio" aria-checked="' + (S.obj === o[0]) + '" data-obj="' + o[0] + '">' + o[1] + '</button>'; }).join('');
  renderBanner(); renderLegend();
}
function renderLegend() {
  var R = RAMPS[S.theme], g = function (c) { return 'rgb(' + c.join(',') + ')'; };
  var maxv = curMax, sizes = [0.1, 0.4, 1].map(function (f) { return { d: 2 * (3 + 12 * Math.sqrt(f)), v: maxv * f }; });
  $('legend').innerHTML = 'Colour is 12-year NPV for the chosen scenario and owner' +
    '<div class="bar" style="background:linear-gradient(90deg,' + g(mix(R.neutral, R.loss, 1)) + ',' + g(R.neutral) + ',' + g(mix(R.neutral, R.gain, 1)) + ')"></div>' +
    '<div class="ends"><span>' + usd(-curScale) + ' or worse</span><span>0</span><span>' + usd(curScale, true) + ' or better</span></div>' +
    '<div class="sizes"><span>Size: ' + METRICS[S.metric] + '</span>' + sizes.map(function (s) { return '<span style="text-align:center"><i style="width:' + s.d + 'px;height:' + s.d + 'px"></i><br>' + n0(s.v) + '</span>'; }).join('') + '</div>';
}
function renderPortfolio() {
  var pf = portfolio(), st = STRUCTS.filter(function (x) { return x.id === S.struct; })[0];
  var sum = $('pf-summary'), tl = $('pf-timeline'), bl = $('pf-baselines');
  $('budget-out').textContent = BUDGETS[S.budgetIdx] + ' M USD';
  $('rng-budget').setAttribute('aria-valuetext', BUDGETS[S.budgetIdx] + ' million US dollars');
  if (!pf) { sum.innerHTML = '<p class="note">Coverage-maximising portfolios were solved for 4 and 8 M USD only. Pick one of those budgets.</p>'; tl.innerHTML = ''; bl.innerHTML = ''; return; }
  var p = pf.p, empty = p.n === 0;
  sum.innerHTML = (empty ? '<div class="verdict-line"><b>The optimiser builds nothing.</b> Every site has negative NPV, so doing nothing is the best portfolio (NPV $0). Try Most coverage to see the price of a forced rollout.</div>' : '') +
    '<div class="kpis">' +
    '<div class="kpi"><span>Hubs</span><b>' + p.n + '</b><em>of ' + H.length + ' candidates</em></div>' +
    '<div class="kpi"><span>Capex</span><b>' + usd(p.capex) + '</b><em>of ' + pf.budget + ' M budget</em></div>' +
    '<div class="kpi"><span>NPV</span><b class="' + (p.npv < 0 ? 'neg' : p.npv > 0 ? 'pos' : '') + '">' + usd(p.npv, true) + '</b><em>' + st.name + ', 12 years</em></div>' +
    '<div class="kpi"><span>Optimality gap</span><b>' + (p.gap * 100).toFixed(2) + '%</b><em>' + (p.gap < 0.0005 ? 'solved to optimality' : 'within solver tolerance') + '</em></div>' +
    '</div>';
  // timeline
  var cnt = {}, cap = {}; YEARS.forEach(function (y) { cnt[y] = 0; cap[y] = 0; });
  p.sel.forEach(function (s) { cnt[s[1]] = (cnt[s[1]] || 0) + 1; cap[s[1]] = (cap[s[1]] || 0) + HBY[s[0]].fin[S.cse].capex * pf.scale; });
  var mc = Math.max.apply(null, YEARS.map(function (y) { return cap[y]; })) || 1;
  tl.innerHTML = empty ? '' : '<h3 class="h3">Rollout by year</h3><div class="tl" role="list">' + YEARS.map(function (y, i) {
    return '<span class="y">' + y + '</span><div class="b" role="listitem" aria-label="' + y + ': ' + cnt[y] + ' hubs, ' + usd(cap[y]) + '"><i style="width:' + (cap[y] / mc * 100).toFixed(1) + '%;background:' + YCOL[i] + '"></i></div><span class="c">' + (cnt[y] ? cnt[y] + ' hubs, ' + usd(cap[y]) : '') + '</span>';
  }).join('') + '</div><p class="note">Hubs built and capex per year. Capex is spread pro rata from each site\'s modelled capex.</p>';
  // baselines
  var base = D.portfolio[S.cse].baselines || {}, rows = [], m8 = D.portfolio[S.cse]['v_' + S.struct + '|8'];
  rows.push({ n: 'Optimiser', v: m8 ? m8.npv : 0, k: m8 ? m8.n : 0, me: true });
  [['by_demand_2030', 'Highest 2030 demand'], ['by_pop', 'Most people nearby'], ['by_beds', 'Biggest hospitals'], ['random', 'Random']].forEach(function (x) { var b = base['v_' + S.struct + '|' + x[0]]; if (b) rows.push({ n: x[1], v: b.npv, k: b.n }); });
  var mx = Math.max.apply(null, rows.map(function (r) { return Math.abs(r.v); })) || 1;
  bl.innerHTML = '<h3 class="h3">Against simple rules, at 8 M USD</h3><div class="bl">' + rows.map(function (r) {
    var w = Math.abs(r.v) / mx * 50, col = r.v < 0 ? 'var(--loss)' : 'var(--gain)';
    var st2 = r.v < 0 ? 'right:50%;width:' + w + '%' : 'left:50%;width:' + w + '%';
    return '<span class="' + (r.me ? 'me' : '') + '">' + r.n + '<br><small style="color:var(--mute)">' + r.k + ' hubs</small></span><div class="track"><u></u><i style="' + st2 + ';background:' + col + '"></i></div><span class="v ' + (r.me ? 'me' : '') + '">' + usd(r.v, true) + '</span>';
  }).join('') + '</div><p class="note">Same 8 M budget, ' + st.long + ', ' + csvg(S.cse).name.toLowerCase() + ' ' + (csvg(S.cse).sub === 'base inputs' ? 'scenario' : '(' + csvg(S.cse).sub + ')') + '. Picking sites by size or population loses money the optimiser avoids.</p>';
}

/* ---------- search ---------- */
function bindSearch() {
  var q = $('q'), ul = $('q-list'), idx = -1, items = [];
  function close() { ul.hidden = true; q.setAttribute('aria-expanded', 'false'); idx = -1; }
  function upd() {
    var s = q.value.trim().toLowerCase();
    if (!s) { close(); return; }
    items = H.filter(function (h) { return h.name.toLowerCase().indexOf(s) >= 0 || (h.name_ar || '').indexOf(q.value.trim()) >= 0; }).sort(function (a, b) { return b.kwh_2030 - a.kwh_2030; }).slice(0, 8);
    ul.innerHTML = items.length ? items.map(function (h, i) { return '<li role="option" id="qo' + i + '" data-cid="' + h.cid + '">' + '<span dir="auto">' + esc(h.name) + '</span><span class="ar" lang="ar">' + esc(h.name_ar || '') + '</span></li>'; }).join('') : '<li role="option" aria-disabled="true">No match</li>';
    ul.hidden = false; q.setAttribute('aria-expanded', 'true'); idx = -1;
  }
  function pick(i) { if (items[i]) { select(items[i].cid); q.value = ''; close(); q.blur(); } }
  q.addEventListener('input', upd);
  q.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (!items.length) return; idx = (idx + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; Array.prototype.forEach.call(ul.children, function (li, i) { li.setAttribute('aria-selected', i === idx); }); q.setAttribute('aria-activedescendant', 'qo' + idx); }
    else if (e.key === 'Enter') { pick(idx >= 0 ? idx : 0); } else if (e.key === 'Escape') { close(); }
  });
  ul.addEventListener('mousedown', function (e) { var li = e.target.closest('li'); if (li && li.dataset.cid) { e.preventDefault(); select(+li.dataset.cid); q.value = ''; close(); } });
  q.addEventListener('blur', function () { setTimeout(close, 120); });
}

/* ---------- state setters ---------- */
function refresh() {
  curScale = npvScale(); curMax = Math.max.apply(null, H.map(function (h) { return h[S.metric]; }));
  renderControls(); renderPortfolio(); if (S.sel != null) renderCard(true); render();
  if (S.view === 'verdict') renderVerdict();
}
function setCase(c) { S.cse = c; refresh(); }
function setStruct(s) { S.struct = s; refresh(); }
function setTheme(t, persist) {
  S.theme = t; document.documentElement.setAttribute('data-theme', t);
  $('theme').setAttribute('aria-label', t === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
  if (persist) { try { localStorage.setItem('hub-theme', t); } catch (e) {} }
  if (map && mapReady) map.setStyle(STYLES[t]);
  if (D.hospitals) refresh();
}
function setView(v) {
  S.view = v;
  $('v-map').setAttribute('aria-selected', v === 'map'); $('v-verdict').setAttribute('aria-selected', v === 'verdict');
  $('verdict').hidden = v !== 'verdict';
  $('dock').style.visibility = $('card').style.visibility = v === 'verdict' ? 'hidden' : '';
  if (v === 'verdict') renderVerdict(); else { $('verdict').scrollTop = 0; map.resize(); }
  render();
}
function setTab(t) {
  S.tab = t;
  ['explore', 'portfolio'].forEach(function (k) { $('t-' + k).setAttribute('aria-selected', k === t); $('pane-' + k).hidden = k !== t; });
  if ($('dock').getAttribute('data-state') === 'peek') $('dock').setAttribute('data-state', 'half');
  render();
}
function renderVerdict() { window.Verdict.render($('verdict-inner'), { meta: D.meta, sens: D.sensitivity, ue: D.unit_economics, H: H, S: S, setStruct: function (s) { setStruct(s); }, usd: usd }); }

/* ---------- sheets (mobile) ---------- */
function bindSheet(id, hid) {
  var el = $(id), order = ['peek', 'half', 'full'];
  function step(d) { var i = order.indexOf(el.getAttribute('data-state')); i = Math.max(0, Math.min(2, i + d)); el.setAttribute('data-state', order[i]); }
  var h = $(hid), y0 = null, moved = false;
  h.addEventListener('click', function () { if (moved) { moved = false; return; } var s = el.getAttribute('data-state'); el.setAttribute('data-state', s === 'full' ? 'half' : s === 'half' ? 'full' : 'half'); });
  h.addEventListener('keydown', function (e) { if (e.key === 'ArrowUp') step(1); if (e.key === 'ArrowDown') step(-1); });
  h.addEventListener('touchstart', function (e) { y0 = e.touches[0].clientY; moved = false; }, { passive: true });
  h.addEventListener('touchend', function (e) { if (y0 == null) return; var dy = e.changedTouches[0].clientY - y0; if (Math.abs(dy) > 36) { moved = true; step(dy < 0 ? 1 : -1); } y0 = null; });
}

/* ---------- boot ---------- */
function showError(err) {
  var e = $('error'), list = (err && err.failed) ? err.failed.map(function (x) { return '<code>data/' + esc(x.f) + '</code>'; }).join(', ') : '';
  $('loading').hidden = true; e.hidden = false;
  e.innerHTML = '<h2>The data did not load</h2><p>' + (list ? 'These files failed: ' + list + '. ' : '') + 'Check that you are serving the web folder over HTTP (for example <code>python3 -m http.server</code> from <code>web/</code>) and that the files exist.</p><button id="retry">Try again</button>';
  $('retry').onclick = function () { location.reload(); };
  console.error('Load failed', err);
}
function boot() {
  var stored = null; try { stored = localStorage.getItem('hub-theme'); } catch (e) {}
  S.theme = document.documentElement.getAttribute('data-theme') || 'dark';
  setTheme(S.theme, false);
  loadAll().then(function () {
    H = D.hospitals.features.map(function (f) { var p = f.properties; p.name = p.name || p.name_ar || 'Unnamed hospital (#' + p.cid + ')'; p.lon = f.geometry.coordinates[0]; p.lat = f.geometry.coordinates[1]; HBY[p.cid] = p; return p; });
    return initMap();
  }).then(function () {
    bindEvents(); bindSearch(); bindSheet('dock', 'dock-handle'); bindSheet('card', 'card-handle');
    $('dock').setAttribute('data-state', isDesk() ? 'half' : 'half');
    refresh(); overview(false);
    $('loading').hidden = true;
    loadBig();
    try {
      var q = new URLSearchParams(location.search);
      if (q.get('case') && D.hospitals.features[0].properties.fin[q.get('case')]) setCase(q.get('case'));
      if (/^s[123]$/.test(q.get('struct') || '')) setStruct(q.get('struct'));
      if (q.get('tab') === 'portfolio' || q.get('tab') === 'explore') setTab(q.get('tab'));
      if (q.get('view') === 'verdict' || q.get('view') === 'map') setView(q.get('view'));
    } catch (e) {}
    var m = /#h=(\d+)/.exec(location.hash); if (m && HBY[+m[1]]) select(+m[1]);
    if (D.optFailed && D.optFailed.length) console.warn('Optional layers missing:', D.optFailed);
    window.__app = { S: S, select: select, setCase: setCase, setStruct: setStruct, map: map, H: H, D: D };
  }).catch(showError);
}
function bindEvents() {
  document.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.dataset.case) setCase(b.dataset.case);
    else if (b.dataset.struct) setStruct(b.dataset.struct);
    else if (b.dataset.obj) { S.obj = b.dataset.obj; refresh(); }
    else if (b.dataset.tab) setTab(b.dataset.tab);
    else if (b.dataset.view) setView(b.dataset.view);
  });
  $('theme').onclick = function () { setTheme(S.theme === 'dark' ? 'light' : 'dark', true); };
  $('sel-metric').onchange = function (e) { S.metric = e.target.value; refresh(); };
  $('lay-chargers').onchange = function (e) { S.chargers = e.target.checked; render(); };
  $('lay-subs').onchange = function (e) { S.subs = e.target.checked; render(); };
  $('rng-budget').oninput = function (e) { S.budgetIdx = +e.target.value; refresh(); };
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && S.sel != null && document.activeElement.id !== 'q') deselect(); });
  window.addEventListener('resize', function () { if (map) map.resize(); });
}
boot();
})();
