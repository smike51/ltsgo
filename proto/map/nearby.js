/* Places the way passes by (islands, coasts, towns) and places the book tells about without going there
   (data/nearby/<journey>.json, made by tools/build_nearby.py). A book without that file shows nothing.
   Kept apart from app.js and uses its globals (st, map, el, esc, dash, openStage, showPics, renderStop, renderLeg, legEvents):
   - hollow circles on the map; a click opens the card of the place;
   - a list in the panel of the leg and of the stop the leg starts from;
   - a place the ship passes is an event of the way, so «Вперёд» halts there. */
(() => {
  let N = [], owner = null;
  const REL = {passed: 'мимо этого места идёт путь', told: 'путь на карте сюда не заходит — книга рассказывает'};
  const ofLeg = k => N.map((p, n) => ({...p, n})).filter(p => p.k === k);
  const pic = (p, w) => p.image ? commonsImg(p.image.url, w) : '';
  const pics = p => [{src: pic(p, 1280), title: p.image.title, author: p.image.author, year: p.image.year, licence: p.image.licence, page: p.image.url}];

  function item(p) {
    const b = el('button', {type: 'button'}), t = el('span');
    const im = p.image ? el('img', {class: 'ph', src: pic(p, 120), alt: '', loading: 'lazy'}) : el('span', {class: 'ph'});
    t.append(el('b', {}, p.name_then && p.name_then !== p.name ? `${p.name} · в книге «${p.name_then}»` : p.name), el('small', {}, p.tagline || p.kind));
    b.append(im, t); b.onclick = () => card(p.n); return b;
  }
  function list(k) {  // the places of the leg that arrives at stop k
    const all = ofLeg(k), by = all.filter(p => p.rel === 'passed'), told = all.filter(p => p.rel !== 'passed');
    if (!all.length) return null;
    const box = el('div', {class: 'near'}), to = st.j.stops[k];
    if (by.length) { box.append(el('span', {class: 'eyebrow'}, `Мимо чего идёт путь к месту «${to.name}» (${by.length})`)); by.forEach(p => box.append(item(p))); }
    if (told.length) {
      box.append(el('span', {class: 'eyebrow'}, `О чём ещё рассказывает книга (${told.length})`));
      told.slice(0, 4).forEach(p => box.append(item(p)));
      if (told.length > 4) { const d = el('details'); d.append(el('summary', {}, `Ещё ${told.length - 4}`)); told.slice(4).forEach(p => d.append(item(p))); box.append(d); }
    }
    return box;
  }

  function card(n) {
    const p = N[n], box = el('div', {class: 'pg place near-pg'}), a = st.j.stops[p.k - 1], b = st.j.stops[p.k];
    box.innerHTML = `<div class="hero">${p.image ? `<figure><img src="${esc(pic(p, 800))}" alt="${esc(p.image.title)}"><figcaption>${esc([p.image.title, p.image.author, p.image.year, p.image.licence].filter(Boolean).join(' · '))}</figcaption></figure>` : ''}
      <div><h1>${esc(p.name)}</h1>
        <p class="sub">${esc([p.name_then && p.name_then !== p.name ? `в книге: ${p.name_then}` : '', p.kind, `${a.name} → ${b.name}`].filter(Boolean).join(' · '))}</p>
        <span class="rel">${esc(REL[p.rel] || REL.told)}</span></div></div>
      ${withRefs(p.text, p.src)}
      ${p.quote ? `<h3>В книге</h3><blockquote>«${esc(dash(p.quote).replace(/^«|»$/g, ''))}»<cite>${esc(p.para || '')}</cite></blockquote>` : ''}
      ${p.ident ? `<h3>Почему это место</h3>${withRefs(p.ident.text, p.ident.src)}` : ''}
      ${p.today ? `<h3>Сегодня</h3>${withRefs(p.today.text, p.today.src)}` : ''}
      <div class="nav"></div>
      ${p.wiki_url ? `<p><a href="${esc(p.wiki_url)}" target="_blank" rel="noopener">Статья в Википедии</a></p>` : ''}
      <p class="sub">Собрано по открытым источникам, у каждого факта — источник и цитата; редактор ещё не утвердил.</p>
      <details><summary>Источники (${(p.facts || []).length})</summary><ol class="srcs">${(p.facts || []).map(f =>
        `<li id="src-${+f.n}" value="${+f.n}">${esc(f.text_ru)} ${f.source_url ? `<a href="${esc(f.source_url)}" target="_blank" rel="noopener" title="${esc(f.quote || '')}">${esc(f.source_title || 'источник')}</a>` : `<cite>${esc(f.source_title || 'текст книги')}</cite>`}</li>`).join('')}</ol></details>`;
    const im = box.querySelector('.hero img');
    if (im) { im.onclick = () => showPics(pics(p), 0, () => card(n)); im.onerror = () => im.closest('figure').remove(); }
    const nav = box.querySelector('.nav'), go = (t, f) => { const x = el('button', {type: 'button'}, t); x.onclick = f; nav.append(x); };
    if (n > 0) go(`← ${N[n - 1].name}`, () => card(n - 1));
    go('Показать на карте', () => { closeStage(); map.easeTo({center: [p.lon, p.lat], zoom: Math.max(map.getZoom(), 4.5), padding: padding(), duration: reduceMotion ? 0 : 900}); });
    if (n < N.length - 1) go(`${N[n + 1].name} →`, () => card(n + 1));
    const until = st.until; openStage('Место по пути', box); st.until = until;
  }

  function draw() {  // hollow circles; those of the leg ahead are stronger
    if (!map.getSource('stops')) return;
    const data = {type: 'FeatureCollection', features: N.map((p, n) => ({type: 'Feature', properties: {n, name: p.name, on: p.k === (st.way ?? st.cur + 1), passed: p.rel === 'passed'},
      geometry: {type: 'Point', coordinates: [p.lon, p.lat]}}))};
    if (map.getSource('near')) { map.getSource('near').setData(data); return; }
    if (!N.length) return;
    map.addSource('near', {type: 'geojson', data});
    const under = map.getLayer('stop-dot') ? 'stop-dot' : undefined;
    map.addLayer({id: 'near-dot', type: 'circle', source: 'near', minzoom: 1.5, paint: {'circle-radius': ['case', ['get', 'on'], 6, 4.5], 'circle-color': '#F8F9F5',
      'circle-opacity': ['case', ['get', 'on'], 1, .75], 'circle-stroke-width': 1.8, 'circle-stroke-color': ['case', ['get', 'passed'], '#2F7385', '#8A7A55']}}, under);
    map.addLayer({id: 'near-lbl', type: 'symbol', source: 'near', minzoom: 3.2, layout: {'text-field': ['get', 'name'], 'text-font': ['Noto Sans Italic'], 'text-size': 11.5,
      'text-offset': [0, .9], 'text-anchor': 'top', 'text-optional': true}, paint: {'text-color': ['case', ['get', 'passed'], '#235A69', '#6B5D3C'], 'text-halo-color': '#F8F9F5', 'text-halo-width': 1.4}});
    map.on('click', 'near-dot', e => { if (!map.queryRenderedFeatures(e.point, {layers: ['stop-dot']}).length) card(e.features[0].properties.n); });
    map.on('mouseenter', 'near-dot', () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', 'near-dot', () => { map.getCanvas().style.cursor = ''; });
  }

  function load() {  // once per book
    if (owner === st.j) return;
    const j = owner = st.j; N = [];
    fetch(`data/nearby/${j.journey || st.jkey}.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : []).catch(() => []).then(d => {
      if (st.j !== j) return;
      N = d.places || []; st.ev = {};
      draw(); if (st.cur >= 0) stopList(st.cur); if (st.way != null) legList(st.way);
    });
  }
  function stopList(i) {
    document.querySelectorAll('#stop .near').forEach(x => x.remove());
    const l = list(i + 1); if (l) $('s-way').after(l);
  }
  function legList(k) {
    document.querySelectorAll('#leg .near').forEach(x => x.remove());
    const l = k == null ? null : list(k); if (l) $('leg').querySelector('.legnav')?.before(l);
  }

  const stop0 = renderStop, leg0 = renderLeg, ev0 = legEvents, page0 = showEventPage;
  renderStop = function (i) { const r = stop0(i); load(); stopList(i); draw(); return r; };
  renderLeg = function (k) { const r = leg0(k); legList(k); draw(); return r; };
  legEvents = function (k) {
    if (st.ev[k]) return st.ev[k];
    const out = ev0(k), seg = st.segs[k - 1], by = ofLeg(k).filter(p => p.rel === 'passed');
    if (!by.length || !seg) return out;
    by.forEach(p => {
      let best = 0, bd = 1e9;
      seg.coords.forEach((c, m) => { const d = (c[0] - p.lon) ** 2 + (c[1] - p.lat) ** 2; if (d < bd) { bd = d; best = m; } });
      out.push({f: seg.cum[best] / (seg.km || 1), title: `Мимо: ${p.name}`, text: p.quote || p.tagline || '', para: p.para, near: p.n, terms: [], imgs: p.image ? pics(p).map(m => ({...m, src: pic(p, 640)})) : []});
    });
    out.sort((x, y) => x.f - y.f);
    out.forEach((e, n) => { e.f = Math.max(.06, Math.min(.94, e.f)); if (n && e.f < out[n - 1].f + .04) e.f = Math.min(.96, out[n - 1].f + .04); e.k = k; e.n = n; });
    return st.ev[k] = out;
  };
  showEventPage = function (e, ...rest) { return e.near != null ? card(e.near) : page0(e, ...rest); };
  if (st.j && st.cur >= 0) renderStop(st.cur);
})();
