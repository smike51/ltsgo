/* LTSGO map prototype. Data: data/<journey>.json (built by tools/build_proto_data.py). */
'use strict';

const NE = 'https://cdn.jsdelivr.net/gh/nvkelso/natural-earth-vector@v5.1.2/geojson/';
const HB = 'https://cdn.jsdelivr.net/gh/aourednik/historical-basemaps@master/geojson/';
const TR = ['carriage', 'foot', 'horse', 'sledge', 'rail', 'water'];
const TR_RU = {carriage: 'экипаж', foot: 'пешком', horse: 'верхом', sledge: 'сани', rail: 'железная дорога', water: 'по воде'};
const TR_STYLE = {
  carriage: {color: '#22476E', dash: null},
  foot:     {color: '#22476E', dash: [0.2, 2]},
  horse:    {color: '#22476E', dash: [3, 1.2, 0.4, 1.2]},
  sledge:   {color: '#6B4E8A', dash: [1.6, 0.8]},
  rail:     {color: '#1B2530', dash: [3, 0.6]},
  water:    {color: '#1F6577', dash: null},
};
const STATUS = {
  verified_source: ['источник ✓', 'c-ok'], verified_wiki: ['вики ✓', 'c-ok'],
  book_only: ['только книга', 'c-book'], unverified: ['не проверено', 'c-unk'],
  disputed: ['спорно', 'c-bad'], obsolete: ['устарело', 'c-bad'],
};
const PRES = {intact: 'сохранилось', rebuilt: 'отстроено заново', altered: 'перестроено', ruin: 'руины', lost: 'утрачено'};
const POLITY = ['#D9C9A3', '#C7D3B0', '#E0C2B2', '#BFCFD6', '#D8C0D2', '#CFD9C0', '#E3D5A8', '#C9C2DB'];
const MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
const MONTHS_NOM = ['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь'];
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

const $ = id => document.getElementById(id);
const st = {index: [], j: null, segs: [], t: 0, cur: -1, playing: false, last: 0, bordersCache: {}, speed: 1};

/* ---------- geometry ---------- */
const rad = d => d * Math.PI / 180, deg = r => r * 180 / Math.PI;
function gcDist(a, b) { // km
  const [l1, p1, l2, p2] = [rad(a[0]), rad(a[1]), rad(b[0]), rad(b[1])];
  const h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
}
function gcLine(a, b) { // densified great circle, longitudes kept continuous
  const d = gcDist(a, b), n = Math.max(2, Math.ceil(d / 40));
  const [l1, p1, l2, p2] = [rad(a[0]), rad(a[1]), rad(b[0]), rad(b[1])];
  const D = d / 6371, out = [];
  for (let i = 0; i <= n; i++) {
    const f = i / n;
    if (D < 1e-9) { out.push([a[0], a[1]]); continue; }
    const A = Math.sin((1 - f) * D) / Math.sin(D), B = Math.sin(f * D) / Math.sin(D);
    const x = A * Math.cos(p1) * Math.cos(l1) + B * Math.cos(p2) * Math.cos(l2);
    const y = A * Math.cos(p1) * Math.sin(l1) + B * Math.cos(p2) * Math.sin(l2);
    const z = A * Math.sin(p1) + B * Math.sin(p2);
    let lon = deg(Math.atan2(y, x));
    if (out.length) { const pl = out[out.length - 1][0]; while (lon - pl > 180) lon -= 360; while (lon - pl < -180) lon += 360; }
    out.push([lon, deg(Math.atan2(z, Math.hypot(x, y)))]);
  }
  return out;
}
function ringArea(r) { let s = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) s += (r[j][0] + r[i][0]) * (r[j][1] - r[i][1]); return Math.abs(s / 2); }
function ringCentroid(r) {
  let a = 0, x = 0, y = 0;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const f = r[j][0] * r[i][1] - r[i][0] * r[j][1];
    a += f; x += (r[j][0] + r[i][0]) * f; y += (r[j][1] + r[i][1]) * f;
  }
  return a ? [x / (3 * a), y / (3 * a)] : r[0];
}
function hash(s) { let h = 0; for (const c of s || '') h = (h * 31 + c.charCodeAt(0)) | 0; return Math.abs(h); }

/* ---------- dates ---------- */
function parseDate(s) { const m = /^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?/.exec(s || ''); return m && {y: +m[1], m: m[2] ? +m[2] : null, d: m[3] ? +m[3] : null}; }
function fmt(p) { return p.d ? `${p.d} ${MONTHS[p.m - 1]} ${p.y}` : p.m ? `${MONTHS_NOM[p.m - 1]} ${p.y}` : `${p.y}`; }
const dateLine = s => { const t = s.date_in_text_tr || s.date_in_text || ''; return t.length > 60 && s.arrived ? fmt(parseDate(s.arrived)) : t; };  // a whole sentence is no heading
function toGreg(p) { // Julian → Gregorian (+9 days in the 15th c., +11 in the 18th up to 28.02.1800, +12 after)
  if (!p.d) return null;
  const y = p.m <= 2 ? p.y - 1 : p.y, c = Math.floor(y / 100), add = c - Math.floor(c / 4) - 2;
  const dt = new Date(Date.UTC(p.y, p.m - 1, p.d + add));
  return {y: dt.getUTCFullYear(), m: dt.getUTCMonth() + 1, d: dt.getUTCDate()};
}

/* ---------- map ---------- */
const map = new maplibregl.Map({
  container: 'map',
  center: [30, 55], zoom: 3, attributionControl: {compact: true},
  style: {
    version: 8,
    projection: {type: 'globe'},
    glyphs: 'https://protomaps.github.io/basemaps-assets/fonts/{fontstack}/{range}.pbf',
    sky: {'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 0.8, 5, 0.3, 7, 0]},
    sources: {
      land: {type: 'geojson', data: NE + 'ne_50m_land.geojson', attribution: 'Natural Earth'},
      lakes: {type: 'geojson', data: NE + 'ne_50m_lakes.geojson'},
      rivers: {type: 'geojson', data: NE + 'ne_50m_rivers_lake_centerlines.geojson'},
      // Europe in detail: the Swiss lakes and the rivers of Karamzin's boats (Saône, Rhine, Aare, Thames)
      'lakes-eu': {type: 'geojson', data: NE + 'ne_10m_lakes_europe.geojson'},
      'rivers-eu': {type: 'geojson', data: NE + 'ne_10m_rivers_europe.geojson'},
      dem: {type: 'raster-dem', tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
            encoding: 'terrarium', tileSize: 256, maxzoom: 12, attribution: 'Terrarium · Mapzen/AWS Open Data'},
      borders: {type: 'geojson', data: {type: 'FeatureCollection', features: []},
                attribution: '<a href="https://github.com/aourednik/historical-basemaps">historical-basemaps</a> (GPL-3.0)'},
      'polity-labels': {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
      cities: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
      route: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
      now: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
      stops: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
      wps: {type: 'geojson', data: {type: 'FeatureCollection', features: []}},
      me:{type: 'geojson', data: {type: 'FeatureCollection', features: []}},
    },
    layers: [
      {id: 'sea', type: 'background', paint: {'background-color': '#AFCBD2'}},
      {id: 'land', type: 'fill', source: 'land', paint: {'fill-color': '#EDF0EA'}},
      {id: 'polity', type: 'fill', source: 'borders',
       paint: {'fill-color': ['to-color', ['get', '_c']], 'fill-opacity': 0.55}},
      {id: 'relief', type: 'hillshade', source: 'dem',
       paint: {'hillshade-exaggeration': 0.55, 'hillshade-shadow-color': '#4A5A55',
               'hillshade-highlight-color': '#FFFFFF', 'hillshade-accent-color': '#6E7B6A'}},
      {id: 'lakes', type: 'fill', source: 'lakes', paint: {'fill-color': '#AFCBD2'}},
      {id: 'lakes-eu', type: 'fill', source: 'lakes-eu', minzoom: 4, paint: {'fill-color': '#AFCBD2'}},
      {id: 'rivers-eu', type: 'line', source: 'rivers-eu', minzoom: 5,
       paint: {'line-color': '#7FA9B5', 'line-width': ['interpolate', ['linear'], ['zoom'], 5, 0.5, 9, 1.6]}},
      {id: 'rivers', type: 'line', source: 'rivers',
       paint: {'line-color': '#7FA9B5', 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 0.4, 7, 1.4]}},
      {id: 'polity-line', type: 'line', source: 'borders',
       paint: {'line-color': '#7A5A3A', 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 0.5, 7, 1.3],
               'line-dasharray': [3, 2], 'line-opacity': 0.75}},
      {id: 'polity-label', type: 'symbol', source: 'polity-labels', minzoom: 2.5,
       layout: {'text-field': ['get', 'name'], 'text-font': ['Noto Sans Italic'], 'text-transform': 'uppercase',
                'text-size': ['interpolate', ['linear'], ['zoom'], 3, 9, 7, 13], 'text-letter-spacing': 0.15,
                'text-max-width': 8, 'symbol-sort-key': ['-', 0, ['get', 'area']]},
       paint: {'text-color': '#6B4A2A', 'text-halo-color': 'rgba(237,240,234,.8)', 'text-halo-width': 1.2}},
      {id: 'city-dot', type: 'circle', source: 'cities', minzoom: 3,
       filter: ['step', ['zoom'], ['<=', ['get', 'rank'], 2], 4, ['<=', ['get', 'rank'], 3], 5, ['<=', ['get', 'rank'], 4], 6, true],
       paint: {'circle-radius': 1.8, 'circle-color': '#5A5148', 'circle-opacity': 0.7}},
      {id: 'city-label', type: 'symbol', source: 'cities', minzoom: 3,
       filter: ['step', ['zoom'], ['<=', ['get', 'rank'], 2], 4, ['<=', ['get', 'rank'], 3], 5, ['<=', ['get', 'rank'], 4], 6, true],
       layout: {'text-field': ['case', ['has', 'now'],
                  ['format', ['get', 'name'], {}, '\n', {}, ['get', 'now'], {'font-scale': 0.78}], ['get', 'name']],
                'text-font': ['Noto Sans Regular'], 'text-size': ['interpolate', ['linear'], ['zoom'], 3, 9.5, 7, 12],
                'text-offset': [0, 0.5], 'text-anchor': 'top', 'text-optional': true, 'symbol-sort-key': ['get', 'rank']},
       paint: {'text-color': '#4A4038', 'text-halo-color': 'rgba(237,240,234,.85)', 'text-halo-width': 1.2}},
      {id: 'route-case', type: 'line', source: 'route', layout: {'line-cap': 'round', 'line-join': 'round'},
       paint: {'line-color': '#FFFFFF', 'line-opacity': 0.85, 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 6, 8, 11]}},
      {id: 'route-future', type: 'line', source: 'route', filter: ['==', ['get', 'idx'], -1],
       layout: {'line-cap': 'round', 'line-join': 'round'},
       paint: {'line-color': '#22476E', 'line-opacity': 0.55, 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 2.2, 8, 4],
               'line-dasharray': [1.5, 1.5]}},
      ...TR.map(tr => ({
        id: 'route-' + tr, type: 'line', source: 'route', filter: ['==', ['get', 'idx'], -1],
        layout: {'line-cap': TR_STYLE[tr].dash ? 'butt' : 'round', 'line-join': 'round'},
        paint: {'line-color': TR_STYLE[tr].color, 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 3.6, 8, 7],
                ...(TR_STYLE[tr].dash ? {'line-dasharray': TR_STYLE[tr].dash} : {})},
      })),
      {id: 'route-now', type: 'line', source: 'now', layout: {'line-cap': 'round', 'line-join': 'round'},
       paint: {'line-color': '#B07D12', 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 4.4, 8, 8]}},
      {id: 'route-hit', type: 'line', source: 'route', layout: {'line-cap': 'round'},
       paint: {'line-color': '#000', 'line-opacity': 0.01, 'line-width': 22}},
      {id: 'wp-dot', type: 'circle', source: 'wps', minzoom: 1.5,
       paint: {'circle-radius': ['interpolate', ['linear'], ['zoom'], 2, 2.5, 6, 4.5],
               'circle-color': ['case', ['get', 'interp'], '#F8F9F5', '#2F7385'],
               'circle-stroke-color': '#2F7385', 'circle-stroke-width': 1.4,
               'circle-opacity': ['case', ['get', 'past'], 1, 0.5], 'circle-stroke-opacity': ['case', ['get', 'past'], 1, 0.5]}},
      {id: 'stop-dot', type: 'circle', source: 'stops',
       paint: {'circle-radius': ['case', ['==', ['get', 'state'], 2], 7, ['==', ['get', 'state'], 1], 4, 3],
               'circle-color': ['case', ['==', ['get', 'state'], 2], '#B07D12', ['==', ['get', 'state'], 1], '#22476E', '#F8F9F5'],
               'circle-stroke-color': '#22476E', 'circle-stroke-width': ['case', ['==', ['get', 'state'], 2], 2.5, 1.2],
               'circle-stroke-opacity': ['case', ['==', ['get', 'state'], 0], 0.5, 1]}},
      {id: 'wp-label', type: 'symbol', source: 'wps', minzoom: 4.6, filter: ['!=', ['get', 'name'], ''],
       layout: {'text-field': ['get', 'name'], 'text-font': ['Noto Sans Regular'], 'text-size': 11, 'text-offset': [0, 0.7], 'text-anchor': 'top', 'text-optional': true},
       paint: {'text-color': '#2F7385', 'text-halo-color': '#F8F9F5', 'text-halo-width': 1.4}},
      {id: 'stop-label', type: 'symbol', source: 'stops', minzoom: 3.5,
       layout: {'text-field': ['case', ['has', 'now'], ['format', ['get', 'name'], {}, '\n', {}, ['get', 'now'], {'font-scale': 0.78}], ['get', 'name']],
                'text-font': ['Noto Sans Regular'], 'text-size': 12,
                'text-offset': [0, 0.9], 'text-anchor': 'top', 'text-optional': true,
                'symbol-sort-key': ['-', 2, ['get', 'state']]},
       paint: {'text-color': '#1B2530', 'text-halo-color': '#F8F9F5', 'text-halo-width': 1.5,
               'text-opacity': ['case', ['==', ['get', 'state'], 0], 0.55, 1]}},
    ],
  },
});
map.addControl(new maplibregl.NavigationControl({visualizePitch: true}), 'top-right');
map.addControl(new maplibregl.ScaleControl({unit: 'metric'}), 'bottom-right');
map.addControl(new maplibregl.FullscreenControl({container: document.body}), 'top-right');

/* ---------- the traveller: a frigate under sail, a coach, a rider, a sledge, a walker (drawn facing east) ---------- */
const sail = (x, y, w, h) => `<path d="M${x - w / 2} ${y} Q${x + w * 0.2} ${y + h * 0.5} ${x - w / 2} ${y + h} L${x + w / 2} ${y + h} Q${x + w * 0.85} ${y + h * 0.5} ${x + w / 2} ${y}Z"/>`;
const HORSE = (x, y) => `<g transform="translate(${x} ${y})"><ellipse cx="12" cy="10" rx="9" ry="4.6"/><path d="M17 8 22 0l4 2-3 9zM23 0l6 3-1 3-4-2zM3 9Q-2 11 0 17l2-5z"/>
  <path class="lg a" d="M6 13 3 22M16 14l-2 8" fill="none" stroke-width="2"/><path class="lg b" d="M9 14l1 8M19 13l4 8" fill="none" stroke-width="2"/></g>`;
const SVG = (w, h, body) => `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true"><g fill="#1B2530" stroke="#1B2530" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round">${body}</g></svg>`;
const ICON = {
  water: SVG(70, 58, `<path d="M18 44V13M33 44V5M47 44V11M57 40 69 33" fill="none" stroke-width="1.4"/>
    <g fill="#FBFAF4">${[[18, 15, 11, 8], [18, 24, 13, 8], [33, 7, 12, 8], [33, 16, 15, 9], [33, 26, 17, 10], [47, 13, 11, 8], [47, 22, 14, 8], [47, 31, 16, 8]].map(a => sail(...a)).join('')}
      <path d="M52 30 68 33 49 12zM16 27 4 34l12 7z"/></g>
    <path class="fl" d="M33 5V1l7 2-7 2" fill="#B23A30" stroke="#B23A30"/>
    <path d="M4 42h9l2 3h36l4-4h10l-9 11H10z"/><path d="M12 47.5h41" stroke="#FBFAF4" stroke-width="1.7"/>
    <path class="wv" d="M1 55q5-3 10 0t10 0 10 0 10 0 10 0 10 0 10 0 10 0" fill="none" stroke="#2F7385" stroke-width="1.6"/>`),
  carriage: SVG(66, 36, `<g class="bd"><path d="M8 8h20q5 0 5 5v10H5V13q0-5 3-5z"/><path d="M10 11h8v7h-8zM21 11h8v7h-8z" fill="#FBFAF4"/></g>
    <path d="M33 21h9" fill="none" stroke-width="1.6"/><g class="wh"><circle cx="11" cy="27" r="6.5" fill="#FBFAF4" stroke-width="1.8"/><path d="M11 20.5v13M4.5 27h13" fill="none" stroke-width="1"/></g>
    <g class="wh"><circle cx="28" cy="28" r="5.5" fill="#FBFAF4" stroke-width="1.8"/><path d="M28 22.5v11M22.5 28h11" fill="none" stroke-width="1"/></g>${HORSE(38, 12)}`),
  horse: SVG(38, 36, `${HORSE(4, 13)}<circle cx="16" cy="4" r="3"/><path d="M16 7v11M16 10l6 4M16 18l-3 8" fill="none" stroke-width="2.4"/>`),
  sledge: SVG(66, 30, `<path d="M4 24h26q4 0 5-5" fill="none" stroke-width="1.8"/><path d="M8 12h14l4 9H8z"/><circle cx="14" cy="8" r="3"/><path d="M30 18h10" fill="none"/>${HORSE(38, 6)}`),
  foot: SVG(26, 38, `<circle cx="12" cy="5" r="3.4"/><path d="M12 9v13M12 12l-6 7M12 12l7 5M21 6v30" fill="none" stroke-width="2.4"/><path class="lg a" d="M12 22l-6 13" fill="none" stroke-width="2.4"/><path class="lg b" d="M12 22l6 13" fill="none" stroke-width="2.4"/>
    <path d="M7 10l-3 8 5 1z"/>`),
  rail: SVG(46, 30, `<path d="M4 8h20v14H4zM24 12h14l4 10H24zM30 3h4v9h-4z"/><g fill="#FBFAF4" stroke-width="1.8"><circle cx="10" cy="24" r="4.5"/><circle cx="22" cy="24" r="4.5"/><circle cx="35" cy="24" r="4.5"/></g>`),
};
// animated markers (img/markers/*.svg, tools/build_markers.py): side view facing east (mirrored for west),
// -s coming at the reader (heading south), -n going away (north); SMIL runs only while the traveller moves
const MARK = {water: 'frigate', carriage: 'carriage', horse: 'rider', sledge: 'sledge', foot: 'walker', rail: 'train'};
// how a leg went: the book's words (leg_fix.json: «почтовая лодка по Тунскому озеру…») over the transport class
const trText = s => s.transport_text && !/^[a-z _-]+$/i.test(s.transport_text) ? s.transport_text : (TR_RU[s.transport] || s.transport);
const VESSEL_RU = {boat: 'лодка', ship: 'парусное судно', frigate: 'фрегат', greek: 'корабль Одиссея', 'greek-storm': 'корабль Одиссея в бурю',
  'greek-sirens': 'Одиссей привязан к мачте', 'greek-sleep': 'корабль феаков, Одиссей спит', raft: 'плот Одиссея', wreck: 'Одиссей на обломках корабля',
  nave: 'корабль XIII века', galley: 'галера', junk: 'джонка великого хана'};
const MARK_NS = new Set(['frigate', 'carriage', 'sledge', 'rider', 'walker', 'walker-old']);
const MARK_SVG = {};
const markLoad = f => MARK_SVG[f] ??= fetch('img/markers/' + f + '.svg?v=1').then(r => r.ok ? r.text() : '').catch(() => '');
Object.values(MARK).forEach(markLoad);
const meEl = document.createElement('div'); meEl.className = 'me';
const meMk = new maplibregl.Marker({element: meEl, anchor: 'bottom', offset: [0, 4]}).setLngLat([0, 0]).addTo(map);
function setMe(pos, tr, west, ns, vessel) {  // vessel: boat (river, lake), ship (merchant, packet), frigate
  meMk.setLngLat(pos);
  let f = (tr === 'water' && vessel) || MARK[tr] || 'carriage'; if (f === 'walker' && !(parseInt(st.j?.years) > 1700)) f = 'walker-old';  // no top hats before 1700
  const key = (ns && MARK_NS.has(f) ? f + '-' + ns : f);
  if (meEl.dataset.key !== key) {
    meEl.dataset.key = key; meEl.dataset.tr = tr; meEl.title = (tr === 'water' && VESSEL_RU[vessel]) || TR_RU[tr] || '';
    if (!meEl.firstChild || meEl.dataset.tr0 !== tr) { meEl.dataset.tr0 = tr; meEl.classList.remove('anim'); meEl.innerHTML = ICON[tr] || ICON.carriage; }
    markLoad(key).then(txt => {
      if (!txt || meEl.dataset.key !== key) return;
      meEl.innerHTML = txt; meEl.classList.add('anim');
      const s = meEl.querySelector('svg'), vb = s.viewBox.baseVal, k = innerWidth < 700 ? .56 : .66;
      s.setAttribute('width', Math.round(vb.width * k)); s.setAttribute('height', Math.round(vb.height * k));
      markPlay();
    });
  }
  meEl.classList.toggle('west', !!west && !ns); meEl.classList.toggle('moving', !!st.playing);  // animation only on the move
  markPlay();
}
function markPlay() {
  const s = meEl.classList.contains('anim') && meEl.querySelector('svg');
  if (s) st.playing && !reduceMotion ? s.unpauseAnimations() : s.pauseAnimations();
}

/* ---------- data loading ---------- */
async function loadBorders(name) {
  if (!st.bordersCache[name]) {
    st.bordersCache[name] = fetch(HB + name + '.geojson').then(r => r.json()).then(fc => {
      const labels = [];
      for (const f of fc.features) {
        const n = f.properties.NAME || f.properties.ABBREVN || '';
        f.properties._c = POLITY[hash(n) % POLITY.length];
        const polys = f.geometry?.type === 'Polygon' ? [f.geometry.coordinates]
          : f.geometry?.type === 'MultiPolygon' ? f.geometry.coordinates : [];
        let best = null, ba = 0;
        for (const p of polys) { const a = ringArea(p[0]); if (a > ba) { ba = a; best = p[0]; } }
        if (n && best && ba > 0.5)
          labels.push({type: 'Feature', properties: {name: n, area: ba}, geometry: {type: 'Point', coordinates: ringCentroid(best)}});
      }
      return {fc, labels: {type: 'FeatureCollection', features: labels}};
    });
  }
  const b = await st.bordersCache[name];
  if (st.j?.borders !== name) return;
  map.getSource('borders').setData(b.fc);
  map.getSource('polity-labels').setData(b.labels);
}

/* era city names: the name valid in the journey year (Wikidata P1448 dates), hide cities founded later */
const OK_SCRIPT = /^[\p{Script=Latin}\p{Script=Cyrillic}\s'’.\-]+$/u;
let citiesP = null;
async function loadCities(y) {
  citiesP ??= fetch('data/cities.json').then(r => r.json()).catch(() => []);
  const C = await citiesP;
  const ok = n => (n.from == null || n.from <= y) && (n.to == null || n.to >= y) && (n.from != null || n.to != null) && OK_SCRIPT.test(n.n);
  const feats = [];
  for (const c of C) {
    const valid = c.names.filter(ok);
    const old = c.names.some(n => n.to != null && n.to >= y);
    if (c.founded != null && c.founded > y && !old) continue;
    const pick = valid.find(n => n.lang === 'ru') || valid.find(n => n.to != null);
    const name = pick ? pick.n : c.now;
    const p = {name, rank: c.rank};
    if (name !== c.now) p.now = c.now;
    feats.push({type: 'Feature', properties: p, geometry: {type: 'Point', coordinates: [c.lon, c.lat]}});
  }
  if (st.j?.year === y) map.getSource('cities')?.setData({type: 'FeatureCollection', features: feats});
}

async function openJourney(key, stopIdx = 0, title = false) {  // title: open the book's title page first
  stopPlay();
  const j = await fetch(`data/${key}.json`, {cache: 'no-cache'}).then(r => r.json());
  st.j = j; st.cur = -1; st.jkey = key; st.ev = {};
  // pictures of the expedition's ships (schooner "Vostok"…) also at the stops whose quotes name the ship
  const ships = (st.gloss || []).filter(t => t.scene && /^scene:ship-/.test(t.id) && (!t.journeys || t.journeys.includes(key)));
  j.stops.forEach(s => ships.forEach(t => { if (t.re.test((s.quotes || []).join(' ')))
    t.images.forEach(m => { if (!s.media.some(x => x.page === m.page)) s.media.push({...m, era: 'then', note: t.title}); }); }));
  j.year = +((j.years || '').match(/\d{3,4}/) || [1850])[0];
  loadCities(j.year);
  $('b-title').textContent = j.title_ru;
  $('b-by').textContent = `${j.author_ru} · ${j.years}`;
  $('b-docs').hidden = !(st.docs?.[j.journey || key]?.docs || []).length;
  st.about = null; $('b-about').hidden = true; st.places = new Set();
  fetch(`data/places/${j.journey || key}.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : []).catch(() => [])
    .then(ks => { if (st.j === j) { st.places = new Set(ks); if (st.cur >= 0) renderStop(st.cur); } });
  st.placeTags = {}; fetch(`data/places/${j.journey || key}.tags.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : {}).catch(() => ({}))
    .then(t => { if (st.j === j) { st.placeTags = t; if (st.cur >= 0) renderStop(st.cur); } });
  fetch(`data/about/${j.journey || key}.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null)
    .then(a => { if (a && st.j === j) { st.about = a; $('b-about').hidden = false; if (st.cur >= 0) renderStop(st.cur); if (title) showAbout(); } });
  $('b-borders').textContent = `карта ${j.borders.replace('world_', '')} г.` + (j.borders === 'world_1815' ? ' (ближайшая к 1852)' : '');

  // carry forward known dates so undated stops show "after <last date>"
  let lastDate = null;
  j.stops.forEach(s => { if (s.arrived) lastDate = s.arrived; s._after = s.arrived ? null : lastDate; });

  st.segs = []; st.ev = {};
  const feats = [];
  for (let i = 1; i < j.stops.length; i++) {
    const a = j.stops[i - 1], b = j.stops[i];
    // real leg geometry from the build (sea route through text waypoints), else a great circle
    const coords = smoothLine(b.leg?.length > 1 ? b.leg : gcLine([a.lon, a.lat], [b.lon, b.lat]), b.leg_how);
    let km = 0; const cum = [0];
    for (let k = 1; k < coords.length; k++) { km += gcDist(coords[k - 1], coords[k]); cum.push(km); }
    // a leg of several transports (by rail to the port, then the frigate): parts end at the point nearest to 'until'
    const parts = (b.leg_parts || []).map(p => { let best = 0, bd = Infinity;
      coords.forEach((c, m) => { const d = (c[0] - p.until[0]) ** 2 + (c[1] - p.until[1]) ** 2; if (d < bd) { bd = d; best = m; } });
      return {tr: p.tr, m: best, f: cum[best] / (km || 1)}; });
    st.segs.push({coords, tr: b.transport, km, cum, parts, vessel: b.mark || b.vessel, atStop: b.mark_stop});
    let m0 = 0;
    for (const p of parts) { feats.push({type: 'Feature', properties: {idx: i, tr: p.tr}, geometry: {type: 'LineString', coordinates: coords.slice(m0, p.m + 1)}}); m0 = p.m; }
    feats.push({type: 'Feature', properties: {idx: i, tr: b.transport}, geometry: {type: 'LineString', coordinates: coords.slice(m0)}});
  }
  map.getSource('route').setData({type: 'FeatureCollection', features: feats});
  $('pos').max = (j.stops.length - 1) * 100; drawTicks(j);
  loadBorders(j.borders);
  oldLayers();

  fitAll();
  buildList();
  setT(stopIdx, false);
  history.replaceState(null, '', `${location.pathname}${location.search}#${key}/${stopIdx}`);
}

function padding() {
  const narrow = innerWidth < 760, open = !$('story').classList.contains('collapsed');
  return narrow ? {top: 40, bottom: open ? innerHeight * 0.5 : 130, left: 30, right: 30}
                : {top: 60, bottom: 110, left: open ? $('story').offsetWidth + 40 : 60, right: $('list').hidden ? 80 : 400};
}
function fitAll() {
  const b = new maplibregl.LngLatBounds();
  st.j.stops.forEach(s => b.extend([s.lon, s.lat]));
  (st.j.waypoints || []).forEach(w => b.extend([w.lon, w.lat]));
  map.setPadding({top: 0, bottom: 0, left: 0, right: 0}); // fitBounds adds to the camera padding left by easeTo
  map.fitBounds(b, {padding: padding(), duration: reduceMotion ? 0 : 1200, maxZoom: 5});
}

/* ---------- position ---------- */
function setT(t, fromPlay) {
  const n = st.j.stops.length - 1;
  st.t = Math.max(0, Math.min(n, t));
  const i = Math.floor(st.t + 1e-6), f = st.t - i;
  $('pos').value = Math.round(st.t * 100); keepPos();

  let me = [st.j.stops[i].lon, st.j.stops[i].lat], partial = [], west = st.west, ns = null;
  if (f > 0.001 && i < n) {
    const a = along(st.segs[i], f);
    me = a.p; if (a.west != null) west = a.west; ns = a.ns; partial = [...st.segs[i].coords.slice(0, a.k), me];
  } else if (i < n) west = along(st.segs[i], 0.03).west ?? west;
  st.west = west; st.me = me;
  map.getSource('now').setData(partial.length > 1
    ? {type: 'Feature', properties: {}, geometry: {type: 'LineString', coordinates: partial}}
    : {type: 'FeatureCollection', features: []});
  // on the way: the leg's transport; standing at a stop: how he came there, and on foot in a town reached by land
  let tr = (f > 0.001 && i < n ? st.segs[i] : st.segs[i - 1] || st.segs[i])?.tr;
  if (f > 0.001 && i < n) { const p = (st.segs[i].parts || []).find(p => f <= p.f); if (p) tr = p.tr; }
  if (!(f > 0.001) && st.j.stops[i].kind === 'stay' && tr && tr !== 'water') tr = 'foot';
  const sg = f > 0.001 && i < n ? st.segs[i] : st.segs[i - 1] || st.segs[i];  // the book's own ship, also by event (storm, wreck, raft)
  setMe(me, tr, west, ns, (!(f > 0.001) && sg?.atStop) || sg?.vessel);
  const way = f > 0.02 && i < n ? i + 1 : null;  // between stops the panel tells what the book says about the way
  if (way !== st.way) renderLeg(way);
  if (fromPlay) followCam(false);

  if (i !== st.cur) {
    st.cur = i;
    const past = ['<=', ['get', 'idx'], i];
    for (const tr of TR) map.setFilter('route-' + tr, ['all', ['==', ['get', 'tr'], tr], past]);
    map.setFilter('route-future', ['>', ['get', 'idx'], i]);
    map.getSource('stops').setData({type: 'FeatureCollection', features: st.j.stops.map((s, k) => ({
      type: 'Feature', properties: {idx: k, name: s.name_then || s.name, ...(s.name_then && s.name_then !== s.name ? {now: s.name} : {}), state: k === i ? 2 : k < i ? 1 : 0},
      geometry: {type: 'Point', coordinates: [s.lon, s.lat]}}))});
    map.getSource('wps').setData({type: 'FeatureCollection', features: (st.j.waypoints || []).map((w, k) => ({
      type: 'Feature', properties: {k, past: w.after < i, interp: !!w.interp, name: w.name || ''},
      geometry: {type: 'Point', coordinates: [w.lon, w.lat]}}))});
    renderStop(i);
    markList(i);
    if ($('l-follow').checked && !fromPlay) flyToStop(i);
    history.replaceState(null, '', `${location.pathname}${location.search}#${st.j.journey}/${i}`);
    try { localStorage.setItem('ltsgo:stop:' + st.j.journey, i); } catch (e) {}  // where the reader stopped
  }
}

function smoothLine(c, how) {  // turns of a sea leg become arcs: keep the corner points, round each with a curve;
  // roads, rivers and lakes stay as built (thinning them to 5 km chords made straight lines and corners)
  if (/road|river|lake/.test(how || '') || c.length < 3 || c.length > 400 || c.some((p, k) => k && Math.abs(p[0] - c[k - 1][0]) > 90)) return c;
  const keep = new Array(c.length).fill(false); keep[0] = keep[c.length - 1] = true;
  (function dp(i, j) {  // Douglas-Peucker, about 5 km
    let m = -1, md = 0.05; const [x1, y1] = c[i], [x2, y2] = c[j], L = Math.hypot(x2 - x1, y2 - y1) || 1e-9;
    for (let k = i + 1; k < j; k++) { const d = Math.abs((x2 - x1) * (y1 - c[k][1]) - (x1 - c[k][0]) * (y2 - y1)) / L; if (d > md) { md = d; m = k; } }
    if (m > 0) { keep[m] = true; dp(i, m); dp(m, j); }
  })(0, c.length - 1);
  const v = c.filter((_, k) => keep[k]), o = [v[0]];
  for (let k = 1; k < v.length - 1; k++) {
    const P = v[k], A = v[k - 1], B = v[k + 1], la = Math.hypot(P[0] - A[0], P[1] - A[1]), lb = Math.hypot(B[0] - P[0], B[1] - P[1]);
    const d = Math.min(0.45 * la, 0.45 * lb, 2.5);  // the arc starts at most ~250 km before the corner
    if (d < 0.02) { o.push(P); continue; }
    const S = [P[0] + (A[0] - P[0]) * d / la, P[1] + (A[1] - P[1]) * d / la], E = [P[0] + (B[0] - P[0]) * d / lb, P[1] + (B[1] - P[1]) * d / lb];
    for (let n = 0; n <= 14; n++) { const t = n / 14, u = 1 - t; o.push([u * u * S[0] + 2 * u * t * P[0] + t * t * E[0], u * u * S[1] + 2 * u * t * P[1] + t * t * E[1]]); }
  }
  o.push(v[v.length - 1]);
  const out = [o[0]];  // long straight runs get points back, so the globe draws them along the sphere
  for (let k = 1; k < o.length; k++) { const p = o[k - 1], q = o[k], n = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 1.5); for (let m = 1; m <= n; m++) out.push([p[0] + (q[0] - p[0]) * m / n, p[1] + (q[1] - p[1]) * m / n]); }
  return out;
}
function zoomFor(i) {
  // close to the place: scaled by the shorter neighbouring leg, never farther than a region
  const s = st.segs, d = Math.min(s[i - 1]?.km || 1e9, s[i]?.km || 1e9);
  return Math.max(5.6, Math.min(9, 11 - Math.log2(Math.max(d < 1e9 ? d : 100, 10) / 12)));
}
function zoomLeg(i) {  // on the way: pull back only on long legs, and not far
  const km = st.segs[i]?.km || 0;
  return Math.max(4.2, 9.3 - Math.log2(Math.max(km, 20) / 45));
}
function flyToStop(i) {
  const s = st.j.stops[i];
  map.easeTo({center: [s.lon, s.lat], zoom: zoomFor(i), padding: padding(), duration: reduceMotion ? 0 : 1500,
              easing: x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2});
}
function along(seg, f) {  // the point at the share f of the leg's length, and whether the traveller heads west
  const c = seg.coords, cum = seg.cum, d = f * seg.km;
  let k = 1; while (k < cum.length - 1 && cum[k] < d) k++;
  const r = Math.max(0, Math.min(1, (d - cum[k - 1]) / (cum[k] - cum[k - 1] || 1))), p0 = c[k - 1], p1 = c[k];
  const a = c[Math.max(k - 6, 0)], b = c[Math.min(k + 6, c.length - 1)];
  const dx = (b[0] - a[0]) * Math.cos(p0[1] * Math.PI / 180), dy = b[1] - a[1];  // north/south when the way runs within ~30° of the meridian
  return {k, p: [p0[0] + (p1[0] - p0[0]) * r, p0[1] + (p1[1] - p0[1]) * r],
          west: (dx => Math.abs(dx) < 0.02 ? null : dx < 0)(b[0] - a[0]),
          ns: Math.abs(dy) > 1.7 * Math.abs(dx) && Math.abs(dy) > 0.02 ? (dy > 0 ? 'n' : 's') : null};
}
function followCam(snap) {  // while playing the camera glides after the traveller instead of jumping from stop to stop
  if (!$('l-follow').checked || !st.me) return;
  const n = st.j.stops.length - 1, i = Math.min(Math.floor(st.t + 1e-6), n), f = st.t - i, s = f * f * (3 - 2 * f);
  const z0 = zoomFor(i) + (zoomFor(Math.min(i + 1, n)) - zoomFor(i)) * s, zt = z0 - Math.max(0, z0 - zoomLeg(i)) * Math.sin(Math.PI * f), c = map.getCenter(), a = snap || reduceMotion ? 1 : 0.07;
  const dx = ((st.me[0] - c.lng + 540) % 360) - 180;
  map.jumpTo({center: [c.lng + dx * a, c.lat + (st.me[1] - c.lat) * a], zoom: map.getZoom() + (zt - map.getZoom()) * a * 0.6, padding: padding()});
}

/* ---------- panel ---------- */
function renderNews(i) {  // period newspapers and theme notes of this stop (proposals, not reviewed)
  const nd = st.news?.[st.j.journey || st.key] || {}, items = nd.stops?.[i] || [], themes = nd.themes?.[i] || [];
  const nw = $('s-news'); nw.replaceChildren(); $('s-news-box').hidden = !items.length;
  const link = (href, t) => { const a = el('a', {href, target: '_blank', rel: 'noopener'}, t); return a; };
  items.forEach((x, k) => {
    const d = el('div', {class: 'np'});
    d.append(el('b', {}, x.paper), el('small', {class: 'np-date'}, [pdate(x.date), x.place].filter(Boolean).join(' · ')));
    if (x.title) d.append(el('small', {class: 'np-title'}, x.title));
    if (x.image?.src) {
      const f = el('figure'), im = el('img', {src: x.image.src, alt: x.image.title || '', loading: 'lazy'});
      im.onerror = () => f.remove();
      f.append(im, el('figcaption', {}, [x.image.title, x.image.author, x.image.licence].filter(Boolean).join(' · ')));
      f.onclick = () => window.open(x.image.page, '_blank', 'noopener'); d.append(f);
    }
    if (x.summary) d.append(el('p', {}, x.summary));
    if (x.quote) d.append(el('q', {lang: x.lang || ''}, x.quote));
    if (x.tr) d.append(el('small', {class: 'np-tr'}, 'Перевод: ' + x.tr));
    (x.book || []).forEach(b => d.append(el('small', {class: 'np-book'}, `В книге (${b.para}): «${dash(b.quote)}»`)));
    const ln = el('small', {class: 'np-links'});
    if (x.scan) ln.append(link(x.scan, 'скан страницы'));
    if (x.item) { if (ln.childNodes.length) ln.append(' · '); ln.append(link(x.item, 'номер целиком')); }
    if (x.archive) ln.append(` · ${x.archive}`);
    d.append(ln);
    if (x.why) { const w = el('details', {class: 'np-why'}); w.append(el('summary', {}, 'как проверено'), el('small', {}, x.why)); d.append(w); }
    if (k < 3) nw.append(d);
    else { let more = nw.querySelector(':scope > details.np-more'); if (!more) { more = el('details', {class: 'np-more'}); more.append(el('summary', {}, `ещё ${items.length - 3} заметок`)); nw.append(more); } more.append(d); }
  });
  if (items.length) nw.append(el('small', {class: 'src'}, 'Цитаты дословно из распознанного текста (ошибки распознавания оставлены); подбор — предложение, редактор не смотрел.'));
  const tw = $('s-themes'); tw.replaceChildren(); $('s-themes-box').hidden = !themes.length;
  themes.forEach(t => {
    const d = el('details', {class: 'theme'});
    d.append(el('summary', {}, t.title_ru));
    if (t.background_ru) d.append(el('p', {}, t.background_ru));
    if ((t.book || []).length) { d.append(el('span', {class: 'th-h'}, 'В книге')); t.book.forEach(b => d.append(el('q', {}, `${dash(b.quote)} (${b.para})`))); }
    if ((t.facts || []).length) {
      d.append(el('span', {class: 'th-h'}, 'Факты с источниками'));
      const ul = el('ul'); t.facts.forEach(f => { const li = el('li', {}, f.text_ru + ' '); li.append(el('q', {lang: f.lang || ''}, f.quote), ' — ', link(f.url, f.source)); ul.append(li); }); d.append(ul);
    }
    if ((t.images || []).length) {
      const g = el('div', {class: 'th-imgs'});
      t.images.forEach(m => { const f = el('figure'), im = el('img', {src: m.src, alt: m.title, loading: 'lazy'}); im.onerror = () => f.remove();
        f.append(im, el('figcaption', {}, [m.title, m.author, m.date, m.licence].filter(Boolean).join(' · '))); f.onclick = () => window.open(m.url, '_blank', 'noopener'); g.append(f); });
      d.append(g);
    }
    if ((t.wikipedia || []).length) { const w = el('small', {class: 'np-links'}, 'Википедия: '); t.wikipedia.forEach((u, k) => { if (k) w.append(' · '); w.append(link(u, decodeURIComponent(u.split('/wiki/')[1] || u).replace(/_/g, ' '))); }); d.append(w); }
    d.append(el('small', {class: 'src'}, 'Предложение редактору, не проверено человеком. ' + (t.why || '')));
    tw.append(d);
  });
}
function el(tag, attrs = {}, text) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text != null) e.textContent = text;
  return e;
}
function legKm(km) { return km > 300 ? Math.round(km / 10) * 10 : Math.round(km); }
function renderLeg(k) {  // k = index of the stop the leg arrives at; null = back to the stop
  st.way = k;
  const box = $('leg'); box.hidden = k == null; $('stop').hidden = k != null;
  if (k == null) return;
  const a = st.j.stops[k - 1], b = st.j.stops[k], seg = st.segs[k - 1], pa = parseDate(a.arrived), pb = parseDate(b.arrived);
  box.replaceChildren(el('span', {class: 'eyebrow'}, `В пути · переход ${k} из ${st.j.stops.length - 1}`),
    el('h2', {}, `${a.name_then || a.name} → ${b.name_then || b.name}`));
  const dates = [pa && `из: ${fmt(pa)}`, pb && `прибытие: ${fmt(pb)}`].filter(Boolean).join(' · ');
  if (dates) box.append(el('div', {class: 'dates mono'}, dates + (pa?.d || pb?.d ? (Math.max(pa?.y || 0, pb?.y || 0) < 1582 ? ' (юл.)' : ' (ст. ст.)') : '')));
  box.append(el('div', {class: 'meta'}, [trText(b), `около ${legKm(seg.km)} км`, HOW[b.leg_how]].filter(Boolean).join(' · ')));
  const bk = backEl(b); if (bk) box.append(bk);
  const ex = b.on_way || [];
  if (ex.length) {
    box.append(el('span', {class: 'eyebrow'}, 'Что было в пути — по книге'));
    ex.forEach(e => { const q = el('blockquote', {}, dash(e.text)); const ev = legEvents(k).find(x => (x.parts || [x]).some(y => y.para === e.para && y.text === e.text)); if (ev) { q.style.cursor = 'pointer'; q.title = 'Что произошло'; q.onclick = () => showEventPage(ev); const t = e.why ? e.why[0].toUpperCase() + e.why.slice(1) : ev.title; if (t !== 'В пути') q.prepend(el('b', {class: 'evt'}, t)); } q.append(el('cite', {}, [e.para, e.heading].filter(Boolean).join(' · '))); box.append(q); });
    box.append(el('p', {class: 'note'}, 'Отрывки подобраны программой из текста книги между двумя стоянками, дословно; редактор их ещё не смотрел.'));
  } else box.append(el('p', {class: 'note'}, 'В книге этот переход отдельно не описан или отрывки ещё не подобраны.'));
  const wps = (st.j.waypoints || []).map((w, n) => ({...w, k: n})).filter(w => w.after === k - 1);
  if (wps.length) {
    const wy = el('div', {class: 'way'}); wy.append(el('span', {class: 'eyebrow'}, wps.some(w => w.name) ? `Мимо чего идёт путь (${wps.length})` : `Точки пути по тексту (${wps.length})`));
    wps.forEach(w => { const x = el('button', {type: 'button'}); x.append(el('b', {}, w.name || wpHead(w)), w.name ? el('span', {}, firstSentence(w.text)) : el('q', {}, w.quote_tr || w.quote)); x.onclick = () => showWp(w.k, true); wy.append(x); });
    box.append(wy);
  }
  const nav = el('div', {class: 'legnav'}), go = (t, f) => { const x = el('button', {type: 'button'}, t); x.onclick = f; nav.append(x); };
  go(`← ${a.name}`, () => { stopPlay(); renderLeg(null); setT(k - 1, false); });
  go(`${b.name} →`, () => { stopPlay(); renderLeg(null); setT(k, false); });
  box.append(nav); box.scrollIntoView?.({block: 'nearest'});
}
// the book itself turns back here (a storm, a promise): said aloud, or it looks like a mistake of the map
function backEl(s) {
  if (!s.back) return null;
  const p = el('p', {class: 'back'}); p.append(el('b', {}, '↩ Возвращение. '), s.back.text, ' ', el('cite', {}, s.back.para || '')); return p;
}
// today's name of the place and its country: «Сегодня: Клайпеда, Литва»; the Odyssey's places only «вероятно»
function modernText(m) {
  const c = m.country || [], nm = m.name || '';
  const where = !c.length || (c.length === 1 && c[0] === nm) ? nm : c.length === 1 ? `${nm}, ${c[0]}` : `${nm} (${c.join(', ')})`;
  return (m.approx ? 'Сегодня, вероятно: ' : 'Сегодня: ') + where;
}
function renderStop(i) {
  const s = st.j.stops[i], n = st.j.stops.length;
  $('s-n').textContent = `Остановка ${i + 1} из ${n}`;
  $('s-name').textContent = s.name_then && !s.name.includes(s.name_then) ? `${s.name_then} (${s.name})` : s.name;
  $('pos-lbl').textContent = `${i + 1} / ${n}`;
  const mo = $('s-modern'); mo.hidden = !s.modern; if (s.modern) mo.textContent = modernText(s.modern);

  const p = parseDate(s.arrived);
  if (p) {
    $('s-jul').textContent = fmt(p) + (p.d ? p.y < 1582 ? ' (юлианский календарь)' : ' (ст. ст.)' : '') + (s.departed ? `, выехали ${fmt(parseDate(s.departed))}` : '');
    const g = toGreg(p);
    $('s-greg').textContent = g ? fmt(g) + (p.y < 1582 ? ' по нынешнему календарю' : ' (н. ст.)') : '';
  } else {
    const a = parseDate(s._after);
    $('s-jul').textContent = a ? `после: ${fmt(a)}` : 'дата не указана';
    $('s-greg').textContent = '';
  }
  if (s.date_in_text) $('s-greg').textContent += ($('s-greg').textContent ? ' · ' : '') + (s.date_in_text_tr ? `в тексте: «${s.date_in_text_tr}» (${s.date_in_text}; перевод наш)` : `в тексте: «${s.date_in_text}»`);

  const [lbl, cls] = STATUS[s.status] || [s.status || '—', 'c-unk'];
  $('s-status').textContent = lbl; $('s-status').className = 'chip ' + cls;
  $('s-tr').textContent = i === 0 ? 'начало пути' : s.leg_parts ? trText(s) : (TR_RU[s.transport] || s.transport) +
    (s.transport_text && !/^[a-z _-]+$/i.test(s.transport_text) && s.transport_text !== TR_RU[s.transport] ? ` · ${s.transport_text}` : '');
  $('stop').querySelectorAll(':scope .back').forEach(x => x.remove());
  const bk = backEl(s); if (bk) $('s-tr').parentElement.after(bk);
  $('s-letter').textContent = s.heading ? `Глава: ${s.heading}` : '';

  const hero = $('s-hero'), hk = s.media.findIndex(m => m.era !== 'now'), hm = s.media[hk < 0 ? 0 : hk];
  hero.replaceChildren(); hero.hidden = true;  // pictures in the panel are small tiles only; they open large over the map
  if (i === 0 && hm) {  // only at the start: the first picture large (the ship or the town of departure), elsewhere tiles only
    const b = el('button', {type: 'button', title: 'Развернуть на месте карты'}), img = el('img', {src: hm.src, alt: hm.title || s.name});
    img.onerror = () => { hero.hidden = true; }; hero.hidden = false;
    b.append(img); b.onclick = () => showImage(i, Math.max(hk, 0));
    hero.append(b, el('figcaption', {}, [hm.title, hm.author, hm.year, hm.licence].filter(Boolean).join(' · ')));
  }

  const q = $('s-quotes'); q.replaceChildren();
  if (s.passages) s.passages.forEach(x => q.append(passageEl(x)));
  else s.quotes.forEach(t => q.append(el('blockquote', {}, t)));

  const pp = $('s-people'); pp.replaceChildren();
  $('s-people-box').hidden = !s.people.length;
  s.people.forEach(x => {  // a card per person; opens the person page in the stage
    const pr = st.people?.[x.key], b = el('button', {type: 'button', class: pr ? 'has' : ''});
    const ph = pr?.portrait ? el('img', {class: 'ph', src: commonsImg(pr.portrait, 120), alt: '', loading: 'lazy'})
                            : el('span', {class: 'ph'}, (x.name.replace(/\s*\(.*?\)/g, '').trim().split(' ').pop() || '?')[0]);
    b.append(ph, el('b', {}, pr?.name || x.name),
             el('small', {}, pr ? [pr.years, 'своя страница'].filter(Boolean).join(' · ') : 'страница ещё не собрана'));
    if (x.quote) {  // why this person is here: the sentence of the book that mentions them at this stop
      const q = el('q', {}); if (x.quote_tr) q.textContent = x.quote_tr; else markName(q, dash(x.quote), x.surface);
      b.append(q, el('cite', {}, x.para || ''));
    }
    b.onclick = () => showPerson(x);
    pp.append(b);
  });

  const sc = $('s-scenes'), scenes = (st.scenes?.[st.j.journey || st.key]?.[s.key] || []).filter(x => x.passage == null || x.passage === s.passage);
  const oms = oldMapsAt(i);
  sc.replaceChildren(); $('s-scenes-box').hidden = !scenes.length && !oms.length;
  oms.forEach(m => {  // an old printed map of these parts: the stop and the road drawn on the sheet
    const b = el('button', {type: 'button'});
    b.append(el('b', {}, `${m.short}`), el('small', {}, `где здесь ${s.name_then || s.name} — на листе ${m.year} года`));
    b.onclick = () => showOldMap(m, i);
    sc.append(b);
  });
  const tb = $('s-talks'), talks = (st.about?.talks || []).map((t, k) => [t, k]).filter(([t]) => t.stop_i === i);
  tb.replaceChildren(); $('s-talks-box').hidden = !talks.length;
  talks.forEach(([t, k]) => {  // a conversation held here: its title, the best line, opens the whole talk
    const b = el('button', {type: 'button'});
    b.append(el('b', {}, t.title || t.name), el('q', {}, dash(t.best_line?.quote || '')), el('small', {}, 'весь разговор и что он значит сегодня →'));
    b.onclick = () => showTalk(k, () => { closeStage(); });
    tb.append(b);
  });
  scenes.forEach(x => {
    const b = el('button', {type: 'button'});
    b.append(el('b', {}, x.title), el('small', {}, x.sub || ''));
    b.onclick = () => showScene(x);
    sc.append(b);
  });
  const dc = $('s-docs'), docs = (st.docs?.[st.j.journey || st.key]?.stops?.[s.key] || []).filter(x => x.passage == null || x.passage === s.passage);
  dc.replaceChildren(); $('s-docs-box').hidden = !docs.length;
  docs.forEach(x => {  // a report of a participant that speaks of this place: its sentence, opens the full text
    const d = docCard(x.id), b = el('button', {type: 'button'});
    b.append(el('b', {}, d?.short || x.id), el('small', {}, d?.published || ''));
    if (x.note) b.append(el('small', {class: 'why'}, x.note));
    if (x.quote) b.append(el('q', {}, x.quote), el('cite', {}, x.quote_from ? `из документа: ${x.quote_from}` : 'из этого документа'));
    b.onclick = () => showDoc(x.id, x.p);
    dc.append(b);
  });
  const av = $('s-avv'), avd = st.avv?.[st.j.journey || st.key], ae = avd?.stops?.[i] || [];
  av.replaceChildren(); $('s-avv-box').hidden = !ae.length;
  ae.forEach((x, k) => {  // his entries of these days: date, his words, his page; Goncharov's words the commentators tied them to
    const d = el('div', {class: 'avv'});
    d.append(el('b', {}, x.date || 'дата не указана'));
    x.quotes.forEach(q => d.append(el('q', {}, q)));
    d.append(el('cite', {}, `Аввакум, дневник, с. ${x.avv_page}`));
    if (x.lemma) d.append(el('small', {class: 'gon'}, `У Гончарова${x.para ? ' (§ ' + x.para + ')' : ''}: «${x.lemma.replace(/^\.\.\.|\.\.\.$/g, '').replace(/\s*~\s*/g, ' … ')}»`));
    if (k < 3) av.append(d);
    else { let more = av.querySelector('details'); if (!more) { more = el('details', {}); more.append(el('summary', {}, `ещё ${ae.length - 3} записей`)); av.append(more); } more.append(d); }
  });
  if (ae.length) av.append(el('small', {class: 'src'}, avd.source + '. Дневник не проверен с изданием; выписки — предложение.'));
  renderNews(i);
  if (st.stageStop != null && st.stageStop !== i) closeStage();

  // text waypoints on the way to the next stop
  const wy = $('s-way'), next = (st.j.waypoints || []).map((w, k) => ({...w, k})).filter(w => w.after === i);
  wy.replaceChildren(); wy.hidden = !next.length;
  if (next.length) {
    wy.append(el('span', {class: 'eyebrow'}, next.some(w => w.name) ? `По дороге дальше: острова и берега (${next.length})` : `В пути — по тексту (${next.length})`));
    next.forEach(w => {
      const b = el('button', {type: 'button'});
      b.append(el('b', {}, w.name || wpHead(w)), w.name ? el('span', {}, firstSentence(w.text)) : el('q', {}, w.quote_tr || w.quote));
      b.onclick = () => showWp(w.k, true);
      wy.append(b);
    });
  }

  const md = $('s-media'); md.replaceChildren();
  $('s-media-box').hidden = !s.media.length;
  s.media.forEach((m, k) => {
    const fig = el('figure'), a = el('button', {type: 'button', title: 'Развернуть на месте карты'});
    const img = el('img', {src: m.src, alt: m.title || s.name, loading: 'lazy'});
    img.onerror = () => fig.remove();
    a.append(img); fig.onclick = () => showImage(i, k);
    const cap = el('figcaption');
    if (m.title) cap.append(el('i', {}, m.title));
    cap.append(el('b', {}, [m.author, m.year].filter(Boolean).join(', ') || 'автор не указан'), ` · ${m.licence}`);
    fig.append(a, cap); md.append(fig);
  });

  const pb = $('s-place'); pb.hidden = false; pb.replaceChildren();  // the place card comes first: the page of the place in that year
  const yr = s.city?.year || (s.arrived || '').slice(0, 4);
  const ph = s.media.find(m => m.era !== 'now') || s.media[0], txt = el('div', {class: 'tx'});
  txt.append(el('span', {class: 'eyebrow'}, 'Место'), el('b', {}, `${s.name_then || s.name}${yr ? ` в ${yr} году` : ''}`),
    el('small', {}, st.placeTags?.[s.key] || s.city?.kind_then || s.city?.summary_ru?.split('. ')[0] || 'факты, изображения, люди'),
    el('span', {class: 'go'}, st.places?.has(s.key) && !yr ? 'Кто здесь живёт, где это на самом деле, что смотреть →' : 'Чем знаменито, чем опасно, что смотреть →'));
  if (ph) { const g = el('img', {class: 'ph', src: ph.src, alt: '', loading: 'lazy'}); g.onerror = () => g.remove(); pb.append(g); }
  pb.append(txt);
  pb.onclick = () => showPlace(i);
  const ev = $('s-ev'); ev.replaceChildren();  // the great events this stop belongs to, right under the place
  evList().filter(e => e.stops.includes(i)).forEach(e => ev.append(evButton(e, `${e.period || ''} · событие эпохи →`)));
  const ct = $('s-city'), c = s.city; ct.replaceChildren(); ct.hidden = !c;
  if (c) {  // the place in the year of the journey (agents' proposals, every fact with a source and a quote)
    const eh = el('span', {class: 'eyebrow'}, `Место в ${c.year} году `);
    eh.append(el('span', {class: 'chip c-unk', title: 'Собрано по открытым источникам, редактор ещё не утвердил'}, 'предложение'));
    ct.append(eh);
    const head = [c.kind_then, c.state_then].filter(Boolean).join(' · ');
    if (head) ct.append(el('b', {}, head));
    const pop = c.population_then;
    const dl = [[c.ruler_then, 'Власть'], [pop?.value && `${pop.approx ? 'около ' : ''}${pop.value.toLocaleString('ru-RU')} жителей (${pop.year})`, 'Население']].filter(x => x[0]);
    if (dl.length) ct.append(el('p', {class: 'kv'}, dl.map(([v, k]) => `${k}: ${v}`).join(' · ')));
    ct.append(el('p', {}, c.summary_ru));
    const det = el('details'), ol = el('ol');
    det.append(el('summary', {}, `Источники (${c.facts.length})`), ol);
    c.facts.forEach(f => {
      const li = el('li', {}, f.text_ru + ' ');
      li.append(el('a', {href: f.source_url, target: '_blank', rel: 'noopener', title: f.quote || ''}, f.source_title || 'источник'));
      ol.append(li);
    });
    ct.append(det);
    if (c.wiki_url) ct.append(el('a', {href: c.wiki_url, target: '_blank', rel: 'noopener'}, 'Статья в Википедии'));
  }

  const nw = $('s-now'); nw.replaceChildren(); nw.hidden = !s.now?.length;
  if (s.now?.length) {
    nw.append(el('span', {class: 'eyebrow'}, 'Сегодня' + (PRES[s.preservation] ? ' · ' + PRES[s.preservation] : '')));
    s.now.forEach(f => {
      const [lbl, cls] = STATUS[f.status] || [f.status || '—', 'c-unk'];
      const pEl = el('p', {}, f.value + ' ');
      pEl.append(el('span', {class: 'chip ' + cls}, lbl), ' ',
                 el('a', {href: f.source_url, target: '_blank', rel: 'noopener', title: f.quote || ''}, f.source_title || 'источник'));
      nw.append(pEl);
    });
  }

  $('s-note').hidden = !s.note; $('s-note').textContent = s.note ? `Примечание базы: ${s.note}` : '';
}

function markName(node, text, surface) {  // the quote with the name as written in the book in bold
  const k = surface ? text.indexOf(surface) : -1;
  if (k < 0) { node.textContent = text; return; }
  node.append(text.slice(0, k), el('b', {}, surface), text.slice(k + surface.length));
}

/* ---------- a book in its original language: the translation, the original, a voice reading it ---------- */
const voice = {el: null, btn: null, node: null, a: null, raf: 0};
const mmss = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
function voiceStop() {
  cancelAnimationFrame(voice.raf); voice.el?.pause();
  if (voice.btn) { voice.btn.textContent = voice.btn.dataset.t; voice.btn.setAttribute('aria-pressed', 'false'); }
  voice.node?.querySelectorAll('.on').forEach(x => x.classList.remove('on'));
  voice.btn = voice.node = voice.a = null;
}
function voicePlay(a, btn, node) {
  const same = voice.btn === btn; voiceStop(); if (same) return;
  voice.el ??= new Audio(); const au = voice.el, fail = () => { if (voice.btn === btn) { voiceStop(); btn.textContent = 'Запись не открылась — попробовать ещё раз'; } };
  Object.assign(voice, {btn, node, a}); btn.textContent = 'Загрузка записи…'; btn.setAttribute('aria-pressed', 'true');
  const det = node.querySelector('details'); if (det) det.open = true;
  const lines = [...node.querySelectorAll('.orig i')], tr = [...node.querySelectorAll('.tr-t i')], twin = tr.length === lines.length;
  let at = -1;
  const follow = () => {
    if (voice.btn !== btn) return;
    if (!node.isConnected || au.currentTime >= a.to - .05 || au.ended) return voiceStop();
    if (!au.paused && !au.seeking && au.readyState > 2) btn.textContent = `■ Остановить · ${mmss(Math.max(0, a.to - au.currentTime))}`;
    const k = a.v.findLastIndex(x => x <= au.currentTime + .1);
    if (k !== at) { lines[at]?.classList.remove('on'); tr[at]?.classList.remove('on'); at = k; lines[k]?.classList.add('on'); if (twin) tr[k]?.classList.add('on'); }
    voice.raf = requestAnimationFrame(follow);
  };
  const go = () => { if (voice.btn !== btn) return; au.currentTime = a.from; au.play().then(follow, fail); };
  au.onerror = fail;
  au.ontimeupdate = () => { if (voice.btn === btn && au.currentTime >= a.to) voiceStop(); };  // a hidden tab draws no frames
  if (au.src === a.src && au.readyState > 0) go(); else { au.onloadedmetadata = go; au.src = a.src; au.load(); }
}
function passageEl(x, surface) {  // x: {title, para, orig, tr, by, lang, audio}; verses stay verses, the translation comes first
  const d = el('div', {class: 'psg'}), verses = (cls, t, lang) => { const b = el('blockquote', {class: cls, lang}); t.split('\n').forEach(l => b.append(el('i', {}, l), '\n')); return b; };
  if (x.title) d.append(el('h4', {}, x.title));
  d.append(verses('tr-t', x.tr, 'ru'), el('cite', {}, [x.para, x.by].filter(Boolean).join(' · ')));
  if (x.audio) {
    const t = `▶ Слушать на древнегреческом · ${mmss(x.audio.to - x.audio.from)}`, b = el('button', {type: 'button', class: 'listen', 'aria-pressed': 'false'}, t);
    b.dataset.t = t; b.onclick = () => voicePlay(x.audio, b, d); d.append(b);
  }
  const det = el('details'), o = verses('orig', x.orig, x.lang);
  det.append(el('summary', {}, 'Оригинал'), o);
  if (x.audio) { const c = el('cite', {}, `Читает ${x.audio.by}${x.audio.accent ? `, ${x.audio.accent}` : ''} · `); c.append(el('a', {href: x.audio.page, target: '_blank', rel: 'noopener'}, x.audio.source), ' · общественное достояние'); det.append(c); }
  d.append(det); return d;
}
const personPassage = x => ({para: x.para, orig: x.quote, tr: x.quote_tr, by: x.quote_by, lang: x.quote_lang, audio: x.audio});

/* ---------- stage: person page, engraving, stop map — opens where the map is ---------- */
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const commonsImg = (u, w) => /commons\.wikimedia\.org\/wiki\/File:/.test(u || '')
  ? 'https://commons.wikimedia.org/wiki/Special:FilePath/' + u.split('File:')[1] + '?width=' + w : u;
const KIND_RU = {painting: 'картина', photo: 'фотография', lithograph: 'литография', engraving: 'гравюра', map: 'карта',
  drawing: 'рисунок', print: 'эстамп', watercolor: 'акварель', watercolour: 'акварель'};
const MON_G = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
const ymd = s => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ''); return m ? [+m[3], MON_G[m[2] - 1], m[1]] : null; };
const dual = (j, g) => { const a = ymd(j), b = ymd(g);  // 4 (16) декабря 1809
  if (!a || !b) return g || j || '';
  if (a[2] !== b[2]) return `${a.join(' ')} (${b.join(' ')})`;
  return a[1] === b[1] ? `${a[0]} (${b[0]}) ${b[1]} ${b[2]}` : `${a[0]} ${a[1]} (${b[0]} ${b[1]}) ${b[2]}`; };
const pdate = d => d ? [d.julian && d.julian !== d.gregorian ? dual(d.julian, d.gregorian) : (ymd(d.gregorian) || []).join(' ') || d.gregorian
  || (d.as_given ? `${(ymd(d.as_given) || [d.as_given]).join(' ')} (стиль в источнике не указан)` : d.text || d.year), d.place].filter(Boolean).join(', ') : '';
const refs = s => (s || []).map(n => `<sup><a href="#" data-src="${+n}">[${+n}]</a></sup>`).join('');
const paras = t => esc(t).split(/\n\s*\n|\n/).filter(Boolean).map(x => `<p>${x}</p>`);
const withRefs = (t, src) => { const p = paras(t); if (p.length) p[p.length - 1] = p[p.length - 1].replace(/<\/p>$/, refs(src) + '</p>'); return p.join(''); };
const dash = t => String(t || '').replace(/ -- /g, ' — ');

function openStage(kind, node) {
  stopPlay(); closeArrive();
  $('stage-kind').textContent = kind; $('stage-body').replaceChildren(node); $('stage-body').scrollTop = 0;
  $('stage').hidden = false; st.stageStop = st.cur;
  if ($('story').classList.contains('collapsed') && innerWidth >= 760) togglePanel(true);
}
function closeStage() {
  if ($('stage').hidden) return;
  $('stage').hidden = true; $('stage-body').replaceChildren(); st.stageStop = null;
}
$('stage-close').onclick = closeStage;
$('stage-body').addEventListener('click', e => {
  const a = e.target.closest('a[data-src]'); if (!a) return;
  e.preventDefault();
  const d = $('stage-body').querySelector('details'); if (d) d.open = true;
  $('stage-body').querySelector(`#src-${a.dataset.src}`)?.scrollIntoView({block: 'center'});
});

function personTalks(box, key) {  // conversations of the traveller with this person, word for word
  talksOf(key).forEach(([t, k]) => {
    const d = el('div', {class: 'talk-in'});
    d.innerHTML = `<h3>${esc(t.title || 'Разговор')}</h3><p class="sub">${esc([t.place, t.date_in_text].filter(Boolean).join(' · '))}</p>${t.why_went ? `<p>${esc(t.why_went)}</p>` : ''}${talkBody(t)}`;
    box.append(d);
  });
}
function personExtras(box, key, p) {  // what else we hold on this person: every mention in the book, reports and writings
  const jk = st.j.journey || st.key, same = k => k === key || st.people?.[k]?.key === key;
  const wd = new Set((p?.works || []).map(w => w.doc).filter(Boolean));
  const docs = (st.docs?.[jk]?.docs || []).filter(d => (d.person && same(d.person)) || wd.has(d.id)), have = new Set(docs.map(d => d.id));
  const works = (p?.works || []).filter(w => !(w.doc && have.has(w.doc)));
  if (docs.length || works.length) {
    box.append(el('h3', {}, 'Рапорты и сочинения'));
    const list = el('div', {class: 'scenes docs'});
    docs.forEach(d => {
      const b = el('button', {type: 'button'});
      b.append(el('b', {}, d.short), el('small', {}, `${d.published} · полный текст у нас`));
      b.onclick = () => showDoc(d.id); list.append(b);
    });
    box.append(list);
    if (works.length) {
      const ul = el('ul');
      works.forEach(w => {
        const li = el('li');
        li.append(w.url ? el('a', {href: w.url, target: '_blank', rel: 'noopener'}, w.title) : w.title, [w.year, w.published].filter(Boolean).length ? ` — ${[w.published, w.year].filter(Boolean).join(', ')}` : '');
        ul.append(li);
      });
      box.append(ul);
    }
  }
  const evs = evList().filter(e => e.people.some(same));
  if (evs.length) { box.append(el('h3', {}, 'События эпохи')); const l = el('div', {class: 'scenes docs'}); evs.forEach(e => l.append(evButton(e))); box.append(l); }
  const ms = [];
  st.j.stops.forEach((s, i) => s.people.filter(y => same(y.key) && y.quote).forEach(y => ms.push({i, stop: s.name, text: y.quote, para: y.para, surface: y.surface, x: y})));
  const seen = new Set(ms.map(m => m.para));
  (p?.mentions || []).filter(m => m.text && !seen.has(m.para)).forEach(m => ms.push({stop: m.about || '', text: m.text, para: m.para}));
  if (ms.length) {
    box.append(el('h3', {}, `Упоминания в книге (${ms.length})`));
    ms.forEach(m => {
      const d = el('div', {class: 'ep men'}), q = el('blockquote');
      if (m.i != null) { const b = el('button', {type: 'button', class: 'where'}, `${m.stop} →`); b.onclick = () => { closeStage(); setT(m.i, false); }; d.append(b); }
      else if (m.stop) d.append(el('span', {class: 'where'}, m.stop));
      if (m.x?.quote_tr) { d.append(passageEl(personPassage(m.x))); box.append(d); return; }
      markName(q, dash(m.text), m.surface); q.append(el('cite', {}, m.para || '')); d.append(q); box.append(d);
    });
  }
}
async function showPerson(x) {
  const box = el('div', {class: 'pg'});
  const wiki = x.wikidata && st.wiki?.[x.wikidata];
  if (st.people?.[x.key]) x = {...x, key: st.people[x.key].key};
  if (!st.people?.[x.key]) {  // no own page yet: say so, link to Wikipedia (never Wikidata)
    box.innerHTML = `<h1>${esc(x.name)}</h1><p class="sub">${x.stop ? `Упоминается в книге, впервые — ${esc(x.stop)}` : "Участник этой стоянки по тексту книги"}</p>
      ${x.quote && !x.quote_tr ? `<blockquote>${esc(dash(x.quote))}<cite>${esc(x.para || '')}</cite></blockquote>` : ''}
      <p>Своя страница об этом человеке ещё не собрана.</p>
      ${wiki ? `<p><a href="${esc(wiki)}" target="_blank" rel="noopener">Статья в Википедии</a></p>` : ''}`;
    personTalks(box, x.key); personExtras(box, x.key, null);
    return openStage('Участник', box);
  }
  box.innerHTML = '<p class="sub">Загрузка…</p>'; openStage('Участник', box);
  const p = await fetch(`data/people/${x.key}.json`, {cache: 'no-cache'}).then(r => r.json()).catch(() => null);
  if (!p || $('stage').hidden) return;
  for (const k of ['born', 'died']) if (p[k] && !pdate(p[k])) p[k] = null;
  const pt = p.portrait, ptSrc = pt && (/^https?:/.test(pt.source || '') ? pt.source : pt.url);
  const sec = (t, html) => html ? `<h3>${t}</h3>${html}` : '';
  const list = (arr, f) => arr?.length ? `<ul>${arr.map(f).join('')}</ul>` : '';
  const role = p.role_text?.text ? withRefs(p.role_text.text, p.role_text.src)
    : list(p.role, r => `<li>${esc(r.text)}${refs(r.src)}</li>`);
  const eps = (p.episodes || []).map(e => `<div class="ep"><span class="where">${esc([e.stop, e.date].filter(Boolean).join(' · '))}</span>
      <h4>${esc(e.title)}</h4>${paras(e.text).join('')}
      ${e.quote ? `<blockquote>«${esc(dash(e.quote))}»<cite>${esc(e.para || e.from || '')}${e.checked === false ? ' · <span class="warn">цитата не найдена в тексте</span>' : e.checked === null ? ' · <span class="warn">по источнику, с текстом не сверено</span>' : ''}${e.doc && !e.para ? ` · <a href="#" data-doc="${esc(e.doc)}">открыть документ</a>` : ''}</cite></blockquote>` : ''}</div>`).join('')
    || (p.book_quotes || []).map((q, k) => q.tr ? `<div class="ep" data-psg="${k}"></div>` : `<div class="ep"><span class="where">${esc(q.why || '')}</span>
      <blockquote>«${esc(dash(q.text))}»<cite>${esc(q.para || '')}</cite></blockquote></div>`).join('');
  const bio = (p.bio || []).map(b => `<h4>${esc(b.title)}${b.years ? ` <cite>${esc(b.years)}</cite>` : ''}</h4>${withRefs(b.text, b.src)}`).join('')
    || list(p.life, r => `<li><b>${esc(r.years || '')}</b> ${esc(r.text)}${refs(r.src)}</li>`);
  box.innerHTML = `<div class="hero">
    ${pt?.url ? `<figure><img src="${esc(commonsImg(pt.url, 480))}" alt="${esc(p.name)}">
      <figcaption>${esc([pt.author, pt.license].filter(Boolean).join(' · '))} · <a href="${esc(ptSrc)}" target="_blank" rel="noopener">источник</a></figcaption></figure>` : '<span></span>'}
    <div><h1>${esc(p.name)}</h1>
      <p class="sub">${(p.also || []).map(esc).join(' · ')}</p>
      <p class="lead">${esc(p.lead)}</p>
      <dl>${p.born ? `<dt>Родился</dt><dd>${esc(pdate(p.born))}</dd>` : ''}${p.died ? `<dt>Умер</dt><dd>${esc(pdate(p.died))}</dd>` : ''}
      ${p.wiki_best ? `<dt>Ещё</dt><dd><a href="${esc(p.wiki_best)}" target="_blank" rel="noopener">статья в Википедии</a></dd>` : ''}</dl></div></div>
    ${sec(esc(p.role_title || st.about?.role_title || 'В экспедиции'), role)}
    ${sec('Характер', p.character?.text ? withRefs(p.character.text, p.character.src) : '')}
    ${sec('В книге и документах', eps)}
    ${sec('Любопытное', list(p.facts, r => `<li>${esc(r.text)}${refs(r.src)}</li>`))}
    ${sec('Жизнь', bio)}
    ${sec('След в истории', list(p.in_history, r => `<li>${esc(r.text)}${refs(r.src)}</li>`))}
    ${sec('В литературе', list(p.in_literature, r => `<li>${esc(r.text)}${refs(r.src)}</li>`))}
    ${sec('Расхождения в источниках', (p.disputed || []).map(d => `<div class="disp">${esc(d.text)}<br>${(d.versions || []).map(esc).join('<br>')}</div>`).join(''))}
    <details><summary>Источники (${(p.sources || []).length})</summary><ol class="srcs">${(p.sources || []).map(s =>
      `<li id="src-${+s.n}" value="${+s.n}">${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : esc(s.title)} <cite>${esc(s.lang || '')}</cite></li>`).join('')}</ol></details>`;
  box.querySelectorAll('a[data-doc]').forEach(a => { a.onclick = ev => { ev.preventDefault(); showDoc(a.dataset.doc); }; });
  box.querySelectorAll('[data-psg]').forEach(d => { const q = p.book_quotes[+d.dataset.psg]; d.append(passageEl({...q, orig: q.text, title: q.why})); });
  const tail = el('div'); personExtras(tail, x.key, p);
  box.querySelector('details').before(...tail.childNodes);
  const tk = el('div'); personTalks(tk, x.key);  // the conversation goes high, right after who he was to the traveller
  const at = [...box.querySelectorAll(':scope > h3')].find(h => !/^(В экспедиции|В путешествии|Характер)/.test(h.textContent) && h.textContent !== st.about?.role_title && h.textContent !== p.role_title) || box.querySelector('details');
  if (tk.childNodes.length) at.before(...tk.childNodes);
}

// inns, hotels and coffee houses of the book at this stop, and what became of the house (crawl/out/inns -> enrich_stops.py)
const INN_USE = {stayed: 'жил', dined: 'обедал', visited: 'заходил', stopped: 'останавливался', mentioned: 'упоминает', refused: 'не остановился'};
function innsHtml(s) {
  if (!(s.inns || []).length) return '';
  const who = st.about?.traveller || (st.jkey === 'goncharov-1852' ? 'Гончаров' : 'Карамзин');
  return `<h3>Путешественнику того времени: где ${esc(who)} жил и ел</h3>${s.inns.map(x => {
    const t = x.today || {}, f = t.fate && t.fate !== 'не установлено' ? t.fate : '';
    const cls = /сохранил|работает/.test(f) ? 'ok' : /снес|разруш/.test(f) ? 'gone' : '';
    const src = (t.sources || []).filter(y => y.url !== t.wiki).slice(0, 3);
    return `<div class="inn"><b>${esc(x.name ? `«${x.name}»` : x.kind[0].toUpperCase() + x.kind.slice(1))}</b><span class="k">${esc([x.name ? x.kind : '', INN_USE[x.use] || ''].filter(Boolean).join(' · '))}</span>
      <blockquote>«${esc(dash(x.quote))}»<cite>${esc(x.para || '')}</cite></blockquote>
      ${t.then_address ? `<p><b>Тогда:</b> ${esc(t.then_address)}${t.then_approx ? ' (примерно)' : ''}</p>` : x.hint ? `<p><b>Где:</b> ${esc(x.hint)}</p>` : ''}
      ${f ? `<p><span class="fate ${cls}">${esc(f)}</span>${esc([t.today_what, t.today_address].filter(Boolean).join('; '))}</p>` : t.fate ? '<p class="sub">Что стало со зданием, установить не удалось.</p>' : ''}
      ${t.wiki || src.length ? `<p class="sub">${t.wiki ? `<a href="${esc(t.wiki)}" target="_blank" rel="noopener">Википедия</a> ` : ''}${src.map((y, k) => `<a href="${esc(y.url)}" target="_blank" rel="noopener" title="${esc(y.quote)}">источник ${k + 1}</a>`).join(' ')}${t.status === 'unverified' ? ' · не проверено' : ''}</p>` : ''}
    </div>`; }).join('')}<p class="sub">Найдено в тексте книги; что стало с домами — по открытым источникам, предложение редактору.</p>`;
}
async function showPlace(i) {  // the full page of a place in the year of the visit: facts, all images, the book, people, today
  const s = st.j.stops[i], c = s.city, jk = st.j.journey || st.key;
  const box = el('div', {class: 'pg place'});
  box.innerHTML = '<p class="sub">Загрузка…</p>'; openStage('Место', box);
  const p = st.places?.has(s.key) ? await fetch(`data/places/${jk}/${s.key}.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null) : null;
  if (!box.isConnected) return;
  const year = c?.year || p?.year || (s.arrived || '').slice(0, 4);
  const hk = s.media.findIndex(m => m.era !== 'now'), hm = s.media[hk < 0 ? 0 : hk];
  const nowPics = s.media.map((m, k) => [m, k]).filter(([m]) => m.era === 'now');  // photos of today go to the section «Сегодня»
  const oldPics = +String(s.arrived || '').slice(0, 4) < 1400 && s.media.some(m => m.era !== 'now' && m.year > 1400);  // Marco Polo: no view of the place from his own years
  const pop = c?.population_then;
  const nums = [[c?.kind_then, 'Чем было'], [c?.state_then, 'Государство'], [c?.ruler_then, 'Власть'],
    [pop?.value && `${pop.approx ? 'около ' : ''}${pop.value.toLocaleString('ru-RU')} (${pop.year})`, 'Жителей'],
    ...(p?.numbers || []).filter(x => !(x.label === 'Жителей' && pop?.value)).map(x => [`${x.value}${refs(x.src)}`, x.label, true])].filter(x => x[0]);
  const facts = p?.facts?.length ? p.facts : (c?.facts || []).map((f, k) => ({...f, n: k + 1}));
  const ppl = (s.people || []).filter(x => x.key);
  const talks = (st.about?.talks || []).map((t, k) => [t, k]).filter(([t]) => t.stop_i === i);
  box.innerHTML = `<div class="hero">
      ${hm ? `<figure><img src="${esc(hm.src)}" alt="${esc(hm.title || s.name)}"><figcaption>${esc([hm.title, hm.author, hm.year].filter(Boolean).join(' · '))}</figcaption></figure>` : '<span></span>'}
      <div><h1>${esc(s.name_then || s.name)}${year && !p?.myth ? ` в ${esc(year)} году` : ''}</h1>
        <p class="sub">${esc([s.name_then && s.name_then !== s.name ? `сегодня ${s.name}` : '', s.date_in_text ? `${(s.date_in_text_tr || s.date_in_text).length > 60 && s.arrived ? '' : 'в книге: '}${dateLine(s)}` : ''].filter(Boolean).join(' · '))}</p>
        ${p?.lead || c?.summary_ru ? `<p class="lead">${esc(p?.lead || c.summary_ru)}</p>` : ''}
        ${nums.length ? `<dl>${nums.map(([v, k, raw]) => `<dt>${esc(k)}</dt><dd>${raw ? v : esc(v)}</dd>`).join('')}</dl>` : ''}</div></div>
    ${p?.why_here ? `<h3>${p.myth ? 'Что здесь случилось' : 'Зачем путешественник здесь'}</h3>${paras(p.why_here.text).join('')}${p.why_here.quote ? `<blockquote>«${esc(dash(p.why_here.quote).replace(/^«|»$/g, ''))}»<cite>${esc(p.why_here.para || '')}</cite></blockquote>` : ''}` : ''}
    ${p?.ident ? `<h3>Почему это место</h3>${withRefs(p.ident.text, p.ident.src)}` : ''}
    ${p?.famous ? `<h3>Чем знаменито</h3>${withRefs(p.famous.text, p.famous.src)}` : ''}
    ${p?.danger ? `<h3 class="warnh">${p.myth ? 'Чем опасно' : 'Чем было опасно'}</h3>${withRefs(p.danger.text, p.danger.src)}` : ''}
    ${p?.interest ? `<h3>Что было интересно путешественнику</h3>${withRefs(p.interest.text, p.interest.src)}` : ''}
    ${innsHtml(s)}
    ${(p?.sections || []).length && !p.myth && (p.famous || p.why_here) ? '<h3 class="part">История места</h3>' : ''}
    ${(p?.sections || []).map(x => `<h3>${esc(x.title)}</h3>${withRefs(x.text, x.src)}`).join('')}
    ${(p?.versions || []).length ? `<h3>Где искали это место (${p.versions.length})</h3><ul class="vers">${p.versions.map(v => `<li><b>${esc(v.place)}</b> — ${esc(v.who)} <a href="${esc(v.url)}" target="_blank" rel="noopener" title="${esc(v.quote)}">Википедия</a></li>`).join('')}</ul>` : ''}
    ${!p && c ? `<p class="sub">Подробная страница этого места ещё собирается; ниже — короткая карточка и всё, что у нас есть.</p>` : ''}
    ${(p?.timeline || []).length ? `<h3>Годы вокруг визита</h3><ul class="tl">${p.timeline.map(x => `<li><b>${esc(x.date)}</b> ${esc(x.text)}${refs(x.src)}</li>`).join('')}</ul>` : ''}
    ${s.media.length > nowPics.length ? `<h3>${p?.myth ? 'Картины и рисунки' : oldPics ? 'Старые изображения, год под каждым' : 'Изображения того времени'} (${s.media.length - nowPics.length})</h3><div class="gal">${s.media.map((m, k) => m.era === 'now' ? '' : `<figure data-k="${k}"><img src="${esc(m.src)}" alt="${esc(m.title || '')}" loading="lazy"><figcaption><i>${esc(m.title || '')}</i> ${esc([m.author, m.year].filter(Boolean).join(', '))}</figcaption></figure>`).join('')}</div>` : ''}
    ${s.passages ? `<h3>${p?.myth ? 'Как об этом поёт Гомер' : 'В книге'}</h3><div class="psgs"></div>` : (s.quotes || []).length ? `<h3>Что написал путешественник</h3>${s.quotes.slice(0, 6).map(q => `<blockquote>«${esc(dash(q))}»</blockquote>`).join('')}` : ''}
    ${talks.length ? `<h3>Разговор здесь</h3><div class="scenes docs talks">${talks.map(([t, k]) => `<button type="button" data-talk="${k}"><b>${esc(t.title || t.name)}</b><q>${esc(dash(t.best_line?.quote || ''))}</q></button>`).join('')}</div>` : ''}
    ${ppl.length ? `<h3>Кто здесь</h3><div class="people crew">${ppl.map(x => { const pr = st.people?.[x.key]; return `<button type="button" class="${pr ? 'has' : ''}" data-key="${esc(x.key)}">${pr?.portrait ? `<img class="ph" src="${esc(commonsImg(pr.portrait, 120))}" alt="" loading="lazy">` : `<span class="ph">${esc((x.name || '?').split(' ').pop()[0] || '?')}</span>`}<b>${esc(x.name)}</b></button>`; }).join('')}</div>` : ''}
    ${p?.today || nowPics.length ? '<h3>Сегодня</h3>' : ''}${nowPics.length ? `<div class="gal now">${nowPics.map(([m, k]) => `<figure data-k="${k}"><img src="${esc(m.src)}" alt="${esc(m.title || '')}" loading="lazy"><figcaption><i>${esc(m.title || '')}</i> ${esc([m.author, m.year].filter(Boolean).join(', '))}</figcaption></figure>`).join('')}</div>` : ''}
    ${p?.today ? withRefs(p.today.text, p.today.src) : ''}
    ${(s.now || []).length ? `${p?.today || nowPics.length ? '' : '<h3>Сегодня</h3>'}${s.now.map(f => `<p>${esc(f.value)} <a href="${esc(f.source_url)}" target="_blank" rel="noopener">${esc(f.source_title || 'источник')}</a></p>`).join('')}` : ''}
    <p>${[p?.wiki_url || c?.wiki_url].filter(Boolean).map(u => `<a href="${esc(u)}" target="_blank" rel="noopener">Статья в Википедии</a>`).join('')}</p>
    <p class="sub">Собрано по открытым источникам, у каждого факта — источник и цитата; редактор ещё не утвердил.</p>
    <details><summary>Источники (${facts.length})</summary><ol class="srcs">${facts.map(f =>
      `<li id="src-${+f.n}" value="${+f.n}">${esc(f.text_ru)} ${f.source_url ? `<a href="${esc(f.source_url)}" target="_blank" rel="noopener" title="${esc(f.quote || '')}">${esc(f.source_title || 'источник')}</a>` : `<cite title="${esc(f.quote || '')}">${esc(f.source_title || 'текст книги')}</cite>`}</li>`).join('')}</ol></details>`;
  (s.passages || []).forEach(x => box.querySelector('.psgs').append(passageEl(x)));
  box.querySelectorAll('.gal figure').forEach(f => { f.onclick = () => showImage(i, +f.dataset.k); });
  box.querySelector('.hero img')?.addEventListener('click', () => showImage(i, hk < 0 ? 0 : hk));
  box.querySelectorAll('button[data-talk]').forEach(b => { b.onclick = () => showTalk(+b.dataset.talk, () => showPlace(i)); });
  box.querySelectorAll('button[data-key]').forEach(b => { const x = ppl.find(y => y.key === b.dataset.key); b.onclick = () => showPerson(x); });
}
function showImage(i, k) {
  const s = st.j.stops[i], m = s.media[k], n = s.media.length;
  const box = el('div', {class: 'pic'}), im = el('div', {class: 'im'}), cap = el('div', {class: 'cap'});
  im.append(el('img', {src: m.src, alt: m.title || s.name}));
  cap.append(el('h4', {}, m.title || s.name));
  cap.append(el('div', {class: 'meta2'}, [KIND_RU[m.kind] || m.kind, m.author || 'автор не указан', m.year, m.institution, m.licence].filter(Boolean).join(' · ')));
  const why = m.note && !/^уже в|§/.test(m.note) ? m.note : '';  // internal base notes are not for readers
  if (why) { const p = el('p'); p.append(el('b', {}, 'Почему здесь: '), why); cap.append(p); }
  const src = el('p'); src.append(el('a', {href: m.page || m.src, target: '_blank', rel: 'noopener'}, 'Источник изображения'),
    ` · ${m.era === 'now' ? 'современный вид' : 'изображение эпохи'} · стоянка «${s.name}»`);
  cap.append(src);
  if (n > 1) {
    const nav = el('div', {class: 'nav'}), a = el('button', {type: 'button'}, '← Предыдущее'), b = el('button', {type: 'button'}, 'Следующее →');
    a.onclick = () => showImage(i, (k + n - 1) % n); b.onclick = () => showImage(i, (k + 1) % n);
    nav.append(a, el('span', {class: 'meta2'}, `${k + 1} из ${n}`), b); cap.append(nav);
  }
  box.append(im, cap); openStage('Изображение', box);
}

/* ---------- old printed maps: a scanned sheet tied to coordinates, the stop and the road drawn on it ---------- */
const stopIdx = key => typeof key === "number" ? key : st.j.stops.findIndex(s => s.key === key);  // a key, or the index when a key repeats
function oldMapsAt(i) {
  const s = st.j?.stops?.[i]; if (!s) return [];
  return (st.oldmaps?.[st.j.journey || st.key] || []).filter(m => {
    const a = stopIdx(m.from_stop), b = stopIdx(m.to_stop); if (a < 0 || i < a || i > (b < 0 ? 1e9 : b)) return false;
    const [x, y] = omXY(m, s.lon, s.lat); return x > m.w * 0.02 && x < m.w * 0.98 && y > m.h * 0.02 && y < m.h * 0.98;  // the stop is on the sheet
  });
}
const omUV = (m, lon, lat) => [m.fit.wrap != null && lon < m.fit.wrap ? lon + 360 : lon,
  m.fit.proj === 'merc' ? Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) * 180 / Math.PI : lat];
function omXY(m, lon0, lat0) {  // lon/lat -> pixel of the web copy: polynomial plus the residuals of the control towns
  const f = m.fit, [lon, lat] = omUV(m, lon0, lat0), u = lon - f.c[0], v = lat - f.c[1], t = [1, u, v, u * u, u * v, v * v];
  let x = t.reduce((a, q, k) => a + q * f.x[k], 0), y = t.reduce((a, q, k) => a + q * f.y[k], 0), sw = 0, sx = 0, sy = 0;
  for (const [lo, la, dx, dy] of f.r) {
    const d2 = ((lon - lo) * Math.cos(lat0 * Math.PI / 180)) ** 2 + (lat - la) ** 2;
    if (d2 < 1e-8) return [x + dx, y + dy];
    const w = 1 / (d2 * d2); sw += w; sx += w * dx; sy += w * dy;
  }
  return [x + sx / sw, y + sy / sw];
}
function showOldMap(m, i) {
  const s = st.j.stops[i], a = stopIdx(m.from_stop), b = Math.max(stopIdx(m.to_stop), a);
  const box = el('div', {class: 'pg oldmap'});
  box.append(el('h1', {}, m.short),
    el('p', {class: 'sub'}, `${s.name_then || s.name} — красный круг; дорога путешественника — красная линия. Колёсико или + − — масштаб, карту можно тянуть.`));
  const view = el('div', {class: 'om'}), inner = el('div', {class: 'om-in'}), img = el('img', {src: m.img, alt: m.title});
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${m.w} ${m.h}`);
  const mk = (tag, at) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); svg.append(e); return e; };
  const line = (from, to, cls) => {  // a new piece where the road crosses the seam of the sheet
    let pts = [], prev = null;
    const flush = () => { if (pts.length > 1) mk('polyline', {points: pts.join(' '), class: cls}); pts = []; };
    for (let k = from + 1; k <= to; k++) (st.segs[k - 1]?.coords || []).forEach(c => {
      const p = omXY(m, c[0], c[1]);
      if (prev && Math.abs(p[0] - prev[0]) > m.w / 2) flush();
      pts.push(p.map(v => v.toFixed(1)).join(',')); prev = p;
    });
    flush();
  };
  line(a, b, 'road'); line(a, i, 'done');
  for (let k = a; k <= b; k++) {
    const t = st.j.stops[k]; if (t.kind !== 'stay' && k !== i) continue;
    const [x, y] = omXY(m, t.lon, t.lat);
    if (k === i) { mk('circle', {cx: x, cy: y, r: 34, class: 'ring'}); mk('circle', {cx: x, cy: y, r: 12, class: 'cur'}); }
    else mk('circle', {cx: x, cy: y, r: 9, class: 'stp'});
  }
  const [px, py] = omXY(m, s.lon, s.lat);
  const lb = mk('text', {x: px + 44, y: py - 30, class: 'lbl'}); lb.textContent = s.name_then || s.name;
  inner.append(img, svg); view.append(inner);
  const zb = el('div', {class: 'om-z'}), zin = el('button', {type: 'button', title: 'Крупнее'}, '+'), zout = el('button', {type: 'button', title: 'Мельче'}, '−');
  zb.append(zin, zout);
  const wrap = el('div', {class: 'om-wrap'}); wrap.append(view, zb);
  let z = 0;  // width of the sheet on screen, px
  const setZ = (nz, cx, cy) => {  // keep the point (cx, cy) of the view in place
    const vw = view.clientWidth, vh = view.clientHeight;
    nz = Math.max(vw, Math.min(m.w * 1.6, nz));
    cx ??= vw / 2; cy ??= vh / 2;
    const fx = (view.scrollLeft + cx) / (z || nz), fy = (view.scrollTop + cy) / (z || nz);
    z = nz; inner.style.width = z + 'px'; inner.style.height = (z * m.h / m.w) + 'px';
    view.scrollLeft = fx * z - cx; view.scrollTop = fy * z - cy;
  };
  zin.onclick = () => setZ(z * 1.5); zout.onclick = () => setZ(z / 1.5);
  view.addEventListener('wheel', e => { e.preventDefault(); const r = view.getBoundingClientRect(); setZ(z * (e.deltaY < 0 ? 1.25 : 0.8), e.clientX - r.left, e.clientY - r.top); }, {passive: false});
  let drag = null;
  view.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') return; drag = [e.clientX, e.clientY, view.scrollLeft, view.scrollTop]; view.setPointerCapture(e.pointerId); view.classList.add('drag'); });
  view.addEventListener('pointermove', e => { if (!drag) return; view.scrollLeft = drag[2] - (e.clientX - drag[0]); view.scrollTop = drag[3] - (e.clientY - drag[1]); });
  view.addEventListener('pointerup', () => { drag = null; view.classList.remove('drag'); });
  box.append(wrap);
  if (m.note) box.append(el('p', {}, m.note));
  const list = el('p', {class: 'route'});
  for (let k = a; k <= b; k++) {
    const t = st.j.stops[k]; if (t.kind !== 'stay') continue;
    const x = el('a', {href: '#'}, t.name_then || t.name); if (k === i) x.className = 'on';
    x.onclick = e => { e.preventDefault(); showOldMap(m, k); };
    if (list.childNodes.length) list.append(' → ');
    list.append(x);
  }
  box.append(list);
  const cap = el('p', {class: 'sub'});
  cap.append(`${m.title}. ${m.year}. ${m.author}. ${m.license}. Источник: `, el('a', {href: m.page_url || m.source_url, target: '_blank', rel: 'noopener'}, m.source), '.');
  box.append(cap);
  openStage(`Старая карта · ${m.year}`, box);
  st.stageStop = i;
  requestAnimationFrame(() => {  // open at 3.5x of the view, centred on the stop
    const vw = view.clientWidth, vh = view.clientHeight;
    z = Math.min(m.w * 1.6, vw * 3.5); inner.style.width = z + 'px'; inner.style.height = (z * m.h / m.w) + 'px';
    view.scrollLeft = px / m.w * z - vw / 2; view.scrollTop = py / m.w * z - vh / 2;
  });
}

function showScene(x) {
  openStage('Карта стоянки · ' + x.title, el('iframe', {src: x.src, title: x.title, loading: 'lazy'}));
}

/* ---------- event cards: cross-cutting articles on the great events around the journey ---------- */
const evList = () => st.events?.[st.j?.journey || st.key]?.events || [];
function evButton(e, sub) {
  const b = el('button', {type: 'button', class: 'ev'});
  b.append(el('b', {}, e.title), el('small', {}, sub || [e.period, 'событие эпохи'].filter(Boolean).join(' · ')));
  b.onclick = () => showEvCard(e.id); return b;
}
function evNewsHtml(id, cur, stopA) {  // what the papers of the time wrote about this event (tools/build_newspapers.py)
  const items = Object.values(st.news || {}).flatMap(x => x.events?.[id] || []).sort((a, b) => (a.date.gregorian || '').localeCompare(b.date.gregorian || ''));
  if (!items.length) return '';
  const one = x => `<div class="np"><b>${esc(x.paper)}</b> <span class="sub">${esc([pdate(x.date), x.place].filter(Boolean).join(' · '))}${x.stop_i != null && x.j === cur ? ' · ' + stopA(x.stop_i) : ''}</span>
    ${x.image?.src ? `<figure><img src="${esc(x.image.src)}" alt="${esc(x.image.title || '')}" loading="lazy" onerror="this.parentNode.remove()"><figcaption>${esc([x.image.title, x.image.author, x.image.licence].filter(Boolean).join(' · '))} · <a href="${esc(x.image.page)}" target="_blank" rel="noopener">источник</a></figcaption></figure>` : ''}
    ${x.summary ? `<p>${esc(x.summary)}</p>` : ''}${x.quote ? `<q lang="${esc(x.lang || '')}">${esc(x.quote)}</q>` : ''}${x.tr ? `<p class="tr">Перевод: ${esc(x.tr)}</p>` : ''}
    <p class="sub">${x.scan ? `<a href="${esc(x.scan)}" target="_blank" rel="noopener">скан страницы</a>` : ''}${x.item ? ` · <a href="${esc(x.item)}" target="_blank" rel="noopener">номер целиком</a>` : ''}${x.archive ? ` · ${esc(x.archive)}` : ''}</p>
    ${x.why ? `<details><summary>как проверено</summary><p class="sub">${esc(x.why)}</p></details>` : ''}</div>`;
  return `<h3>Газеты тех дней (${items.length})</h3><div class="ev-news">${items.slice(0, 4).map(one).join('')}${items.length > 4 ? `<details><summary>ещё ${items.length - 4} заметок</summary>${items.slice(4).map(one).join('')}</details>` : ''}
    <p class="sub">Цитаты дословно из распознанного текста (ошибки распознавания оставлены); подбор — предложение, редактор не смотрел.</p></div>`;
}
async function showEvCard(id) {
  const box = el('div', {class: 'pg event'});
  box.innerHTML = '<p class="sub">Загрузка…</p>'; openStage('Событие', box); st.stageStop = null;
  const e = await fetch(`data/events/${id}.json`, {cache: 'no-cache'}).then(r => r.json()).catch(() => null);
  if (!e || $('stage').hidden) return;
  const sn = k => e.stop_names?.[k] || st.j.stops[k]?.name || '';
  const cur = st.j?.journey || st.key;
  const stopA = k => {  // a card across books writes stops as "journey:number"; another book's stop opens that book
    const [j, i] = String(k).includes(':') ? String(k).split(':') : [cur, k];
    if (j === cur) return `<a href="#" data-stop="${+i}">${esc(sn(k))}</a>`;
    return `<a href="../${esc(e.journey_slugs?.[j] || '')}/#${esc(j)}/${+i}">${esc(sn(k))} <small>(${esc(e.journey_titles?.[j] || j)})</small></a>`;
  };
  const pers = k => { const pr = st.people?.[k]; return pr ? `<a href="#" data-person="${esc(k)}">${esc(pr.name)}</a>` : ''; };
  const docA = d => { const c = docCard(d); return c ? `<a href="#" data-doc="${esc(d)}">${esc(c.short)}</a>` : ''; };
  const links = x => { const a = [
      (x.stops || []).length ? 'Места: ' + x.stops.map(stopA).join(', ') : '',
      (x.people || []).map(pers).filter(Boolean).join(', ').replace(/^(.+)$/, 'Люди: $1'),
      (x.docs || []).map(docA).filter(Boolean).join(', ').replace(/^(.+)$/, 'Документы: $1'),
      (x.book_paras || []).length ? 'В книге: ' + x.book_paras.map(esc).join(', ') : ''].filter(Boolean);
    return a.length ? `<p class="links">${a.join(' · ')}</p>` : ''; };
  const im = e.image, cmp = e.compare;
  box.innerHTML = `<div class="${im?.url ? 'hero' : 'nohero'}">
    ${im?.url ? `<figure><img src="${esc(commonsImg(im.url, 640))}" alt="${esc(im.title || '')}">
      <figcaption>${esc([im.title, im.author, im.license].filter(Boolean).join(' · '))} · <a href="${esc(im.url)}" target="_blank" rel="noopener">источник</a></figcaption></figure>` : ''}
    <div><h1>${esc(e.title)}</h1><p class="sub">${esc(e.period || '')}</p>
      ${e.epigraph?.text ? `<blockquote class="epi">«${esc(dash(e.epigraph.text))}»<cite>${esc(e.epigraph.cite || '')}</cite></blockquote>` : ''}<p class="lead">${esc(e.lead || '')}</p>
      <dl>${(e.facts || []).map(([t, v]) => `<dt>${esc(t)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
      ${(e.route || []).length ? '<p><button type="button" class="ghost" data-route>Показать путь на карте →</button></p>' : ''}</div></div>
    ${(e.sections || []).map(x => `<h3>${esc(x.title)}</h3>${withRefs(x.text, x.src)}${links(x)}`).join('')}
    ${cmp?.rows?.length ? `<h3>Сравнение</h3><div class="tbl"><table><tr><th></th>${cmp.cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr>
      ${cmp.rows.map(r => `<tr><th>${esc(r[0])}</th>${r.slice(1).map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</table></div>` : ''}
    ${(e.timeline || []).length ? `<h3>Хронология</h3><ol class="tl">${e.timeline.map(t => `<li><b>${esc(t.date_text || t.date || '')}</b> ${esc(t.text)}${refs(t.src)}${t.stop != null ? ` · ${stopA(t.stop)}` : ''}</li>`).join('')}</ol>` : ''}
    ${(e.book_quotes || []).length ? `<h3>В книге</h3>${e.book_quotes.map(q => `<blockquote>«${esc(dash(q.text).replace(/^«|»$/g, ''))}»<cite>${esc([q.book, q.para].filter(Boolean).join(', '))}</cite>${q.why ? `<span>${esc(q.why)}</span>` : ''}</blockquote>`).join('')}` : ''}
    ${(e.route || []).length ? `<h3>Путь</h3><ol class="tl">${e.route.map(r => `<li><b>${esc(r.name)}</b>${r.date_text ? ` — ${esc(r.date_text)}` : ''}${r.note ? `. ${esc(r.note)}` : ''}</li>`).join('')}</ol>` : ''}
    ${evNewsHtml(id, cur, stopA)}
    ${(e.related || []).filter(r => evList().some(x => x.id === r)).length ? '<h3>Связанные события</h3><div class="scenes docs rel"></div>' : ''}
    ${e.status === 'proposal' ? '<p class="sub">Карточка — предложение редактору, человеком ещё не проверена.</p>' : ''}
    <details><summary>Источники (${(e.sources || []).length})</summary><ol class="srcs">${(e.sources || []).map(s =>
      `<li id="src-${+s.n}" value="${+s.n}">${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : esc(s.title)} <cite>${esc(s.lang || '')}</cite></li>`).join('')}</ol></details>`;
  const rel = box.querySelector('.rel');
  if (rel) (e.related || []).forEach(r => { const x = evList().find(y => y.id === r); if (x) rel.append(evButton(x)); });
  box.querySelectorAll('a[data-stop]').forEach(x => { x.onclick = ev => { ev.preventDefault(); closeStage(); stopPlay(); setT(+x.dataset.stop, false); }; });
  box.querySelectorAll('a[data-person]').forEach(x => { x.onclick = ev => { ev.preventDefault(); const pr = st.people[x.dataset.person]; showPerson({key: pr.key, name: pr.name}); }; });
  box.querySelectorAll('a[data-doc]').forEach(x => { x.onclick = ev => { ev.preventDefault(); showDoc(x.dataset.doc); }; });
  const rb = box.querySelector('[data-route]'); if (rb) rb.onclick = () => showEventRoute(e);
}
function showEventRoute(e) {  // another ship's path over the map: dashed line, points with names; a button takes it away
  closeStage(); stopPlay(); hideEventRoute();
  const rs = e.route.filter(r => isFinite(+r.lat) && isFinite(+r.lon)), legs = [...new Set(rs.map(r => r.leg || ''))];
  const pts = [], lines = [];
  legs.forEach(lg => {  // one line per leg (the ship, then each party of the crew going home)
    const c = rs.filter(r => (r.leg || '') === lg).map(r => [+r.lon, +r.lat]);
    for (let k = 1; k < c.length; k++) {  // keep the line continuous across the 180° meridian
      while (c[k][0] - c[k - 1][0] > 180) c[k][0] -= 360;
      while (c[k][0] - c[k - 1][0] < -180) c[k][0] += 360;
    }
    lines.push({type: 'Feature', geometry: {type: 'LineString', coordinates: c}, properties: {leg: lg, n: legs.indexOf(lg)}});
    rs.filter(r => (r.leg || '') === lg).forEach((r, k) => pts.push({type: 'Feature', geometry: {type: 'Point', coordinates: c[k]}, properties: {name: r.name, n: legs.indexOf(lg)}}));
  });
  const COL = ['#b5462f', '#2f6db5', '#3b8a3b', '#8a3b8a', '#a07a1d'];
  map.addSource('ev-route', {type: 'geojson', data: {type: 'FeatureCollection', features: [...lines, ...pts]}});
  map.addLayer({id: 'ev-line', type: 'line', source: 'ev-route', filter: ['==', '$type', 'LineString'],
    paint: {'line-color': ['match', ['get', 'n'], 0, COL[0], 1, COL[1], 2, COL[2], 3, COL[3], COL[4]], 'line-width': 3, 'line-dasharray': [2, 1.5]}});
  map.addLayer({id: 'ev-pt', type: 'circle', source: 'ev-route', filter: ['==', '$type', 'Point'],
    paint: {'circle-radius': 5, 'circle-color': '#fff', 'circle-stroke-color': ['match', ['get', 'n'], 0, COL[0], 1, COL[1], 2, COL[2], 3, COL[3], COL[4]], 'circle-stroke-width': 2}});
  map.addLayer({id: 'ev-lbl', type: 'symbol', source: 'ev-route', filter: ['==', '$type', 'Point'],
    layout: {'text-field': ['get', 'name'], 'text-font': ['Noto Sans Regular'], 'text-size': 12, 'text-offset': [0, 1.1], 'text-anchor': 'top'},
    paint: {'text-color': '#6b2416', 'text-halo-color': '#fff', 'text-halo-width': 1.5}});
  const b = new maplibregl.LngLatBounds(); pts.forEach(p => b.extend(p.geometry.coordinates));
  map.fitBounds(b, {padding: 60, maxZoom: 5});
  const bar = el('div', {id: 'ev-bar'});
  const back = el('button', {type: 'button'}, `← ${e.short || e.title}`), off = el('button', {type: 'button'}, 'Убрать путь ✕');
  back.onclick = () => showEvCard(e.id); off.onclick = hideEventRoute;
  bar.append(el('b', {}, e.route_title || 'Путь на карте'));
  if (legs.length > 1) legs.forEach((lg, k) => { const t = el('span', {class: 'leg'}, (e.route_legs || {})[lg] || lg); t.style.borderColor = COL[Math.min(k, 4)]; bar.append(t); });
  bar.append(back, off); document.body.append(bar);
}
function hideEventRoute() {
  for (const l of ['ev-lbl', 'ev-pt', 'ev-line']) if (map.getLayer(l)) map.removeLayer(l);
  if (map.getSource('ev-route')) map.removeSource('ev-route');
  $('ev-bar')?.remove();
}

/* ---------- documents of the expedition: reports and letters of participants, full text + link to the original ---------- */
const docCard = id => (st.docs?.[st.j?.journey || st.key]?.docs || []).find(d => d.id === id);
function showDocList() {
  const box = el('div', {class: 'pg doc'});
  box.append(el('h1', {}, 'Документы экспедиции'),
    el('p', {class: 'sub'}, 'Рапорты и отчёты участников плавания: полный текст, где напечатан и ссылка на оригинал.'));
  const list = el('div', {class: 'scenes docs'});
  (st.docs?.[st.j.journey || st.key]?.docs || []).forEach(d => {
    const b = el('button', {type: 'button'});
    b.append(el('b', {}, d.short), el('small', {}, [d.author, d.published].filter(Boolean).join(' · ')));
    b.onclick = () => showDoc(d.id);
    list.append(b);
  });
  box.append(list); openStage('Документы', box); st.stageStop = null;
}
function showAbout() {  // title page of the book: the book, the journey, the author, the crew
  const a = st.about; if (!a) return;
  const box = el('div', {class: 'pg about'}), au = st.people?.[a.author_key];
  const met = {};  // people of the book without their own page: name, Wikidata key and first mention, from the stops
  st.j.stops.forEach(s => (s.people || []).forEach(x => { met[x.key] ??= {...x, stop: s.name_then || s.name}; }));
  const pick = k => { const pr = st.people?.[k]; showPerson(pr ? {key: pr.key, name: pr.name} : met[k] || {key: k, name: k}); };
  const stops = st.j.stops.map((s, k) => [s, k]).filter(([s, k]) => s.arrived || k === 0)
    .map(([s, k]) => `<a href="#" data-stop="${k}">${esc(s.name)}</a>`).join(' → ');
  const im = a.image;
  box.innerHTML = `<div class="hero">
    ${im ? `<figure><img src="${esc(commonsImg(im.url, 480))}" alt="${esc(im.title)}">
      <figcaption>${esc([im.title, im.license].filter(Boolean).join(' · '))} · <a href="${esc(im.url)}" target="_blank" rel="noopener">источник</a></figcaption></figure>` : '<span></span>'}
    <div><h1>${esc(a.title)}</h1><p class="sub">${esc(a.subtitle || '')}</p><p class="lead">${esc(a.lead)}</p>
      <dl>${(a.facts || []).map(([t, v]) => `<dt>${esc(t)}</dt><dd>${esc(v)}</dd>`).join('')}</dl></div></div>
    ${au ? `<h3>Автор</h3><div class="people crew"><button type="button" class="has" data-key="${esc(au.key)}">${au.portrait ? `<img class="ph" src="${esc(commonsImg(au.portrait, 160))}" alt="">` : '<span class="ph">Г</span>'}<b>${esc(au.name)}</b><small>${esc([au.years, 'автор книги, своя страница'].filter(Boolean).join(' · '))}</small></button></div>` : ''}
    ${(a.sections || []).map(x => `<h3>${esc(x.title)}</h3>${withRefs(x.text, x.src)}
      ${x.quote ? `<blockquote>«${esc(x.quote.text.replace(/^«|»$/g, ''))}»<cite>${esc(x.quote.from || '')}</cite></blockquote>` : ''}
      ${x.stops ? `<p class="route">${stops}</p>` : ''}`).join('')}
    ${evList().length ? '<h3>События эпохи</h3><p>Что происходило вокруг путешествия: большие события, без которых книгу не понять.</p><div class="scenes docs evs"></div>' : ''}
    ${(a.talks || []).length ? `<h3>Беседы</h3><p>${esc(a.talks_lead || 'О чём путешественник говорил с людьми в пути — со знаменитыми и с простыми: их слова дословно из книги и что эти разговоры значат сегодня.')}</p>
      <div class="scenes docs talks">${a.talks.map((t, k) => `<button type="button" data-talk="${k}"><b>${esc(t.title || t.name)}</b><small>${esc(t.place)}</small><q>${esc(dash(t.best_line?.quote || ''))}</q></button>`).join('')}</div>` : ''}
    ${(a.crew || []).length ? `<h3>${esc(a.crew_title || 'Команда и спутники')}</h3>${a.crew_note ? `<p>${esc(a.crew_note)}</p>` : ''}
      ${a.crew.map(g => `<h4>${esc(g.group)}</h4><div class="people crew">${g.people.map(([k, role]) => {
        const pr = st.people?.[k], nm = pr?.name || met[k]?.name || k;
        return `<button type="button" class="${pr ? 'has' : ''}" data-key="${esc(k)}">${pr?.portrait ? `<img class="ph" src="${esc(commonsImg(pr.portrait, 120))}" alt="" loading="lazy">` : `<span class="ph">${esc(nm.split(' ').pop()[0] || '?')}</span>`}<b>${esc(nm)}</b><small>${esc([role, pr?.years].filter(Boolean).join(' · '))}</small></button>`;
      }).join('')}</div>`).join('')}` : ''}
    ${(a.thoughts || []).length ? `<h3>Мысли в дороге</h3><p>${esc(a.thoughts_lead || 'Что говорили люди, встреченные по пути, — не знаменитости, а попутчики, хозяева, ученики.')}</p>
      ${a.thoughts.map(x => `<blockquote class="thought">«${esc(dash(x.quote))}»<cite>${esc([x.who, x.place, x.para].filter(Boolean).join(' · '))}</cite>${x.comment ? `<span>${esc(x.comment)}</span>` : ''}</blockquote>`).join('')}` : ''}
    ${a.status === 'proposal' ? '<p class="sub">Текст страницы — предложение редактору, человеком ещё не проверен.</p>' : ''}
    <details><summary>Источники (${(a.sources || []).length})</summary><ol class="srcs">${(a.sources || []).map(s =>
      `<li id="src-${+s.n}" value="${+s.n}">${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : esc(s.title)} <cite>${esc(s.lang || '')}</cite></li>`).join('')}</ol></details>`;
  box.querySelectorAll('button[data-key]').forEach(b => { b.onclick = () => pick(b.dataset.key); });
  box.querySelectorAll('a[data-stop]').forEach(x => { x.onclick = ev => { ev.preventDefault(); closeStage(); stopPlay(); setT(+x.dataset.stop, false); }; });
  box.querySelectorAll('button[data-talk]').forEach(b => { b.onclick = () => showTalk(+b.dataset.talk); });
  const evs = box.querySelector('.evs'); if (evs) evList().forEach(e => evs.append(evButton(e)));
  openStage('О книге', box); st.stageStop = null;
}
const talksOf = key => (st.about?.talks || []).map((t, k) => [t, k]).filter(([t]) => t.person_key && (t.person_key === key || st.people?.[t.person_key]?.key === key));
const talkBody = t => `${(t.exchange || []).map(e => `<div class="line ${e.who === (st.about?.traveller || 'Карамзин') ? 'self' : 'them'}"><span class="who">${esc(e.who)}</span>
      <blockquote>«${esc(dash(e.quote))}»<cite>${esc(e.para || '')}</cite></blockquote>${e.gist ? `<p class="gist">${esc(e.gist)}</p>` : ''}</div>`).join('')}
    ${t.today ? `<h3>Что это значит сегодня</h3><p class="sub">Наше прочтение, не факт из книги.</p>${paras(t.today).join('')}` : ''}`;
function showTalk(k, back) {  // one conversation: who, why he came, the exchange word for word, what it means today
  const t = st.about?.talks?.[k]; if (!t) return;
  const box = el('div', {class: 'pg talk'}), pk = t.person_key && (st.people?.[t.person_key]?.key || t.person_key);
  box.innerHTML = `<button type="button" class="ghost back">← ${back ? 'Назад' : 'О книге'}</button>
    <h1>${esc(t.title || t.name)}</h1><p class="sub">${esc([t.title ? t.name : '', t.place, t.date_in_text].filter(Boolean).join(' · '))}</p>
    ${t.who ? `<p class="lead">${esc(t.who)}</p>` : ''}${t.why_went ? `<p>${esc(t.why_went)}</p>` : ''}
    <h3>Разговор</h3>${talkBody(t)}
    ${(t.src || []).length ? `<p class="sub">Источники: ${t.src.map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a>`).join(' · ')}</p>` : ''}
    <p>${t.stop_i != null ? `<a href="#" data-stop="${+t.stop_i}">Показать место на карте →</a>` : ''}
      ${pk && st.people?.[pk] ? ` · <a href="#" data-person="${esc(pk)}">Страница: ${esc(t.name)} →</a>` : ''}</p>`;
  box.querySelector('.back').onclick = back || showAbout;
  box.querySelectorAll('a[data-person]').forEach(a => { a.onclick = ev => { ev.preventDefault(); showPerson({key: a.dataset.person, name: t.name}); }; });
  box.querySelectorAll('a[data-stop]').forEach(x => { x.onclick = ev => { ev.preventDefault(); closeStage(); stopPlay(); setT(+x.dataset.stop, false); }; });
  openStage('Беседа', box); st.stageStop = null;
}
async function showDoc(id, p) {
  const keep = p == null && st.stageStop == null, box = el('div', {class: 'pg doc'});
  box.innerHTML = '<p class="sub">Загрузка…</p>'; openStage('Документ', box); if (keep) st.stageStop = null;
  const d = await fetch(`docs/${id}.json`, {cache: 'no-cache'}).then(r => r.json()).catch(() => null);
  if (!d || !box.isConnected) return;
  const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;
  const src = [`<b>Напечатано:</b> ${esc(d.published)}`,
    d.url_scan ? `<b>Оригинал:</b> ${link(d.url_scan, 'скан журнала')}. ${esc(d.scan_note || '')}` : `<b>Оригинал:</b> ${esc(d.scan_note || 'скан не найден')}`,
    d.url_text ? `<b>Текст по публикации:</b> ${link(d.url_text, d.url_text_label || d.url_text)}` : '',
    d.text_note ? `<b>Текст:</b> ${esc(d.text_note)}` : '',
    d.licence === 'PD' ? 'Текст — общественное достояние. В квадратных скобках — страницы журнала.' : ''].filter(Boolean);
  box.innerHTML = `<h1>${esc(d.title)}</h1>
    <p class="sub">${esc([d.author, d.written ? pdate(d.written) : ''].filter(Boolean).join(' · '))}</p>
    ${d.about ? `<p class="lead">${esc(d.about)}</p>` : ''}
    ${d.book_ref ? `<p class="bref">${esc(d.book_ref.note)} <span class="mono">${esc(d.book_ref.para)}</span></p>` : ''}
    <div class="docsrc">${src.map(x => `<p>${x}</p>`).join('')}</div>
    <div class="doctext">${d.paras.map((t, i) => `<p id="dp-${i}"${i === p ? ' class="hit"' : ''}>${esc(t).replace(/\[(\d+)\]/g, '<span class="pgm">[с. $1]</span>')}</p>`).join('')}</div>`;
  if (d.person && st.people?.[d.person]) {
    const a = el('button', {type: 'button', class: 'ghost'}, `Страница автора: ${st.people[d.person].name} →`);
    a.onclick = () => showPerson({key: d.person, name: st.people[d.person].name}); box.querySelector('.sub').after(a);
  }
  if (p != null) box.querySelector(`#dp-${p}`)?.scrollIntoView({block: 'center'});
}
$('b-docs').onclick = showDocList;
$('b-about').onclick = showAbout;

/* ---------- text waypoints ---------- */
const ll = (v, pos, neg) => `${Math.abs(v).toFixed(1).replace('.0', '')}° ${v >= 0 ? pos : neg}`;
function wpHead(w) {
  const p = parseDate(w.date);
  return [p ? fmt(p) : 'дата не указана',
          w.interp === 'lon' ? ll(w.lat, 'с. ш.', 'ю. ш.') : w.interp === 'lat' ? ll(w.lon, 'в. д.', 'з. д.')
            : `${ll(w.lat, 'с. ш.', 'ю. ш.')}, ${ll(w.lon, 'в. д.', 'з. д.')}`,
          w.winds?.length ? 'ветер ' + w.winds.join(', ') : ''].filter(Boolean).join(' · ');
}
let wpPopup = null;
const firstSentence = t => (/^.+?[.!?…](?=\s|$)/.exec(t || '') || [t || ''])[0];
function passBody(w) {  // an island or coast the route goes by: what it is, does the book name it, why the route goes here
  const f = document.createDocumentFragment(), p = (h, ...x) => { const e = el('p'); if (h) e.append(el('i', {}, h + ' ')); e.append(...x); f.append(e); };
  p('', w.text);
  if (w.line) { const q = el('p'); q.append(el('i', {}, 'В поэме: '), el('q', {}, dash(w.line).replace(/[,;:]$/, '')), ' ', el('cite', {}, w.para)); f.append(q); }
  else p('В поэме', 'это место не названо.');
  p('Почему путь здесь:', w.why);
  const s = el('small'); const u = [w.wiki_url && ['Википедия', w.wiki_url], w.source && w.source.url !== w.wiki_url && [w.source.title, w.source.url, w.source.quote]].filter(Boolean);
  u.forEach(([n, h, q], k) => { if (k) s.append(' · '); s.append(el('a', {href: h, target: '_blank', rel: 'noopener', ...(q ? {title: q} : {})}, n)); });
  if (w.image) { if (u.length) s.append(' · '); s.append('фото: ', el('a', {href: w.image.page_url, target: '_blank', rel: 'noopener'}, `${w.image.author}, ${w.image.licence}`)); }
  s.append(s.childNodes.length ? ' · ' : '', 'предложение редактору'); f.append(s); return f;
}
function showWp(k, fly) {
  const w = st.j.waypoints[k], d = el('div', {class: 'wp-pop' + (w.name ? ' isle' : '')});
  if (w.name) {
    if (w.image) { const g = el('img', {src: commonsImg(w.image.page_url, 480), alt: w.image.title, title: [w.image.title, w.image.author, w.image.licence].filter(Boolean).join(' · ')}); g.onerror = () => g.remove(); d.append(g); }
    d.append(el('b', {}, 'По дороге'), el('strong', {}, w.name), passBody(w));
    wpPopup?.remove();
    wpPopup = new maplibregl.Popup({closeButton: true, maxWidth: '320px', offset: 8, focusAfterOpen: false, ...(fly ? {anchor: 'bottom'} : {})}).setLngLat([w.lon, w.lat]).setDOMContent(d).addTo(map);
    if (fly) map.easeTo({center: [w.lon, w.lat], zoom: Math.max(map.getZoom(), 6), padding: {...padding(), top: 0}, offset: [0, innerHeight * (innerWidth < 760 ? 0.12 : 0.3)], duration: reduceMotion ? 0 : 900});
    return;
  }
  d.append(el('b', {}, wpHead(w)), el('q', {}, w.quote_tr || w.quote));
  if (w.quote_tr) d.append(el('small', {}, `${w.quote} · перевод наш`));
  if (w.interp) d.append(el('small', {}, (w.interp === 'lon' ? 'Долгота' : 'Широта') + ' в тексте не названа — точка поставлена между соседними.'));
  if (w.note) d.append(el('small', {}, w.note));
  if (w.people?.length) d.append(el('small', {}, 'Упомянуты здесь: ' + w.people.map(x => x.name).join(', ')));
  d.append(el('small', {}, (STATUS[w.status] || [w.status])[0] + ` · глава ${w.passage}`));
  wpPopup?.remove();
  wpPopup = new maplibregl.Popup({closeButton: true, maxWidth: '280px', offset: 8}).setLngLat([w.lon, w.lat]).setDOMContent(d).addTo(map);
  if (fly) map.easeTo({center: [w.lon, w.lat], zoom: Math.max(map.getZoom(), 4), padding: padding(), duration: reduceMotion ? 0 : 900});
}
for (const l of ['wp-dot', 'wp-label']) map.on('click', l, e => showWp(e.features[0].properties.k, false));
for (const l of ['wp-dot', 'wp-label']) map.on('mouseenter', l, () => { map.getCanvas().style.cursor = 'pointer'; });
for (const l of ['wp-dot', 'wp-label']) map.on('mouseleave', l, () => { map.getCanvas().style.cursor = ''; });

/* ---------- a leg of the route: click the line between two stops ---------- */
const HOW = {searoute: 'морской путь в обход суши', sea: 'морской путь', road: 'по дорогам', river: 'по реке', gc: 'по прямой', straight: 'по прямой'};
let legPopup = null;
function showLeg(i, at) {  // i = index of the stop the leg arrives at
  const a = st.j.stops[i - 1], b = st.j.stops[i], seg = st.segs[i - 1], d = el('div', {class: 'wp-pop leg'});
  const pa = parseDate(a.arrived), pb = parseDate(b.arrived), wps = (st.j.waypoints || []).filter(w => w.after === i - 1).length;
  d.append(el('b', {}, `Переход ${i} из ${st.j.stops.length - 1}`), el('strong', {}, `${a.name_then || a.name} → ${b.name_then || b.name}`));
  d.append(el('small', {}, [trText(b), `около ${Math.round(seg.km / (seg.km > 300 ? 10 : 1)) * (seg.km > 300 ? 10 : 1)} км`, HOW[b.leg_how]].filter(Boolean).join(' · ')));
  if (pa || pb) d.append(el('small', {}, [pa && `из: ${fmt(pa)}`, pb && `прибытие: ${fmt(pb)}`].filter(Boolean).join(' · ')));
  if (wps) d.append(el('small', {}, (st.j.waypoints || []).some(w => w.name) ? `Острова и берега по дороге: ${wps} — они в панели слева` : `Точек по тексту книги в пути: ${wps} — они в панели остановки «${a.name}»`));
  const nav = el('div', {class: 'nav'}), go = (t, f) => { const x = el('button', {type: 'button'}, t); x.onclick = () => { legPopup?.remove(); f(); }; nav.append(x); };
  go(`← ${a.name}`, () => { stopPlay(); setT(i - 1, false); });
  go('▶ Проехать', () => { stopPlay(); setT(i - 1, false); st.until = i; startPlay(); });
  go(`${b.name} →`, () => { stopPlay(); setT(i, false); });
  d.append(nav);
  legPopup?.remove();
  if (!st.playing) renderLeg(i);  // the panel tells the leg while its card is open
  legPopup = new maplibregl.Popup({closeButton: true, maxWidth: '300px', offset: 10}).setLngLat(at).setDOMContent(d).addTo(map);
  legPopup.on('close', () => { if (!st.playing && st.way != null && Number.isInteger(st.t)) renderLeg(null); });
}
map.on('click', 'route-hit', e => {
  if (map.queryRenderedFeatures(e.point, {layers: ['stop-dot', 'wp-dot', 'wp-label', 'near-dot'].filter(x => map.getLayer(x))}).length) return;
  showLeg(e.features[0].properties.idx, e.lngLat);
});
map.on('mouseenter', 'route-hit', () => { map.getCanvas().style.cursor = 'pointer'; });
map.on('mouseleave', 'route-hit', () => { map.getCanvas().style.cursor = ''; });


/* ---------- events of the way: the traveller stops at each, a card points at the place ---------- */
function legEvents(k) {  // k = index of the stop the leg arrives at
  if (st.ev[k]) return st.ev[k];
  const b = st.j.stops[k], seg = st.segs[k - 1], out = [];
  if (!b || !seg) return [];
  (st.j.waypoints || []).forEach((w, n) => {
    if (w.after !== k - 1) return;
    let best = 0, bd = 1e9;  // nearest vertex of the leg gives the place of a text point on it
    seg.coords.forEach((c, m) => { const d = (c[0] - w.lon) ** 2 + (c[1] - w.lat) ** 2; if (d < bd) { bd = d; best = m; } });
    out.push({f: seg.cum[best] / (seg.km || 1), title: w.name || wpHead(w), text: w.name ? w.text : w.quote_tr || w.quote, para: `глава ${w.passage}`, wp: n, isle: w.name ? w : null});
  });
  // passages of one kind on the same leg (two about the same hurricane) make one event with several passages
  // a term or theme with a box (verst post: Russian roads; photos of the Oberland) fits only the legs ending inside it
  const inBox = t => !t.bbox || (b.lon >= t.bbox[0] && b.lat >= t.bbox[1] && b.lon <= t.bbox[2] && b.lat <= t.bbox[3]);
  const mine = t => (!t.journeys || t.journeys.includes(st.jkey)) && inBox(t);
  const kind = e => { const m = /^([^:—]{3,40})[:—]/.exec(e.why || ''); if (m) return m[1].trim().toLowerCase();
    const t = (st.gloss || []).find(g => g.scene && !g.place && !g.nogroup && mine(g) && g.re.test(`${e.why || ''} ${e.text}`)); return t ? t.id : null; };
  const groups = [];
  (b.on_way || []).forEach(e => {
    const kd = kind(e), g = kd && groups.find(x => x.kd === kd), part = {title: e.why, text: e.text, para: e.para, heading: e.heading};
    if (g) g.parts.push(part); else groups.push({kd, parts: [part]});
  });
  groups.forEach((g, n) => {
    const p0 = g.parts[0], many = g.parts.length > 1, m = many && /^([^:—]{3,40})[:—]/.exec(p0.title || '');
    out.push({f: (n + 1) / (groups.length + 1), approx: true, title: m ? m[1].trim() : p0.title, text: p0.text, para: p0.para, heading: p0.heading,
              parts: g.parts, all: g.parts.map(x => `${x.title || ''} ${x.text}`).join(' ')});
  });
  out.sort((x, y) => x.f - y.f);
  out.forEach((e, n) => {
    e.f = Math.max(0.06, Math.min(0.94, e.f)); if (n && e.f < out[n - 1].f + 0.04) e.f = Math.min(0.96, out[n - 1].f + 0.04);
    const hit = (st.gloss || []).filter(t => mine(t) && t.re.test(e.all || `${e.title || ''} ${e.text}`));
    e.terms = hit.filter(t => !t.scene);
    e.title = e.title ? e.title[0].toUpperCase() + e.title.slice(1) : e.terms[0]?.title || 'В пути';
    e.k = k; e.n = n;
    // photos of the place first, then pictures of the scene, then of the terms; neighbouring events start from different pictures
    const seen = new Set(), ph = hit.filter(t => t.place).flatMap(t => t.images),
          sc = hit.filter(t => t.scene && !t.place).flatMap(t => t.images), rot = sc.length ? (k * 7 + n) % sc.length : 0;
    e.imgs = [...ph, ...sc.slice(rot), ...sc.slice(0, rot), ...e.terms.flatMap(t => t.images)].filter(m => !seen.has(m.page) && seen.add(m.page));
    if (e.isle) { const m = e.isle.image; e.terms = []; e.imgs = m ? [{...m, page: m.page_url, src: commonsImg(m.page_url, 640)}] : []; }
  });
  return st.ev[k] = out;
}
let evPopup = null;
// The popup stands above the traveller; with a picture it can be taller than the room over him: glide the map until the whole card is seen.
function fitPopup(pop) {
  const go = () => {
    const c = pop.getElement()?.querySelector('.maplibregl-popup-content'); if (!c || !pop.isOpen()) return;
    const r = c.getBoundingClientRect(), pad = padding(), narrow = innerWidth < 760, m = 12, story = $('story');
    const box = {t: m, b: (narrow && !story.classList.contains('collapsed') ? story : document.querySelector('.scrub')).getBoundingClientRect().top - m, l: narrow ? m : pad.left - 28, r: innerWidth - (narrow ? m : 56)};
    const dy = r.top < box.t || r.height > box.b - box.t ? r.top - box.t : Math.max(0, r.bottom - box.b), dx = r.left < box.l ? r.left - box.l : Math.max(0, r.right - box.r);
    if (Math.abs(dx) > 1 || Math.abs(dy) > 1) map.panBy([dx, dy], {duration: reduceMotion ? 0 : 500});
  };
  requestAnimationFrame(go);
  pop.getElement()?.querySelectorAll('img').forEach(g => { if (!g.complete) g.addEventListener('load', go, {once: true}); });
}
function showEvent(e, paused) {
  const evs = legEvents(e.k), d = el('div', {class: 'wp-pop ev'}), im = e.imgs[0];
  d.append(el('b', {}, `${e.isle ? 'По дороге' : 'Событие в пути'} · ${e.n + 1} из ${evs.length}`));
  if (im) { const g = el('img', {src: im.src, alt: im.title || ''}); g.onerror = () => g.remove(); d.append(g); }
  d.append(el('strong', {}, e.title), e.isle ? el('p', {}, e.text) : el('q', {}, e.text.length > 190 ? e.text.slice(0, e.text.lastIndexOf(' ', 180)) + '…' : e.text));
  if (e.parts?.length > 1) d.append(el('small', {}, `Отрывков книги об этом: ${e.parts.length}`));
  if (e.terms.length) d.append(el('small', {}, 'Что это: ' + e.terms.map(t => t.title.toLowerCase()).join(', ')));
  const nav = el('div', {class: 'nav'}), more = el('button', {type: 'button'}, e.isle ? 'Подробнее' : 'Что произошло'), go = el('button', {type: 'button'}, 'Дальше →');
  more.onclick = () => showEventPage(e); go.onclick = () => { closeStage(); startPlay(); };
  nav.append(more, go); d.append(nav);
  d.onclick = ev => { if (!ev.target.closest('button')) showEventPage(e); };
  evPopup?.remove();
  evPopup = new maplibregl.Popup({closeButton: true, closeOnClick: false, maxWidth: '280px', offset: 26, anchor: 'bottom', className: 'ev-pop'}).setLngLat(st.me).setDOMContent(d).addTo(map);
  fitPopup(evPopup);
  if (paused) { $('play').textContent = '▶ Дальше'; }
  if (paused && e.isle) {  // an island is only passed by: the card leaves by itself after the time of reading, unless it is opened, closed or stopped
    const pop = evPopup, at = st.t; let gone = false; pop.on('close', () => { gone = true; });
    clearTimeout(st.autoT);
    st.autoT = setTimeout(() => { st.autoT = null; if (!gone && !st.playing && st.t === at && $('stage').hidden) startPlay(); else if (!st.playing) $('play').textContent = '▶ Дальше'; },
      Math.min(16000, 3500 + e.text.length * 38) / Math.sqrt(st.speed));
    $('play').textContent = '❚❚ Стоп';
  }
}
function inlinePic(list, k, back, cls) {  // a small picture set into the text; the text flows around it, a click enlarges
  const m = list[k], f = el('figure', {class: 'inpic ' + (cls || '')}), b = el('button', {type: 'button', title: 'Увеличить'});
  const g = el('img', {src: m.src, alt: m.title || '', loading: 'lazy'}); g.onerror = () => f.remove();
  b.append(g); b.onclick = () => showPics(list, k, back);
  f.append(b, el('figcaption', {}, [m.title, m.author, m.year].filter(Boolean).join(' · ')));
  return f;
}
function showPics(list, k, back) {
  const m = list[k], n = list.length, box = el('div', {class: 'pic'}), im = el('div', {class: 'im'}), cap = el('div', {class: 'cap'});
  im.append(el('img', {src: m.src.replace('width=640', 'width=1280'), alt: m.title || ''}));
  cap.append(el('h4', {}, m.title || ''), el('div', {class: 'meta2'}, [m.author || 'автор не указан', m.year, m.licence].filter(Boolean).join(' · ')));
  const src = el('p'); src.append(el('a', {href: m.page, target: '_blank', rel: 'noopener'}, 'Источник изображения')); cap.append(src);
  const nav = el('div', {class: 'nav'}), bk = el('button', {type: 'button'}, '← К событию'); bk.onclick = back; nav.append(bk);
  if (n > 1) {
    const a = el('button', {type: 'button'}, '← Предыдущее'), b = el('button', {type: 'button'}, 'Следующее →');
    a.onclick = () => showPics(list, (k + n - 1) % n, back); b.onclick = () => showPics(list, (k + 1) % n, back);
    nav.append(a, el('span', {class: 'meta2'}, `${k + 1} из ${n}`), b);
  }
  cap.append(nav); box.append(im, cap);
  const until = st.until; openStage('Изображение', box); st.until = until;
}
function showEventPage(e) {
  const a = st.j.stops[e.k - 1], b = st.j.stops[e.k], box = el('div', {class: 'pg evpg'}), until = st.until, back = () => showEventPage(e);
  box.append(el('h1', {}, e.title), el('p', {class: 'sub'}, `В пути: ${a.name_then || a.name} → ${b.name_then || b.name}` + (e.approx ? ' · место на линии условное' : '')));
  if (e.isle) { if (e.imgs.length) box.append(inlinePic(e.imgs, 0, back, '')); box.append(passBody(e.isle)); }
  const parts = e.isle ? [] : e.parts || [e]; let used = e.isle ? e.imgs.length : 0;
  parts.forEach((x, n) => {  // each passage gets its own picture set into the text while there are pictures
    if (parts.length > 1 && x.title) box.append(el('h4', {class: 'evh'}, x.title[0].toUpperCase() + x.title.slice(1)));
    const q = el('blockquote');
    if (n < e.imgs.length) { q.append(inlinePic(e.imgs, n, back, n % 2 ? 'left' : '')); used = n + 1; }
    q.append(`«${dash(x.text)}»`, el('cite', {}, [x.para, x.heading].filter(Boolean).join(' · '))); box.append(q);
  });
  if (e.imgs.length > used) {
    const row = el('div', {class: 'inrow'}); e.imgs.slice(used, used + 6).forEach((_, n) => row.append(inlinePic(e.imgs, used + n, back, 'sm'))); box.append(row);
  }
  e.terms.forEach(t => {
    const sec = el('div', {class: 'term'}); sec.append(el('h3', {}, t.title));
    const k = e.imgs.findIndex(m => m.page === t.images[0]?.page);
    if (k > 0) sec.append(inlinePic(e.imgs, k, back));
    paras(t.text_ru).forEach(h => sec.insertAdjacentHTML('beforeend', h));
    if (t.origin) { const o = el('p'); o.append(el('b', {}, 'Откуда слово: '), `${t.origin.lang} ${t.origin.word}${t.origin.meaning ? ` — ${t.origin.meaning}` : ''} · `, el('a', {href: t.origin.source_url, target: '_blank', rel: 'noopener'}, t.origin.source_title || 'источник')); sec.append(o); }
    if (t.book_glossary) { const g = el('p'); g.append(el('b', {}, 'В списке морских слов при книге: '), `«${t.book_glossary.quote}» `, el('cite', {}, [t.book_glossary.by, t.book_glossary.edition].filter(Boolean).join(', '))); sec.append(g); }
    const s = el('p', {class: 'sub'}); s.append('Источник: ', el('a', {href: t.source_url, target: '_blank', rel: 'noopener'}, t.source_title || 'ссылка'), ` — «${t.quote}»`); sec.append(s);
    box.append(sec);
  });
  if (!e.isle && (e.terms.length || e.imgs.length)) box.append(el('p', {class: 'sub clr'}, 'Картинки и объяснения подобраны по открытым источникам к теме события; это не изображения самого плавания. Редактор ещё не утвердил.'));
  if (e.wp != null) { const w = el('button', {type: 'button', class: 'where'}, 'Показать точку на карте'); w.onclick = () => showWp(e.wp, true); box.append(w); }
  const go = el('button', {type: 'button', class: 'where'}, 'Дальше по маршруту →'); go.onclick = () => { closeStage(); startPlay(); }; box.append(go);
  openStage(e.isle ? 'По дороге' : 'Событие в пути', box); st.until = until;
}

/* ---------- playback ---------- */
function tick(ts) {
  if (!st.playing) return;
  const dt = Math.min(0.1, (ts - (st.last || ts)) / 1000) * st.speed; st.last = ts;
  const i = Math.floor(st.t), seg = st.segs[i], f = st.t - i;
  // ~2.5 s per short hop, up to ~9 s for an ocean crossing; the traveller starts and arrives gently
  const dur = seg ? 2.4 + Math.min(6.5, 2.6 * Math.log10(1 + seg.km / 40)) + (st.j.stops[i + 1]?.on_way?.length ? 5 : 0) : 1;  // time to glance at the text of the way
  if (st.hold > 0) { st.hold -= dt; followCam(false); requestAnimationFrame(tick); return; } // linger at a stop
  let t = st.t + dt / dur * (0.3 + 1.4 * Math.sin(Math.PI * f));
  if (Math.floor(t) > i) {  // arrived: a city stops the traveller and opens its card; points on the way show what happened there
    t = i + 1; setT(t, true);
    if (st.until === t) { stopPlay(); return; }
    const h = arriveAt(i + 1);
    if (h < 0) return;
    st.hold = h;
    if (st.t >= st.j.stops.length - 1) { stopPlay(); return; }
    requestAnimationFrame(tick); return;
  }
  const hit = seg && legEvents(i + 1).find(e => e.f > f + 1e-6 && e.f <= t - i);
  if (hit) {  // an event of the way: stop here until the reader presses on
    setT(i + hit.f, true); st.playing = false; $('play').setAttribute('aria-pressed', 'false'); showEvent(hit, true); return;
  }
  setT(t, true);
  if (st.t >= st.j.stops.length - 1 || st.until === st.t) { stopPlay(); return; }
  requestAnimationFrame(tick);
}
const tooShort = x => !(x.quotes?.length || x.city || x.people?.length);
function arriveAt(j) {  // -1: playback paused with a card; else seconds to linger
  const n = st.j.stops.length, s = st.j.stops[j];
  if (st.passUntil != null && j <= st.passUntil) { if (j >= st.passUntil) st.passUntil = null; return 0.5; }  // inside a merged run of points
  if (s.kind === 'stay' || j === n - 1) { pausePlay(); setTimeout(() => showArrive(j, j), 600); return -1; }
  let e = j; while (e + 1 < n - 1 && st.j.stops[e + 1].kind !== 'stay') e++;  // similar points on the way go into one window
  st.passUntil = e > j ? e : null;
  if (st.j.stops.slice(j, e + 1).every(tooShort)) return 0.8;
  pausePlay(); setTimeout(() => showArrive(j, e), 400); return -1;
}
function pausePlay() {
  st.playing = false; meEl.classList.remove('moving'); markPlay();
  $('play').textContent = '▶ Дальше'; $('play').setAttribute('aria-pressed', 'false');
}
function closeArrive() { clearTimeout(st.autoT); st.autoT = null; $('arrive').hidden = true; $('arrive').replaceChildren(); }
function showArrive(j, e) {  // a card over the map, as tall as its text, unfolding smoothly
  if (st.playing || st.t !== j) return;
  const box = $('arrive'), stay = j === e && (st.j.stops[j].kind === 'stay' || j === st.j.stops.length - 1);
  box.replaceChildren();
  const cut = (t, k) => { t = dash(t); return t.length > k ? t.slice(0, t.lastIndexOf(' ', k - 10)) + '…' : t; };
  const close = el('button', {type: 'button', class: 'x', title: 'Закрыть'}, '✕'); close.onclick = closeArrive; box.append(close);
  let text = 0;
  if (stay) {
    const s = st.j.stops[j], c = s.city, hm = s.media.find(m => m.era !== 'now') || s.media[0];
    box.append(el('span', {class: 'eyebrow'}, ['Остановка', dateLine(s)].filter(Boolean).join(' · ')));
    box.append(el('h3', {}, s.name_then || s.name));
    if (s.name_then && s.name_then !== s.name) box.append(el('small', {class: 'now'}, `сегодня ${s.name}`));
    const bk = backEl(s); if (bk) { box.append(bk); text += s.back.text.length; }
    if (hm) { const g = el('img', {src: hm.src, alt: hm.title || ''}); g.onerror = () => g.remove(); g.onclick = () => { closeArrive(); showPlace(j); }; box.append(g, el('small', {class: 'cap'}, [hm.title, hm.year].filter(Boolean).join(', '))); }
    if (c?.summary_ru) { box.append(el('p', {}, c.summary_ru)); text += c.summary_ru.length; }
    else if (st.placeTags?.[s.key]) { const g = st.placeTags[s.key]; box.append(el('p', {}, g[0].toUpperCase() + g.slice(1) + '.')); text += g.length; }
    if (s.quotes?.[0]) { box.append(el('q', {}, cut(s.quotes[0], 260))); text += 200; }
    (st.about?.talks || []).forEach((t, k) => { if (t.stop_i !== j) return; const b = el('button', {type: 'button', class: 'talk'}, `${t.title} →`); b.onclick = () => { closeArrive(); showTalk(k, () => showPlace(j)); }; box.append(b); });
    oldMapsAt(j).filter(m => m.intro_stop === s.key || m.intro_stop === j).forEach(m => {  // before a long land road: the old map of it
      const b = el('button', {type: 'button', class: 'talk'}, `Дальше по суше: ${m.short} →`); b.onclick = () => { closeArrive(); showOldMap(m, j); }; box.append(b); });
    const nav = el('div', {class: 'nav'}), more = el('button', {type: 'button'}, 'Всё о месте'), go = el('button', {type: 'button', class: 'go'}, 'Дальше ▶');
    more.onclick = () => { closeArrive(); showPlace(j); }; go.onclick = () => startPlay();
    nav.append(more, go); box.append(nav);
  } else {
    const run = st.j.stops.slice(j, e + 1).map((s, k) => [s, j + k]).filter(([s]) => !tooShort(s));
    box.append(el('span', {class: 'eyebrow'}, run.length > 1 ? `В пути · ${run.length} места` : 'В пути'));
    run.forEach(([s, k]) => {
      const d = el('div', {class: 'pt'}), h = el('button', {type: 'button', class: 'nm'}, s.name_then || s.name);
      h.onclick = () => { closeArrive(); showPlace(k); };
      d.append(h);
      const bk = backEl(s); if (bk) { d.append(bk); text += s.back.text.length; }
      if (s.city?.kind_then) d.append(el('small', {}, s.city.kind_then));
      const q = s.quotes?.[0] || '';
      if (q) { d.append(el('q', {}, cut(q, run.length > 2 ? 180 : 300))); text += Math.min(q.length, 300); }
      (st.about?.talks || []).forEach((t, n) => { if (t.stop_i !== k) return; const b = el('button', {type: 'button', class: 'talk'}, `${t.title} →`); b.onclick = () => { closeArrive(); showTalk(n, () => showPlace(k)); }; d.append(b); text += 150; });
      box.append(d);
    });
    const nav = el('div', {class: 'nav'}), go = el('button', {type: 'button', class: 'go'}, 'Дальше ▶'), bar = el('i', {class: 'bar'});
    go.onclick = () => startPlay(); nav.append(go); box.append(nav, bar);
    const ms = Math.min(16000, 3500 + text * 38) / Math.sqrt(st.speed);  // time to read, then the journey goes on by itself
    bar.style.animationDuration = ms + 'ms';
    st.autoT = setTimeout(() => { if (!$('arrive').hidden) startPlay(); }, ms);
    $('play').textContent = '❚❚ Стоп';
  }
  box.hidden = false;
  box.animate([{opacity: 0, transform: 'translateY(14px) scale(.97)', clipPath: 'inset(0 0 100% 0 round 6px)'},
               {opacity: 1, transform: 'none', clipPath: 'inset(0 0 0 0 round 6px)'}], {duration: 650, easing: 'cubic-bezier(.2,.7,.2,1)'});
}
function startPlay() {
  if (st.t >= st.j.stops.length - 1) { setT(0, false); st.passUntil = null; }
  closeStage(); closeArrive();  // the map takes the screen while travelling
  st.playing = true; st.last = 0; st.hold = 0; legPopup?.remove(); evPopup?.remove();
  $('play').textContent = '❚❚ Стоп'; $('play').setAttribute('aria-pressed', 'true');
  requestAnimationFrame(tick);
}
function stopPlay() {
  if (st.autoT) { clearTimeout(st.autoT); st.autoT = null; }
  st.playing = false; st.until = null;
  $('play').textContent = '▶ Вперёд'; meEl.classList.remove('moving'); markPlay(); $('play').setAttribute('aria-pressed', 'false');
}

/* ---------- stop list ---------- */
function buildList() {
  const ol = $('list-items'); ol.replaceChildren();
  st.j.stops.forEach((s, k) => {
    const p = parseDate(s.arrived), b = el('button', {type: 'button', 'data-i': k});
    b.append(el('span', {class: 'n'}, String(k + 1)), el('span', {}, s.name),
             el('span', {class: 'd'}, p ? fmt(p) : k === 0 ? 'начало' : ''));
    b.onclick = () => { stopPlay(); setT(k, false); if (innerWidth < 760) toggleList(false); };
    s._hay = [s.name, s.name_en, s.heading, ...(s.quotes || []), ...(s.people || []).map(x => x.name)].join(' ').toLowerCase();
    const li = el('li'); li.append(b); ol.append(li);
  });
  filterList();
}
function filterList() {
  if (!st.j) return;
  const q = $('q').value.trim().toLowerCase();
  $('list-items').querySelector('.empty')?.remove();
  let shown = 0;
  for (const li of $('list-items').children) {
    const ok = !q || st.j.stops[+li.firstChild.dataset.i]._hay.includes(q);
    li.hidden = !ok; shown += ok;
  }
  if (!shown) $('list-items').append(el('li', {class: 'empty'}, 'Ничего не найдено'));
}
function markList(i) {
  for (const b of $('list-items').querySelectorAll('button')) b.setAttribute('aria-current', +b.dataset.i === i);
  if (!$('list').hidden) $('list-items').querySelector(`[data-i="${i}"]`)?.scrollIntoView({block: 'nearest'});
}
function toggleList(open = $('list').hidden) {
  if (!st.j) return;
  $('list').hidden = !open; $('list-btn').setAttribute('aria-expanded', open);
  if (open) { markList(st.cur); if (innerWidth >= 760) $('q').focus(); }
}
function togglePanel(open) {
  $('story').classList.toggle('collapsed', !open); $('reopen').hidden = open;
  $('collapse').setAttribute('aria-expanded', open);
  (open ? $('collapse') : $('reopen')).focus();
}

/* ---------- controls ---------- */
$('list-btn').onclick = () => toggleList();
$('list-close').onclick = () => toggleList(false);
$('q').oninput = filterList;
$('q').onkeydown = e => {
  if (e.key === 'Enter') $('list-items').querySelector('li:not([hidden]) button')?.click();
  if (e.key === 'Escape') toggleList(false);
};
$('fit').onclick = () => { stopPlay(); $('l-follow').checked = false; fitAll(); };
$('speed').onchange = e => { st.speed = +e.target.value; };
$('collapse').onclick = () => togglePanel(false);
$('reopen').onclick = () => togglePanel(true);
$('share').onclick = async () => {
  const b = $('share');
  try { await navigator.clipboard.writeText(location.href); b.textContent = 'Скопировано'; }
  catch { prompt('Ссылка на остановку:', location.href); }
  setTimeout(() => { b.textContent = 'Ссылка'; }, 1500);
};
$('play').onclick = () => st.playing || st.autoT ? stopPlay() : startPlay();
$('prev').onclick = () => { stopPlay(); setT(Math.ceil(st.t - 1e-6) - 1, false); };
$('next').onclick = () => { stopPlay(); setT(Math.floor(st.t + 1e-6) + 1, false); };
// on a phone the route bar is wider than the screen (16 px a stop) and scrolls sideways; the slider follows the traveller
function keepPos() {
  const b = document.querySelector('.trk-box');
  if (!b || b.scrollWidth <= b.clientWidth + 2) return;
  const p = $('pos'), x = 8 + ((p.value - p.min) / ((p.max - p.min) || 1)) * (b.scrollWidth - 16);
  if (x < b.scrollLeft + 40 || x > b.scrollLeft + b.clientWidth - 40) b.scrollTo({left: x - b.clientWidth / 2, behavior: st.playing ? 'smooth' : 'auto'});
}
addEventListener('resize', keepPos);
function drawTicks(j) {  // a mark per stop under the slider: big for a stay, small for a waypoint; hover — name and date, click — go there
  const box = $('ticks'), tip = $('tick-tip'), n = j.stops.length - 1;
  box.parentElement.style.setProperty('--n', j.stops.length); requestAnimationFrame(keepPos);
  box.replaceChildren();
  j.stops.forEach((s, i) => {
    const t = el('span', {class: 'tick' + (s.kind === 'stay' || i === 0 || i === n ? ' big' : '')});
    t.style.left = `calc(8px + (100% - 16px) * ${n ? i / n : 0})`;
    const d = (s.arrived || '').length === 10 ? (ymd(s.arrived) || []).join(' ') : (s.arrived || '');
    t.onmouseenter = () => { tip.replaceChildren(el('b', {}, `${i + 1}. ${s.name_then || s.name}`), d ? el('small', {}, d) : '');
      tip.hidden = false; tip.style.left = t.style.left; };
    t.onmouseleave = () => { tip.hidden = true; };
    t.onclick = () => { tip.hidden = true; stopPlay(); setT(i, false); };
    box.append(t);
  });
}
$('pos').oninput = e => { stopPlay(); setT(e.target.value / 100, false); };
addEventListener('keydown', e => {
  const tg = e.target.tagName;
  if ((tg === 'INPUT' && e.target.type !== 'checkbox') || tg === 'SELECT') return;
  const k = e.key.toLowerCase();
  if (k === 'l' || k === 'д') { e.preventDefault(); toggleList(); return; }
  if (k === 'f' || k === 'а') { $('fit').click(); return; }
  if (e.key === 'Escape' && !$('stage').hidden) { closeStage(); return; }
  if (e.key === 'Escape' && !$('list').hidden) { toggleList(false); return; }
  if (e.key === 'ArrowRight') $('next').click();
  else if (e.key === 'ArrowLeft') $('prev').click();
  else if (e.key === ' ' && e.target.tagName !== 'BUTTON') { e.preventDefault(); $('play').click(); }
});
$('l-borders').onchange = e => ['polity', 'polity-line', 'polity-label'].forEach(l =>
  map.setLayoutProperty(l, 'visibility', e.target.checked ? 'visible' : 'none'));
$('l-relief').onchange = e => map.setLayoutProperty('relief', 'visibility', e.target.checked ? 'visible' : 'none');
$('l-globe').onchange = e => map.setProjection({type: e.target.checked ? 'globe' : 'mercator'});
$('l-follow').onchange = e => { if (e.target.checked && st.j) flyToStop(st.cur, false); };
// maps of the time under the route: the journey's old sheets warped to the map (tools/oldmap_layer.py)
let oldP = null, oldOn = [];
async function oldLayers() {
  oldP ??= fetch('data/oldlayers.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : {}).catch(() => ({}));
  const all = await oldP, L = all[st.j?.journey || st.jkey] || [], on = $('l-old').checked;
  $('l-old-w').hidden = !L.length;
  oldOn.forEach(id => { if (map.getLayer(id)) map.removeLayer(id); if (map.getSource(id)) map.removeSource(id); });
  oldOn = [];
  $('b-old').textContent = on && L.length ? ' Старые карты: ' + L.map(m => `${m.short} (${m.author.split(';')[0]}, ${m.license})`).join('; ') + '.' : '';
  if (!on) return;
  for (const m of L) {
    const id = 'old-' + m.id;
    map.addSource(id, {type: 'image', url: m.img, coordinates: m.coords});
    map.addLayer({id, type: 'raster', source: id, paint: {'raster-opacity': 0.92, 'raster-fade-duration': 0}}, 'route-case');
    oldOn.push(id);
  }
}
$('l-old').onchange = oldLayers;

map.on('click', 'stop-dot', e => { stopPlay(); setT(e.features[0].properties.idx, false); });
let tip = null;
map.on('mouseenter', 'stop-dot', e => {
  map.getCanvas().style.cursor = 'pointer';
  const s = st.j.stops[e.features[0].properties.idx], m = s.media.find(x => x.era !== 'now') || s.media[0], d = el('div', {class: 'wp-pop tip'}), p = parseDate(s.arrived);
  if (m) { const img = el('img', {src: m.src, alt: ''}); img.onerror = () => img.remove(); d.append(img); }
  d.append(el('strong', {}, s.name_then || s.name), el('small', {}, [p && fmt(p), m && [m.title, m.year].filter(Boolean).join(', ')].filter(Boolean).join(' · ')));
  tip?.remove();
  tip = new maplibregl.Popup({closeButton: false, closeOnClick: false, maxWidth: '240px', offset: 12, className: 'tip-pop'}).setLngLat([s.lon, s.lat]).setDOMContent(d).addTo(map);
});
map.on('mouseleave', 'stop-dot', () => { map.getCanvas().style.cursor = ''; tip?.remove(); tip = null; });
map.on('dragstart', e => { if (st.playing && e.originalEvent) $('l-follow').checked = false; });

map.once('style.load', async () => {
  st.index = await fetch('data/index.json', {cache: 'no-cache'}).then(r => r.json());
  st.gloss = (await fetch('data/glossary.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => [])).map(t => ({...t, re: new RegExp(t.stems.join('|'), 'i'), images: t.images || (t.image ? [t.image] : [])}));
  st.wiki = await fetch('data/wiki.json').then(r => r.json()).catch(() => ({}));  // Q -> best Wikipedia article (tools/wiki_links.py)
  st.people = {};  // own pages of participants; a second key of the same person points to the same page
  for (const p of await fetch('data/people/index.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => []))
    for (const k of [p.key, ...(p.alias_keys || [])]) st.people[k] = p;
  st.scenes = await fetch('data/scenes.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => ({}));
  st.oldmaps = await fetch('data/oldmaps.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => ({}));
  st.avv = await fetch('data/avvakum.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => ({}));
  st.docs = await fetch('data/docs.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => ({}));
  st.news = await fetch('data/newspapers.json', {cache: 'no-cache'}).then(r => r.json()).catch(() => ({}));  // tools/build_newspapers.py
  st.events = {};
  for (const x of st.index) st.events[x.journey] = await fetch(`data/events/${x.journey}.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null);
  const [hk, hs] = decodeURIComponent(location.hash.slice(1)).split('/');
  // the book comes from the link (#journey/stop), else from the address (/<slug>/), else the first one
  const slug = location.pathname.split('/').filter(Boolean).pop();
  const key = st.index.some(x => x.journey === hk) ? hk : (st.index.find(x => x.slug === slug) || st.index[0]).journey;
  // a book chosen without a stop: back where the reader stopped last time, else its title page
  let saved = null; try { saved = localStorage.getItem('ltsgo:stop:' + key); } catch (e) {}
  if ((hs == null || hs === '') && +saved > 0) openJourney(key, +saved);
  else openJourney(key, +hs || 0, hs == null || hs === '');
});
