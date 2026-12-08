// replay.js — the Replay view: the record on a clock. One dashed gold line = one page that names exactly two airports, drawn
// while the clock is inside the date that page prints (read by dates.py, with its precision). The line is flat and has no
// direction: it joins two names on a page, it is not a route. Nothing of the page is withheld: the side panel gives the page's
// own words and the people it names, as the page prints them ("named on this page": the pairing is the page's). It shares the
// desk's one Cesium viewer with the globe tab (globe.js). Nothing is dramatized (no camera path, no models); the caption always
// says the date is the page's. Every word this view shows comes from RT below, the fixed list in docs/REPLAY.md
// (scripts/check.sh replay compares them).
'use strict';
(() => {
/* RT-BEGIN */
const RT = {
  intro: 'The record on a clock. A dashed gold line is one page that names exactly two airports, drawn while the clock is inside the date that page prints. It joins two names on a page; it is not a route. Nothing here is a reconstruction of anyone’s movements.',
  focusPlaceholder: 'pages that mention the name… (empty = every page)',
  winLabel: 'window',
  win1: '1 day',
  win7: '7 days',
  win30: '30 days',
  win365: '1 year',
  speedLabel: 'speed',
  speed1: '1 day per second',
  speed7: '7 days per second',
  speed30: '30 days per second',
  coarse: 'also draw pages dated only to a year',
  layerLabel: 'satellite layer',
  layerNone: 'none',
  load: 'Load',
  play: 'Play',
  pause: 'Pause',
  csv: 'Pages of this window (CSV)',
  png: 'Picture of this frame (PNG)',
  share: 'Copy a link to this clock position',
  copied: 'Link copied.',
  caption: 'pages dated {from} to {to}',
  captionDay: 'pages dated {from}',
  disclaimer: 'A page that names two airports is not a record that anyone travelled. The date is the page’s, not an event’s.',
  span: 'the dated pages run from {from} to {to}',
  counter: 'pages dated in this window: {n}',
  drawn: 'pages drawn: {n}',
  capped: 'pages drawn: {n} of {m}, the first by date',
  truncated: 'the first {n} of {m} page dates are loaded: type a name to narrow',
  yearOnly: 'pages in this window dated only to a year, listed and not drawn: {n}',
  layerCaption: 'satellite layer: {product}, {date}',
  layerBefore: 'satellite layer: {product} has no image before {date}',
  focusBadge: 'pages that mention the name “{name}”',
  namesake: 'A name is not an identity: other people can share it.',
  noFocus: 'No name on the desk matches that.',
  badFocus: 'That name cannot be a focus of the replay.',
  notBuilt: 'The replay has not been built for this database: run replay.py.',
  empty: 'No page in this window.',
  sideHead: 'One page: {a} · {b}',
  rowLeg: '{date} · {a} · {b}',
  rowRef: '{bates} · PDF page {page}',
  precDay: 'date read to the day',
  precMonth: 'date read to the month',
  precYear: 'date read to the year',
  people: 'named on this page: {names}',
  peopleMore: 'named on this page: {names} and {n} more',
  peopleNone: 'no person is named on this page',
  quoteHead: 'the page’s words',
  noQuote: 'The record holds no quote for this date: open the page.',
  openPage: 'Open the page',
  moreRows: 'and {n} more pages in this window',
  pngIds: 'page ids: {ids}',
  pngMore: 'page ids: {ids} and {n} more',
  pngFiltered: 'a filtered view: only pages that mention a name the viewer typed',
  pngFooter: 'The Epstein Files - Lion Studios',
};
/* RT-END */
const T = (k, v) => RT[k].replace(/\{(\w+)\}/g, (m, n) => (v && v[n] != null ? String(v[n]) : ''));
const TE = (k, v) => esc(T(k, v));
const VOID = { input: 1, br: 1 };
const h = (tag, attrs, ...kids) => {
  let s = '<' + tag;
  for (const k in (attrs || {})) { const v = attrs[k]; if (v === true) s += ' ' + k; else if (v !== false && v != null) s += ' ' + k + '="' + esc(v) + '"'; }
  return s + '>' + kids.join('') + (VOID[tag] ? '' : '</' + tag + '>');
};
const MAXARCS = 200, MAXROWS = 40, DAY = 864e5;
const dnum = s => Math.round(Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / DAY);
const iso = n => new Date(n * DAY).toISOString().slice(0, 10);
// GIBS products that carry a date (WMTS, Web Mercator, "best"): the layer follows the clock; nothing is stored
const LAYERS = {
  viirs: { product: 'VIIRS_SNPP_DayNightBand', set: 'GoogleMapsCompatible_Level7', ext: 'png', level: 7, from: '2012-03-01' },
  modis: { product: 'MODIS_Terra_CorrectedReflectance_TrueColor', set: 'GoogleMapsCompatible_Level9', ext: 'jpg', level: 9, from: '2000-02-24' },
};
const RP = { ev: [], day0: 0, days: 0, clock: 0, playing: false, frac: 0, last: null, drawn: new Map(), pins: new Map(), dirty: false,
  loaded: false, focus: null, total: 0, span: null, state: 'ok', hash: null, layer: null, layerKey: '', layerAt: 0, inwin: [] };
const q = s => document.querySelector(s);

function rpBuild() {
  const sec = q('#replay'); if (sec.dataset.built) return; sec.dataset.built = '1';
  const opt = (v, k, sel) => h('option', { value: v, selected: !!sel }, TE(k));
  sec.innerHTML = h('div', { class: 'row' },
    h('input', { type: 'search', id: 'rpfocus', list: 'gnames', class: 'rp-focus', placeholder: T('focusPlaceholder') }),
    h('label', null, TE('winLabel'), ' ', h('select', { id: 'rpwin' }, opt(1, 'win1'), opt(7, 'win7'), opt(30, 'win30', true), opt(365, 'win365'))),
    h('label', null, TE('speedLabel'), ' ', h('select', { id: 'rpspeed' }, opt(1, 'speed1'), opt(7, 'speed7', true), opt(30, 'speed30'))),
    h('label', null, TE('layerLabel'), ' ', h('select', { id: 'rplayer' }, opt('', 'layerNone', true),
      h('option', { value: 'viirs' }, esc(LAYERS.viirs.product)), h('option', { value: 'modis' }, esc(LAYERS.modis.product)))),
    h('label', { class: 'meta' }, h('input', { type: 'checkbox', id: 'rpcoarse' }), ' ', TE('coarse')),
    h('button', { class: 'act', id: 'rpload' }, TE('load')), h('button', { class: 'act', id: 'rpplay' }, TE('play')))
    + h('div', { class: 'meta' }, TE('intro'))
    + h('div', { class: 'row' }, h('input', { type: 'range', id: 'rpclock', class: 'rp-clock', min: 0, max: 0, step: 1, value: 0 }), h('span', { id: 'rpdate', class: 'rp-date' }))
    + h('div', { id: 'rpbadge', class: 'rp-badge' })
    + h('div', { id: 'rphold', class: 'rp-hold' }, h('div', { id: 'rpover', class: 'rp-over' }))
    + h('div', { id: 'rpcap', class: 'rp-cap' })
    + h('div', { class: 'row' }, h('button', { class: 'sm', id: 'rpcsv' }, TE('csv')), h('button', { class: 'sm', id: 'rppng' }, TE('png')),
      h('button', { class: 'sm', id: 'rpshare' }, TE('share')), h('span', { id: 'rpmsg', class: 'meta' }))
    + h('div', { id: 'rpside', class: 'card rp-side' })
    + h('div', { id: 'rplist', class: 'card' });
  q('#rpload').onclick = () => rpLoad(null);
  q('#rpfocus').addEventListener('change', () => rpLoad(null));
  q('#rpplay').onclick = () => (RP.playing ? rpPause() : rpPlay());
  q('#rpclock').addEventListener('input', ev => { rpPause(); rpSet(+ev.target.value); });
  ['#rpwin', '#rpcoarse', '#rplayer'].forEach(s => q(s).addEventListener('change', rpDraw));
  q('#rpcsv').onclick = rpCsv; q('#rppng').onclick = rpPng; q('#rpshare').onclick = rpShare;
  const pick = ev => {
    const pg = ev.target.closest('[data-page]'); if (pg) { openPage(+pg.dataset.page); return; }
    const row = ev.target.closest('[data-ev]'); if (row) { const e = RP.ev.find(x => x.id === +row.dataset.ev); if (e) replaySide(e); }
  };
  q('#rplist').addEventListener('click', pick); q('#rpside').addEventListener('click', pick);
}

const rpMine = () => { const box = q('#globebox'), hold = q('#rphold'); return !!(viewer && box && hold && box.parentNode === hold); };

function rpMount() {
  const box = q('#globebox'), hold = q('#rphold');
  if (box.parentNode !== hold) hold.appendChild(box);
  const v = ensureViewer(box); if (!v) return null;
  v.resize(); v.entities.removeAll(); RP.drawn.clear(); RP.pins.clear(); RP.dirty = true; rotating = false;
  return v;
}

function rpLeave() {
  rpPause();
  const box = q('#globebox'), home = q('#gbhold');
  if (!box || !home || box.parentNode === home) return;
  rpLayer(null);
  home.appendChild(box);
  if (viewer) { viewer.entities.removeAll(); viewer.resize(); }
  RP.drawn.clear(); RP.pins.clear();
}

async function rpEnter() {
  rpBuild(); rpMount();
  const hsh = decodeURIComponent(location.hash.slice(1));
  let want = null;
  if (hsh.startsWith('replay:') && RP.hash !== hsh) {
    RP.hash = hsh; const arg = hsh.slice(7); const cut = arg.indexOf('|');
    want = (cut < 0 ? arg : arg.slice(0, cut)).trim();
    q('#rpfocus').value = cut < 0 ? '' : arg.slice(cut + 1);
    RP.loaded = false;
  }
  if (!RP.loaded) await rpLoad(want); else rpDraw();
}

async function rpLoad(wantDate) {
  rpPause();
  // the focus is the name as typed; the server takes the entity with exactly that name, else the most mentioned one that contains it
  const typed = q('#rpfocus').value.trim();
  const d = await api('/api/replay' + (typed ? '?name=' + encodeURIComponent(typed) : ''));
  RP.state = d.state || 'ok'; RP.focus = d.focus || null; RP.total = d.total || 0; RP.span = d.span || null;
  RP.ev = (d.events || []).map(e => Object.assign(e, { d0: dnum(e.t0), d1: dnum(e.t1) }));
  RP.loaded = true;
  RP.day0 = RP.ev.length ? Math.min(...RP.ev.map(e => e.d0)) : 0;
  RP.days = RP.ev.length ? Math.max(...RP.ev.map(e => e.d1)) - RP.day0 : 0;
  q('#rpclock').max = RP.days;
  const ok = wantDate && wantDate.length === 10 && !Number.isNaN(dnum(wantDate));
  rpSet(ok ? dnum(wantDate) - RP.day0 : 0);
}

function rpSet(n) {
  RP.clock = Math.max(0, Math.min(RP.days, Math.round(n) || 0));
  q('#rpclock').value = RP.clock;
  rpDraw();
}
function rpPlay() { if (!RP.ev.length) return; if (RP.clock >= RP.days) RP.clock = 0; RP.playing = true; RP.last = null; RP.frac = 0; q('#rpplay').textContent = T('pause'); requestAnimationFrame(rpTick); }
function rpPause() { RP.playing = false; const b = q('#rpplay'); if (b) b.textContent = T('play'); }
function rpTick(ts) {
  if (!RP.playing) return;
  if (!rpMine()) { rpPause(); return; }
  if (RP.last == null) RP.last = ts;
  RP.frac += (ts - RP.last) / 1000 * +q('#rpspeed').value; RP.last = ts;
  if (RP.frac >= 1) { const step = Math.floor(RP.frac); RP.frac -= step; rpSet(RP.clock + step); if (RP.clock >= RP.days) { rpPause(); return; } }
  requestAnimationFrame(rpTick);
}

function flatLine(e) {
  // the two airports a page names, joined along the ground (a constant 12 km so it clears the terrain): no loft, no taper, no
  // direction. It is a line between two names, not a route.
  const geo = new C.EllipsoidGeodesic(C.Cartographic.fromDegrees(e.a_lon, e.a_lat), C.Cartographic.fromDegrees(e.b_lon, e.b_lat));
  const out = [];
  for (let i = 0; i <= 48; i++) { const p = geo.interpolateUsingFraction(i / 48); out.push(C.Cartesian3.fromRadians(p.longitude, p.latitude, 12000)); }
  return out;
}

function rpPin(v, id, label, lat, lon) {
  const p = RP.pins.get(id);
  if (p) { p.n++; return; }
  const ent = v.entities.add({ position: C.Cartesian3.fromDegrees(lon, lat, 2000),
    point: { pixelSize: 7, color: C.Color.fromCssColorString(KIND_COLOR.airport).withAlpha(0.95), outlineColor: C.Color.BLACK.withAlpha(0.6), outlineWidth: 1.5, disableDepthTestDistance: Number.POSITIVE_INFINITY },
    label: { text: String(label), font: '12px system-ui', fillColor: C.Color.fromCssColorString('#e6e8ee'), outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE,
      pixelOffset: new C.Cartesian2(0, -12), verticalOrigin: C.VerticalOrigin.BOTTOM, disableDepthTestDistance: Number.POSITIVE_INFINITY } });
  RP.pins.set(id, { ent, n: 1 });
}
function rpUnpin(v, id) { const p = RP.pins.get(id); if (!p) return; if (--p.n <= 0) { v.entities.remove(p.ent); RP.pins.delete(id); } }

function rpLayer(key) {
  // the dated GIBS layer under the arcs: one imagery layer, replaced when the product or the clock's date changes
  const v = viewer; if (!v) return null;
  if (key && !rpMine()) return LAYERS[key];                             // never on the globe tab's picture
  const L = key ? LAYERS[key] : null; const date = iso(RP.day0 + RP.clock);
  const k = L && date >= L.from ? key + date : '';
  if (k !== RP.layerKey) {
    const now = Date.now();
    if (k && RP.playing && now - RP.layerAt < 700) return L;          // while playing: at most one new layer every 0.7 s
    if (RP.layer) { v.scene.imageryLayers.remove(RP.layer, true); RP.layer = null; }
    if (k) {
      const prov = new C.UrlTemplateImageryProvider({ url: GIBS_WMTS_3857 + '/' + L.product + '/default/' + date + '/' + L.set + '/{z}/{y}/{x}.' + L.ext,
        tilingScheme: new C.WebMercatorTilingScheme(), maximumLevel: L.level, tileWidth: 256, tileHeight: 256, credit: new C.Credit(CREDITS.gibs) });
      RP.layer = v.scene.imageryLayers.addImageryProvider(prov); RP.layerAt = now;
    }
    RP.layerKey = k;
  }
  return L;
}

function rpWindow() {
  const win = +q('#rpwin').value, c0 = RP.day0 + RP.clock, c1 = c0 + win - 1;
  return { c0, c1, win, inwin: RP.ev.filter(e => e.d0 <= c1 && e.d1 >= c0) };
}

function rpDraw() {
  if (!q('#rpclock')) return;
  const v = viewer; const { c0, c1, win, inwin } = rpWindow(); RP.inwin = inwin;
  const coarse = q('#rpcoarse').checked;
  const yearOnly = inwin.filter(e => e.prec === 'year');
  const drawable = coarse ? inwin : inwin.filter(e => e.prec !== 'year');
  const seen = new Set(); const pagesIn = drawable.filter(e => !seen.has(e.page_id) && seen.add(e.page_id));   // one line per page, however many dates it prints
  const show = pagesIn.slice(0, MAXARCS);
  if (rpMine()) {
    const want = new Set(show.map(e => e.id));
    for (const [id, d] of RP.drawn) if (!want.has(id)) { v.entities.remove(d.line); rpUnpin(v, d.a); rpUnpin(v, d.b); RP.drawn.delete(id); }
    for (const e of show) {
      if (RP.drawn.has(e.id)) continue;
      const line = v.entities.add({ polyline: { positions: flatLine(e), width: 2, material: new C.PolylineDashMaterialProperty({ color: C.Color.fromCssColorString(KIND_COLOR.airport).withAlpha(0.85), dashLength: 14 }), arcType: C.ArcType.NONE },
        properties: { kind: 'leg', data: e } });
      rpPin(v, e.a_id, e.a_label, e.a_lat, e.a_lon); rpPin(v, e.b_id, e.b_label, e.b_lat, e.b_lon);
      RP.drawn.set(e.id, { line, a: e.a_id, b: e.b_id });
    }
  }
  const L = rpLayer(q('#rplayer').value || null);
  const from = iso(c0), to = iso(c1);
  const cap = win === 1 ? T('captionDay', { from }) : T('caption', { from, to });
  q('#rpdate').textContent = cap;
  const lines = [cap, T('disclaimer'), T('counter', { n: new Set(inwin.map(e => e.page_id)).size }),
    pagesIn.length > show.length ? T('capped', { n: show.length, m: pagesIn.length }) : T('drawn', { n: show.length })];
  if (!coarse && yearOnly.length) lines.push(T('yearOnly', { n: new Set(yearOnly.map(e => e.page_id)).size }));
  if (L) lines.push(from >= L.from ? T('layerCaption', { product: L.product, date: from }) : T('layerBefore', { product: L.product, date: L.from }));
  if (RP.span) lines.push(T('span', { from: RP.span[0], to: RP.span[1] }));
  if (RP.total > RP.ev.length) lines.push(T('truncated', { n: RP.ev.length, m: RP.total }));
  q('#rpover').innerHTML = h('div', null, esc(cap)) + h('div', null, TE('disclaimer'));
  q('#rpcap').innerHTML = lines.map(s => h('div', null, esc(s))).join('');
  q('#rpbadge').innerHTML = RP.focus ? h('span', { class: 'tag' }, TE('focusBadge', { name: RP.focus.name })) + ' ' + h('span', { class: 'meta' }, TE('namesake')) : '';
  const msg = RP.state === 'no-focus' ? T('noFocus') : RP.state === 'bad-focus' ? T('badFocus') : RP.state === 'not-built' ? T('notBuilt') : '';
  const rows = inwin.slice(0, MAXROWS).map(e => h('div', { class: 'hit rp-row', 'data-ev': e.id },
    h('div', null, TE('rowLeg', { date: e.date_text, a: e.a_label, b: e.b_label })),
    h('div', { class: 'meta' }, h('span', { class: 'lnk', 'data-page': e.page_id }, TE('rowRef', { bates: e.bates || '', page: e.pdf_page })))));
  q('#rplist').innerHTML = (msg ? h('div', { class: 'meta' }, esc(msg)) : '') + (rows.length ? rows.join('') : (msg ? '' : h('div', { class: 'meta' }, TE('empty'))))
    + (inwin.length > MAXROWS ? h('div', { class: 'meta' }, TE('moreRows', { n: inwin.length - MAXROWS })) : '');
}

function replaySide(e) {
  // one page behind a line or a row: its two airports, the date as read and how far it could be read, the people the page
  // names (named on this page: the pairing is the page's), the page's own words, and the way into the page viewer
  const prec = e.prec === 'day' ? 'precDay' : e.prec === 'month' ? 'precMonth' : 'precYear';
  const side = q('#rpside'); side.classList.add('on'); const ppl = e.people || [];
  side.innerHTML = h('h3', null, TE('sideHead', { a: e.a_label, b: e.b_label }))
    + h('div', { class: 'meta' }, esc(e.date_text), ' · ', TE(prec), ' · ', h('span', { class: 'lnk', 'data-page': e.page_id }, TE('rowRef', { bates: e.bates || '', page: e.pdf_page })))
    + h('div', { class: 'meta' }, !ppl.length ? TE('peopleNone') : e.others > ppl.length ? TE('peopleMore', { names: ppl.join(', '), n: e.others - ppl.length }) : TE('people', { names: ppl.join(', ') }))
    + h('div', { class: 'meta' }, TE('quoteHead'))
    + (e.quote ? h('div', { class: 'quote' }, esc(e.quote)) : h('div', { class: 'meta' }, TE('noQuote')))
    + h('button', { class: 'sm', 'data-page': e.page_id }, TE('openPage'))
    + h('div', { class: 'meta' }, TE('disclaimer'));
}
window.replaySide = replaySide;

function rpDownload(name, href) { const a = document.createElement('a'); a.href = href; a.download = name; document.body.appendChild(a); a.click(); a.remove(); }

function rpCsv() {
  // the page list of the window: page id, item, Bates / docket, the date the page prints, the two airports, the people the page
  // names, and the fixed line on every row (a table of dates, airports and names must not be read as travel)
  const cell = x => { const s = String(x == null ? '' : x); return s.includes(',') || s.includes('"') || s.includes('\n') ? '"' + s.split('"').join('""') + '"' : s; };
  const out = ['page_id,item,bates,pdf_page,date_printed_on_page,precision,airport_a,airport_b,named_on_this_page,note'];
  RP.inwin.forEach(e => out.push([e.page_id, e.item, e.bates, e.pdf_page, e.date_text, e.prec, e.a_label, e.b_label, (e.people || []).join('; '), T('disclaimer')].map(cell).join(',')));
  rpDownload('replay-' + iso(RP.day0 + RP.clock) + (RP.focus ? '-filtered' : '') + '.csv', URL.createObjectURL(new Blob([out.join('\n') + '\n'], { type: 'text/csv' })));
}

function rpPng() {
  // the globe frame with the caption, the fixed disclaimer and the page ids burnt in. The focus badge is not part of it.
  const v = viewer; if (!v) return;
  v.render();
  const src = v.scene.canvas, pad = 118, c = document.createElement('canvas'); c.width = src.width; c.height = src.height + pad;
  const g = c.getContext('2d'); g.fillStyle = '#0b0d12'; g.fillRect(0, 0, c.width, c.height); g.drawImage(src, 0, 0);
  const { c0, c1, win } = rpWindow(); const from = iso(c0), to = iso(c1);
  const ids = [...new Set([...RP.drawn.keys()].map(id => RP.ev.find(e => e.id === id)).filter(Boolean).map(e => e.page_id))].sort((a, b) => a - b);
  const idline = ids.length > 30 ? T('pngMore', { ids: ids.slice(0, 30).join(', '), n: ids.length - 30 }) : T('pngIds', { ids: ids.join(', ') });
  g.fillStyle = '#e6e8ee'; g.font = '15px system-ui'; g.textBaseline = 'top';
  const plines = [win === 1 ? T('captionDay', { from }) : T('caption', { from, to }), T('disclaimer'), idline, T('pngFooter')];
  if (RP.focus) plines.splice(2, 0, T('pngFiltered'));
  plines.forEach((s, i) => g.fillText(s, 12, src.height + 8 + i * 21, c.width - 24));
  rpDownload('replay-' + from + (RP.focus ? '-filtered' : '') + '.png', c.toDataURL('image/png'));
}

function rpShare() {
  const hsh = '#replay:' + iso(RP.day0 + RP.clock) + (RP.focus ? '|' + RP.focus.name : '');
  RP.hash = decodeURIComponent(hsh.slice(1));
  history.replaceState(null, '', hsh);
  const done = () => { q('#rpmsg').textContent = T('copied'); setTimeout(() => { q('#rpmsg').textContent = ''; }, 2500); };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(location.href).then(done, done); else done();
}

window.replayTab = t => {
  if (t === 'replay') { rpEnter(); return; }
  rpLeave();
  if (t === 'globe' && RP.dirty) { RP.dirty = false; drawGlobe(); }
};
})();
