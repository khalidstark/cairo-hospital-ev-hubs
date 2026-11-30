/* Verdict view: headline counts, what must be true, tornado, unit economics. Inline SVG, no libraries. */
(function () {
'use strict';
var ymode = 'npv';   // 'npv' | 'payback'
var NS = 'http://www.w3.org/2000/svg';
var STR = { s1: 'S1 Operator owns', s2: 'S2 Host funds canopy', s3: 'S3 Hospital owns' };
var CASELBL = { base: 'Base', upside: 'Upside', upside_cheap: 'Upside, capex -30%' };

function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function k(v, plus) { var a = Math.abs(v), s = v < 0 ? '−' : (plus && v > 0 ? '+' : ''); return s + '$' + (a >= 1e6 ? (a / 1e6).toFixed(1) + 'M' : a >= 1e3 ? Math.round(a / 1e3) + 'k' : Math.round(a)); }
function pctile(arr, p) { var a = arr.slice().sort(function (x, y) { return x - y; }); return a[Math.min(a.length - 1, Math.floor(p * a.length))]; }

function tornado(ctx, st) {
  var rows = ctx.sens.tornado.map(function (t) { return { l: t.label, lo: t.lo[st], hi: t.hi[st] }; });
  rows.sort(function (a, b) { return Math.max(Math.abs(b.lo), Math.abs(b.hi)) - Math.max(Math.abs(a.lo), Math.abs(a.hi)); });
  var W = 440, padL = 12, padR = 12, rowH = 44, top = 30, H = top + rows.length * rowH + 40;
  var mx = Math.max.apply(null, rows.map(function (r) { return Math.max(Math.abs(r.lo), Math.abs(r.hi)); })) || 1;
  var cx = W / 2, half = (W - padL - padR) / 2 - 34, sc = half / mx;
  var o = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-labelledby="tor-t tor-d" style="max-width:680px;margin:0 auto"><title id="tor-t">Tornado chart of NPV sensitivity</title><desc id="tor-d">Change in mean 12-year NPV of the 50 highest-demand hospitals under ' + STR[st] + ', for each assumption moved from its first to its second stated value. Negative changes point left, positive right.</desc>';
  o += '<text x="' + (cx - 8) + '" y="14" text-anchor="end" class="t-ink" font-size="11">Worse for NPV</text><text x="' + (cx + 8) + '" y="14" font-size="11" class="t-ink">Better</text>';
  rows.forEach(function (r, i) {
    var y = top + i * rowH;
    o += '<line x1="' + cx + '" x2="' + cx + '" y1="' + (y + 15) + '" y2="' + (y + 40) + '" stroke="var(--mute)" stroke-width="1"/>';
    o += '<text x="' + padL + '" y="' + (y + 11) + '" font-size="11.5" class="t-ink">' + esc(r.l) + '</text>';
    [['lo', r.lo], ['hi', r.hi]].forEach(function (p, j) {
      var v = p[1], by = y + 17 + j * 11, w = Math.abs(v) * sc;
      if (Math.abs(v) < 1) { if (j === 0 && Math.abs(r.hi) < 1) o += '<text x="' + (cx + 8) + '" y="' + (y + 31) + '" font-size="10">no effect under this structure</text>'; return; }
      var x = v < 0 ? cx - w : cx;
      o += '<rect x="' + x.toFixed(1) + '" y="' + by + '" width="' + Math.max(1.5, w).toFixed(1) + '" height="9" rx="1.5" fill="' + (v < 0 ? 'var(--loss)' : 'var(--gain)') + '"' + (j ? ' fill-opacity=".72"' : '') + '/>';
      o += '<text x="' + (v < 0 ? x - 4 : x + w + 4) + '" y="' + (by + 8) + '" text-anchor="' + (v < 0 ? 'end' : 'start') + '" font-size="9.5">' + k(v, true) + '</text>';
    });
  });
  o += '<text x="' + padL + '" y="' + (H - 18) + '" font-size="10.5">0 is the base mean NPV of ' + k(ctx.sens.base[st]) + ' per hub (top 50 by demand).</text><text x="' + padL + '" y="' + (H - 5) + '" font-size="10.5">Solid bar: first value named. Lighter bar: second value.</text></svg>';
  return o;
}

function unitChart(ctx) {
  var rows = ctx.ue.rows, W = 440, Hh = 340, L = 46, R = 14, T = 16, B = 96, pw = W - L - R, ph = Hh - T - B;
  var x0 = 40, x1 = 2200, lx = function (v) { return L + (Math.log(v) - Math.log(x0)) / (Math.log(x1) - Math.log(x0)) * pw; };
  var key = ymode === 'npv' ? function (r, s) { return r[s].npv; } : function (r, s) { return r[s].payback; };
  var vals = [];
  rows.forEach(function (r) { ['chargers_only', 'with_canopy_100kwp'].forEach(function (s) { var v = key(r, s); if (v != null) vals.push(v); }); });
  var ymin = ymode === 'npv' ? -120000 : 0, ymax = ymode === 'npv' ? 100000 : 45;
  var ly = function (v) { return T + (1 - (v - ymin) / (ymax - ymin)) * ph; };
  var o = '<svg viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-labelledby="ue-t ue-d" style="max-width:680px;margin:0 auto"><title id="ue-t">Break-even chart</title><desc id="ue-d">Twelve-year ' + (ymode === 'npv' ? 'NPV' : 'payback') + ' of one hub against energy sold per day, chargers only versus chargers with a 100 kWp canopy. Chargers alone break even near ' + ctx.ue.breakeven['chargers_only|op14'] + ' kWh a day; with the canopy, near ' + ctx.ue.breakeven['with_canopy_100kwp|op14'] + '. The median modelled hospital sells about ' + ctx.meta.headline.median_kwh_2035 + ' kWh a day in 2035.</desc>';
  // grid
  var yt = ymode === 'npv' ? [-100000, -50000, 0, 50000, 100000] : [0, 10, 20, 30, 40];
  yt.forEach(function (v) { o += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + ly(v) + '" y2="' + ly(v) + '" stroke="var(--line)" stroke-width="' + (v === 0 && ymode === 'npv' ? 1.6 : .7) + '"' + (v === 0 && ymode === 'npv' ? ' stroke="var(--ink)"' : '') + '/><text x="' + (L - 5) + '" y="' + (ly(v) + 3.5) + '" text-anchor="end" font-size="10">' + (ymode === 'npv' ? k(v) : v + ' y') + '</text>'; });
  if (ymode === 'npv') o += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + ly(0) + '" y2="' + ly(0) + '" stroke="var(--ink)" stroke-width="1.4"/>';
  if (ymode === 'payback') o += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + ly(12) + '" y2="' + ly(12) + '" stroke="var(--solar)" stroke-dasharray="4 3" stroke-width="1.3"/><text x="' + (W - R) + '" y="' + (ly(12) - 4) + '" text-anchor="end" font-size="10" fill="var(--solar)" style="fill:var(--solar)">12-year project life</text>';
  var xt = [50, 100, 200, 500, 1000, 2000];
  xt.forEach(function (v) { o += '<line x1="' + lx(v) + '" x2="' + lx(v) + '" y1="' + T + '" y2="' + (T + ph) + '" stroke="var(--line)" stroke-width=".5"/><text x="' + lx(v) + '" y="' + (T + ph + 13) + '" text-anchor="middle" font-size="10">' + v + '</text>'; });
  o += '<text x="' + (L + pw / 2) + '" y="' + (T + ph + 27) + '" text-anchor="middle" font-size="10.5" class="t-ink">kWh sold per day at one hub</text>';
  // series
  var series = [['chargers_only', 'Chargers only', 'var(--chg)', ''], ['with_canopy_100kwp', 'Chargers and 100 kWp canopy', 'var(--solar)', '5 3']];
  series.forEach(function (s) {
    var d = '', pen = false;
    rows.forEach(function (r) { var v = key(r, s[0]); if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + lx(r.kwh_day).toFixed(1) + ',' + ly(v).toFixed(1); pen = true; });
    o += '<path d="' + d + '" fill="none" stroke="' + s[2] + '" stroke-width="2.6"' + (s[3] ? ' stroke-dasharray="' + s[3] + '"' : '') + '/>';
    rows.forEach(function (r) { var v = key(r, s[0]); if (v != null) o += '<circle cx="' + lx(r.kwh_day).toFixed(1) + '" cy="' + ly(v).toFixed(1) + '" r="3" fill="' + s[2] + '"/>'; });
  });
  // break-even markers
  if (ymode === 'npv') {
    var be = ctx.ue.breakeven;
    [[be['chargers_only|op14'], 'var(--chg)', 'chargers ' + be['chargers_only|op14']], [be['with_canopy_100kwp|op14'], 'var(--solar)', 'canopy ' + be['with_canopy_100kwp|op14']]].forEach(function (b, i) {
      o += '<line x1="' + lx(b[0]) + '" x2="' + lx(b[0]) + '" y1="' + T + '" y2="' + (T + ph) + '" stroke="' + b[1] + '" stroke-width="1" stroke-dasharray="2 3"/><text x="' + (lx(b[0]) - 3) + '" y="' + (T + 24 + i * 12) + '" text-anchor="end" font-size="10" class="t-ink">' + b[2] + ' kWh/day</text>';
    });
  }
  // demand distribution strip
  var d35 = ctx.H.map(function (h) { return h.kwh_2035; }), d30 = ctx.H.map(function (h) { return h.kwh_2030; });
  var nb = 22, bins = []; for (var i = 0; i < nb; i++) bins.push(0);
  var la = Math.log(x0), lb = Math.log(x1);
  d35.forEach(function (v) { var b = Math.min(nb - 1, Math.max(0, Math.floor((Math.log(Math.max(v, x0)) - la) / (lb - la) * nb))); bins[b]++; });
  var mb = Math.max.apply(null, bins), base = Hh - 24, hh = 44;
  for (var j = 0; j < nb; j++) {
    var xa = L + j / nb * pw, xb = L + (j + 1) / nb * pw, bh = bins[j] / mb * hh;
    o += '<rect x="' + (xa + 0.8).toFixed(1) + '" y="' + (base - bh).toFixed(1) + '" width="' + (xb - xa - 1.6).toFixed(1) + '" height="' + bh.toFixed(1) + '" fill="var(--accent)" opacity=".85"/>';
  }
  var med = pctile(d35, .5), p90 = pctile(d35, .9), mxv = Math.max.apply(null, d35), med30 = pctile(d30, .5);
  o += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + base + '" y2="' + base + '" stroke="var(--ink)" stroke-width=".8"/>';
  o += '<line x1="' + lx(med) + '" x2="' + lx(med) + '" y1="' + (base - hh - 6) + '" y2="' + base + '" stroke="var(--ink)" stroke-width="1.5"/>';
  o += '<text x="' + (lx(med) + 4) + '" y="' + (base - hh + 4) + '" font-size="10" class="t-ink">median hospital, 2035: ' + Math.round(med) + '</text>';
  o += '<text x="' + L + '" y="' + (Hh - 8) + '" font-size="10">Modelled hospitals in 2035 (' + ctx.H.length + '). Median in 2030: ' + Math.round(med30) + '. 90th percentile in 2035: ' + Math.round(p90) + '. Highest: ' + Math.round(mxv) + '.</text>';
  o += '</svg>';
  return o;
}

function render(el, ctx) {
  var S = ctx.S, st = S.struct, H = ctx.H, meta = ctx.meta, sens = ctx.sens;
  var counts = ['base', 'upside', 'upside_cheap'].map(function (c) {
    var per = ['s1', 's2', 's3'].map(function (s) { return H.filter(function (h) { return h.fin[c][s].npv > 0; }).length; });
    return { c: c, per: per };
  });
  var be = sens.breakeven[st];
  var html = '<div class="v-hero"><div><h2>' + (meta.headline.pos_any.base === 0 ? 'On the base-case inputs, no hospital EV hub pays for itself.' : 'On the base-case inputs, ' + meta.headline.pos_any.base + ' of ' + H.length + ' hospital EV hubs pay for themselves.') + '</h2></div>' +
    '<div class="v-count" aria-label="Hospitals with positive 12-year NPV, by scenario">' + counts.map(function (c) {
      return '<div><em>' + CASELBL[c.c] + '</em><b class="' + (c.per[['s1', 's2', 's3'].indexOf(st)] ? 'pos' : 'neg') + '">' + c.per[['s1', 's2', 's3'].indexOf(st)] + '</b><span>of ' + H.length + ' have positive NPV under ' + st.toUpperCase() + '<br>S1 ' + c.per[0] + ', S2 ' + c.per[1] + ', S3 ' + c.per[2] + '</span></div>';
    }).join('') + '</div></div>';
  html += '<ol class="bul" aria-label="Verdict">' + meta.verdict.map(function (v) { return '<li>' + esc(v) + '</li>'; }).join('') + '</ol>';

  html += '<div class="v-ctrl v-sec"><div class="seg" role="radiogroup" aria-label="Ownership structure">' + ['s1', 's2', 's3'].map(function (s) { return '<button role="radio" aria-checked="' + (s === st) + '" data-vstruct="' + s + '">' + s.toUpperCase() + '<small>' + STR[s].slice(3) + '</small></button>'; }).join('') + '</div></div>';

  html += '<div class="v-sec" style="margin-top:12px"><h3>What must be true</h3><p>Reference set: the 50 hospitals with the highest modelled 2030 demand, each built in 2030. Their mean 12-year NPV under ' + STR[st] + ' is ' + k(sens.base[st]) + ' per hub, and the median hub in the set sells ' + Math.round(sens.base.kwh) + ' kWh/day in its fifth year (modelled, capped by installed chargers). Each number below brings that mean NPV to zero, changing only that one thing.</p>' +
    '<div class="must">' +
    '<div><b>×' + be.demand_mult.toFixed(1) + '</b><span>demand, about ' + Math.round(be.kwh_day_per_hub_y5).toLocaleString('en-US') + ' kWh/day per hub by year 5</span></div>' +
    '<div><b>×' + be.capex_mult.toFixed(2) + '</b><span>capex, a ' + Math.round((1 - be.capex_mult) * 100) + '% cut</span></div>' +
    '<div><b>×' + be.price_mult.toFixed(2) + '</b><span>retail charging price</span></div>' +
    '<div><b>EGP ' + be.host_tariff_egp.toFixed(1) + '</b><span>per kWh hospital tariff avoided (model input: ' + meta.assumptions.host_tariff + ')</span></div></div></div>';

  html += '<div class="v-sec"><h3>What moves NPV most</h3><p>Change in mean 12-year NPV of the 50 highest-demand hospitals, one assumption at a time, ' + STR[st] + '.' + (function () { var mx = Math.max.apply(null, sens.tornado.map(function (t) { return Math.max(t.lo[st], t.hi[st]); })); return mx < -sens.base[st] ? ' No single swing reaches break-even on its own.' : ' A bar longer than ' + k(-sens.base[st]) + ' to the right reaches break-even on its own.'; })() + '</p><div class="chartbox">' + tornado(ctx, st) + '</div></div>';

  html += '<div class="v-sec"><h3>How much energy a hub must sell</h3><p>One hub, 12 years, 14% operator discount rate. The canopy needs about ' + (Math.round((ctx.ue.breakeven['with_canopy_100kwp|op14'] - ctx.ue.breakeven['chargers_only|op14']) / 10) * 10) + ' more kWh/day than chargers alone. ' + H.filter(function (h) { return h.kwh_2035 >= ctx.ue.breakeven['chargers_only|op14']; }).length + ' of ' + H.length + ' hospitals reach the chargers-only break-even by 2035 on modelled demand. This simple break-even ignores queueing; a hub that also meets the wait target needs more (see the docs).</p>' +
    '<div class="v-ctrl"><div class="seg" role="radiogroup" aria-label="Chart measure"><button role="radio" aria-checked="' + (ymode === 'npv') + '" data-ymode="npv">NPV</button><button role="radio" aria-checked="' + (ymode === 'payback') + '" data-ymode="payback">Payback<small>blank if never</small></button></div></div>' +
    '<div class="chartbox">' + unitChart(ctx) + '</div>' +
    '<div class="key" style="margin-top:8px"><span><i style="background:var(--chg)"></i>Chargers only</span><span><i style="background:var(--solar)"></i>Chargers and 100 kWp canopy</span><span><i style="background:var(--accent)"></i>Modelled demand, 2035</span></div></div>';

  var a = meta.assumptions;
  html += '<details class="assump"><summary>Data and assumptions</summary>' +
    '<p>Charging demand, bed counts, visitor numbers and all money results are modelled, not measured. Hospital sites come from OpenStreetMap (' + meta.universe.osm_hospital_campuses + ' campuses) and Overture Maps (' + meta.universe.overture_added + ' added); ' + meta.universe.candidates + ' with 100 or more estimated beds are kept as candidates.</p>' +
    '<p><b>Real data.</b> Hospital sites: OpenStreetMap contributors, Overture Maps places. Building footprints: Overture Maps. Building heights: GlobalBuildingAtlas. Existing chargers: ' + esc(meta.sources.chargers) + '. Substations and parking polygons: OpenStreetMap. Population: WorldPop 2020. Solar yield: PVGIS 5.3. Road class and speeds: TomTom Traffic Flow, one snapshot. Tariffs: ' + esc(meta.sources.tariffs) + '. Retail charging prices: ' + esc(meta.sources.retail) + '. Exchange rate: ' + esc(meta.sources.fx) + '.</p>' +
    '<p><b>Assumed, no source.</b> Beds: footprint x floors / ' + a.gfa_per_bed + ' m2 per bed' + (meta.universe.floors_src['default'] ? ' (' + meta.universe.floors_src['default'] + ' candidates have no height data and use ' + a.floors + ' floors)' : '') + '. Parking bays: ' + (meta.universe.spaces_src.assumed || 0) + ' of ' + meta.universe.candidates + ' candidates use ' + a.bays_per_bed + ' bays per estimated bed, ' + (meta.universe.spaces_src.osm || 0) + ' are mapped in OSM' + (meta.universe.spaces_src.satellite ? ', ' + meta.universe.spaces_src.satellite + ' measured on satellite imagery' : '') + '. Also assumed: ' + esc(meta.sources.assumed) + '; that a hospital is billed on the commercial bracket (the tariff value itself is official).</p>' +
    '<table><tr><td>Exchange rate</td><td>EGP ' + a.fx + ' per USD</td></tr><tr><td>Retail price AC / DC</td><td>EGP ' + a.retail_ac + ' / ' + a.retail_dc + ' per kWh</td></tr><tr><td>EV supply tariff</td><td>EGP ' + a.ev_supply + ' per kWh</td></tr><tr><td>Hospital tariff (category assumed)</td><td>EGP ' + a.host_tariff + ' per kWh</td></tr><tr><td>Canopy capex (assumed)</td><td>USD ' + a.capex_kwp_canopy + ' per kWp</td></tr><tr><td>Charger capex AC / DC 60 kW (assumed)</td><td>USD ' + a.capex_ac + ' / ' + a.capex_dc60.toLocaleString('en-US') + '</td></tr><tr><td>Discount rate operator / host (assumed)</td><td>' + (a.disc_op * 100) + '% / ' + (a.disc_host * 100) + '%</td></tr><tr><td>Project life</td><td>' + a.years + ' years</td></tr><tr><td>PPA price</td><td>' + (a.ppa_disc * 100) + '% of host tariff</td></tr></table>' +
    '<p>Every input with its status: docs/ASSUMPTIONS.md and docs/DATA_SOURCES.md in the repository. S2 NPV is joint operator and host.</p></details>';
  el.innerHTML = html;
  el.onclick = function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.dataset.vstruct) ctx.setStruct(b.dataset.vstruct);
    else if (b.dataset.ymode) { ymode = b.dataset.ymode; render(el, ctx); }
  };
}
window.Verdict = { render: render };
})();
