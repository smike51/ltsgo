/* Coins and prices of the books — «Сколько это стоило» (data/money.json, made by tools/build_money.py).
   Kept apart from app.js and uses its globals (st, el, esc, dash, openStage, closeStage, setT, stopPlay, showPics, renderStop):
   - every amount of money in a quote of the book gets the hint «≈ N ₽ сегодня» and opens the page;
   - the stop panel lists the prices the book names at this stop;
   - the title page of the book and the button under the title open the page: the method, the coins, all the prices. */
(() => {
  let M = null, RX = null, RXJ = null, PH = new Map();
  const jk = () => st.jkey || st.j?.journey;
  const R = () => M?.ruble?.[jk()];

  // today's roubles, rounded for reading
  const sp = n => n.toLocaleString('ru-RU').replace(/\u00a0/g, ' ');
  function rubs(v) {
    if (v >= 1e9) return `${sp(+(v / 1e9).toFixed(v < 1e10 ? 1 : 0))} млрд ₽`;
    if (v >= 1e6) return `${sp(+(v / 1e6).toFixed(v < 1e7 ? 1 : 0))} млн ₽`;
    const step = v < 100 ? 5 : v < 1000 ? 10 : v < 10000 ? 100 : 1000;
    return `${sp(Math.max(step === 5 ? 1 : step, Math.round(v / step) * step))} ₽`;
  }
  function range(lo, hi) {  // ≈ 1 800–10 700 ₽, ≈ 13–77 млрд ₽
    const a = rubs(lo), b = rubs(hi);
    if (a === b) return `≈ ${a}`;
    const ua = a.replace(/^[\d ,]+/, ''), ub = b.replace(/^[\d ,]+/, '');
    return ua === ub ? `≈ ${a.slice(0, -ua.length).trim()}–${b}` : `≈ ${a}–${b}`;
  }
  // roubles of the time: 1 р. 20 к., 40 к., 48 000 р.
  function then(r) {
    if (r >= 1000) return `${sp(Math.round(r))} р.`;
    const rr = Math.floor(r + 1e-9), k = Math.round((r - rr) * 100);
    if (r < 0.01) return `${(r * 100).toFixed(2).replace('.', ',')} к.`;
    return [rr ? `${rr} р.` : '', k ? `${k} к.` : ''].filter(Boolean).join(' ') || '0 к.';
  }
  const who = () => st.about?.traveller || (jk() === 'goncharov-1852' ? 'Гончаров' : 'Карамзин');
  const whose = () => (jk() === 'goncharov-1852' ? 'Гончарова' : 'Карамзина');
  const prices = () => M?.prices?.[jk()] || [];
  const coins = () => (M?.coins || []).filter(c => c.journeys.includes(jk()));

  function index() {  // the phrases with amounts of this book, longest first
    RXJ = jk(); PH = new Map();
    // only a phrase with a money word and more than one word: «восемь» or «доллар» alone would light up anywhere
    const UNIT = /рубл|руб\.|р\.|коп|к\.|гривен|полтин|талер|грош|гульден|луидор|экю|ливр|(^|\s)су($|\s)|франк|гине|шиллинг|шильник|пенс|пенни|стерл|доллар|пиастр|реал|цент|червон|таил|асс/i;
    prices().forEach((p, k) => p.amounts.forEach(a => { if (!PH.has(a.phrase) && UNIT.test(a.phrase) && /\s/.test(a.phrase)) PH.set(a.phrase, {...a, k}); }));
    const list = [...PH.keys()].sort((a, b) => b.length - a.length).map(s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+'));
    RX = list.length ? new RegExp(`(?<![а-яёА-ЯЁ])(?:${list.join('|')})(?![а-яёА-ЯЁ])`, 'g') : null;
  }
  const tip = a => `${range(a.lo, a.hi)} сегодня (оценка): ${then(a.rub)} того времени. Нажмите — как считали`;

  // the hint on the amounts in the book's words: blockquotes and quotes of the stop panel, the stage, the arrival card, popups
  function mark(root) {
    if (!M || !st.j) return;
    if (RXJ !== jk()) index();
    if (!RX) return;
    const nodes = [];
    root.querySelectorAll?.('blockquote, q, .quote').forEach(b => {
      if (b.closest('.price, .money-skip')) return;
      const w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT);
      for (let n; (n = w.nextNode());) if (!n.parentElement.closest('.price, cite, button.ghost') && n.nodeValue.length > 3) nodes.push(n);
    });
    nodes.forEach(n => {
      const s = n.nodeValue; RX.lastIndex = 0;
      if (!RX.test(s)) return;
      RX.lastIndex = 0;
      const f = document.createDocumentFragment(); let last = 0, m;
      while ((m = RX.exec(s))) {
        const a = PH.get(m[0].replace(/\s+/g, ' ')); if (!a) continue;
        f.append(s.slice(last, m.index));
        const x = el('span', {class: 'price', tabindex: '0', role: 'button', title: tip(a), 'data-ph': a.phrase}, m[0]);
        x.append(el('span', {class: 'pr-now'}, range(a.lo, a.hi)));
        f.append(x); last = m.index + m[0].length;
      }
      if (!last) return;
      f.append(s.slice(last)); n.replaceWith(f);
    });
  }
  let busy = false;
  new MutationObserver(() => {
    if (busy || !M) return; busy = true;
    requestAnimationFrame(() => {
      ['stop', 'leg', 'stage-body', 'arrive'].forEach(id => { const r = $(id); if (r) mark(r); });
      document.querySelectorAll('.maplibregl-popup').forEach(mark);
      const ab = document.querySelector('#stage-body .pg.about');
      if (ab && !ab.querySelector('.money-sec')) aboutSection(ab);
      busy = false;
    });
  }).observe(document.body, {childList: true, subtree: true});
  document.addEventListener('click', e => {
    const x = e.target.closest('.price'); if (!x) return;
    e.preventDefault(); e.stopPropagation(); showMoney(x.dataset.ph);
  }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.classList?.contains('price')) showMoney(e.target.dataset.ph); });

  // the prices of this stop in the stop panel
  function stopBlock(i) {
    let box = $('s-money-box');
    if (!box) {
      box = el('section', {id: 's-money-box'}); box.hidden = true;
      $('s-media-box')?.before(box);
    }
    const rank = {daily: 0, big: 1, aside: 2};
    const here = prices().map((p, k) => [p, k]).filter(([p]) => p.stop_i === i).sort((x, y) => rank[x[0].kind] - rank[y[0].kind] || x[1] - y[1]);
    box.hidden = !here.length; box.replaceChildren();
    if (!here.length) return;
    box.append(el('span', {class: 'eyebrow'}, 'Сколько это стоило'));
    const list = el('div', {class: 'scenes money-list'});
    here.slice(0, 6).forEach(([p]) => {
      const b = el('button', {type: 'button'}), a = p.amounts.filter(x => x.rub < 1000)[0] || p.amounts[0];
      b.append(el('b', {}, p.what || 'Цена в книге'),
        el('small', {}, p.amounts.slice(0, 3).map(x => `${x.phrase} ${range(x.lo, x.hi)}`).join(' · ')));
      b.onclick = () => showMoney(a.phrase); list.append(b);
    });
    box.append(list);
    if (here.length > 6) box.append(el('p', {class: 'note'}, `и ещё ${here.length - 6} — на странице «Сколько это стоило»`));
    const all = el('button', {type: 'button', class: 'ghost'}, 'Монеты, курсы и как считали →'); all.onclick = () => showMoney(); box.append(all);
  }

  // a short section on the title page of the book
  function aboutSection(ab) {
    const r = R(); if (!r || !prices().length) return;
    const sec = el('section', {class: 'money-sec'});
    const cs = coins().filter(c => c.images?.length);
    sec.innerHTML = `<h3>Сколько это стоило</h3>
      <p>Рубль ${esc(whose())} сегодня — <b>${esc(range(r.lo, r.hi))}</b>: столько стоит сейчас простая еда, которую ${esc(r.basket.place)} тех лет покупали на рубль. В книге ${prices().length} мест с ценами
      и ${cs.length} видов монет: что это за монеты, сколько в них серебра или золота и сколько стоила каждая трата сегодняшними деньгами.</p>
      <div class="coinrow">${cs.slice(0, 10).map(c => `<button type="button" data-c="${esc(c.id)}" title="${esc(c.title)}"><img src="${esc(c.images[0].src.replace('width=640', 'width=160'))}" alt="${esc(c.title)}" loading="lazy"><small>${esc(c.title.split(/[,(—]/)[0].trim())}</small></button>`).join('')}</div>
      <button type="button" class="ghost">Монеты, цены книги и как считали →</button>`;
    sec.querySelectorAll('button[data-c]').forEach(b => { b.onclick = () => showMoney(null, b.dataset.c); });
    sec.querySelector('button.ghost').onclick = () => showMoney();
    const before = ab.querySelector('details') || null;
    ab.insertBefore(sec, before);
  }

  const link = (u, t, q) => `<a href="${esc(u)}" target="_blank" rel="noopener"${q ? ` title="«${esc(q)}»"` : ''}>${esc(t)}</a>`;
  function coinHtml(c) {
    const r = R(), metal = {silver: 'серебра', gold: 'золота', copper: 'меди'}[c.metal];
    const ims = c.images || [];
    return `<div class="coin" id="coin-${esc(c.id)}">
      ${ims.length ? `<div class="coin-ims">${ims.map((m, k) => `<figure data-k="${k}"><img src="${esc(m.src)}" alt="${esc(m.title)}" loading="lazy"><figcaption>${esc(m.title)} · ${esc(m.author)} · ${esc(m.licence)} · <a href="${esc(m.page)}" target="_blank" rel="noopener">источник</a></figcaption></figure>`).join('')}</div>` : ''}
      <div><h4>${esc(c.title)}</h4><p>${esc(c.text)}</p>
      <dl>${c.metal_g && metal ? `<dt>Чистого металла</dt><dd>${String(c.metal_g).replace('.', ',')} г ${metal}${c.metal_today ? ` — по сегодняшней цене металла ${esc(rubs(c.metal_today))}` : ''}</dd>` : ''}
        ${c.rub ? `<dt>В рублях ${esc(whose())}</dt><dd>${esc(then(c.rub))} — ${esc(c.how || '')}${c.para ? ` (${esc(c.para)}: «${esc(dash(c.book_quote))}»)` : ''}</dd>` : ''}
        ${c.today ? `<dt>Сегодня, оценка</dt><dd>${esc(range(c.today[0], c.today[1]))}</dd>` : ''}</dl>
      <p class="sub">${c.sources.map(s => link(s.url, s.title, s.quote)).join(' · ')}</p></div></div>`;
  }
  function priceHtml(p, k) {
    const s = p.stop_i != null ? st.j.stops[p.stop_i] : null;
    return `<div class="pr" id="pr-${k}"><b>${esc(p.what || 'Цена в книге')}</b>${s ? ` <a href="#" data-stop="${+p.stop_i}">${esc(s.name_then || s.name)}</a>` : ''}
      <blockquote>«${esc(dash(p.text))}»<cite>${esc([p.para, p.heading].filter(Boolean).join(' · '))}</cite></blockquote>
      <table class="money-skip">${p.amounts.map(a => `<tr><td>${esc(a.phrase)}</td><td>${esc(then(a.rub))}</td><td><b>${esc(range(a.lo, a.hi))}</b></td></tr>`).join('')}</table></div>`;
  }

  // like expenses of the two books side by side
  const BOOK = {'karamzin-1789': ['Карамзин', '1789–1790', 'pisma'], 'goncharov-1852': ['Гончаров', '1852–1854', 'pallada']};
  function compareHtml() {
    const rows = M.compare?.rows; if (!rows?.length) return '';
    const js = Object.keys(BOOK), sum = c => `${c.more ? 'больше ' : ''}${range(c.lo, c.hi).replace('≈ ', '')}`;
    const where = (c, j) => !c.para ? link(c.src.url, 'источник', c.src.quote)
      : j === jk() ? `<a href="#" data-para="${esc(c.para)}">${esc(c.para)}</a>`
      : c.stop_i != null ? `<a href="../${BOOK[j][2]}/#${j}/${c.stop_i}" target="_blank" rel="noopener">${esc(c.para)}</a>` : esc(c.para);
    const cell = (r, j) => `<td data-b="${esc(BOOK[j][0])}">${(r.cells[j] || []).map(c => `<div><b>${esc(sum(c))}</b> ${esc(c.label)} <small>${where(c, j)}</small></div>`).join('')}</td>`;
    const said = j => rows.flatMap(r => r.cells[j] || []).filter(c => c.q).map(c => `<li>${esc(c.label)}: «${esc(dash(c.q))}» <small>${esc(c.para)}</small></li>`).join('');
    return `<h3 id="money-cmp">Две книги рядом: похожие траты</h3>
      <p class="sub">В сегодняшних рублях, оценка: рубль Карамзина ${esc(range(M.ruble[js[0]].lo, M.ruble[js[0]].hi))}, рубль Гончарова ${esc(range(M.ruble[js[1]].lo, M.ruble[js[1]].hi))}.</p>
      <table class="cmp money-skip"><thead><tr><th>Трата</th>${js.map(j => `<th>${BOOK[j][0]}, ${BOOK[j][1]}</th>`).join('')}</tr></thead><tbody>
      ${rows.map(r => `<tr><th scope="row">${esc(r.what)}${r.today ? `<small>Сегодня: ${link(r.today.url, r.today.text, r.today.quote)}</small>` : ''}</th>${js.map(j => cell(r, j)).join('')}</tr>`).join('')}</tbody></table>
      <ul>${M.compare.notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul>
      <details><summary>Слова книг, из которых взяты цены</summary>${js.map(j => `<p><b>${BOOK[j][0]}</b></p><ul>${said(j)}</ul>`).join('')}</details>`;
  }

  function showMoney(phrase, coin) {
    if (!M) return;
    const r = R(), t = M.today, box = el('div', {class: 'pg money'});
    const ps = prices().map((p, k) => [p, k]);
    const group = (kind, title, note) => { const g = ps.filter(([p]) => p.kind === kind); return g.length ? `<h3>${title} (${g.length})</h3>${note ? `<p class="sub">${note}</p>` : ''}${g.map(([p, k]) => priceHtml(p, k)).join('')}` : ''; };
    box.innerHTML = `<h1>Сколько это стоило</h1>
      <p class="sub">Монеты и цены в книге «${esc(st.j.title_ru || '')}» и их цена в сегодняшних рублях · оценка</p>
      <p class="lead">Рубль ${esc(whose())} (${esc(r.label.replace(/^рубль \S+ — /, ''))}) сегодня — <b>${esc(range(r.lo, r.hi))}</b>.
        Столько стоит сейчас простая еда, которую ${esc(r.basket.place)} тех лет покупали на рубль.</p>
      <h3>Как считали</h3>
      <p><b>По еде — это и есть наша цифра.</b> Годовой запас на одного человека (${esc(r.basket.goods.join(', '))}) стоил ${esc(r.basket.place)} ${esc(r.basket.years)} примерно ${esc(then(r.basket.then))},
        сейчас — ${esc(rubs(r.basket.now))}. Делим одно на другое: рубль — около ${esc(rubs(r.basket.value))}. ${esc(r.basket.vary)} вышло бы ${esc(rubs(r.basket.lo))}–${esc(rubs(r.basket.hi))}.
        ${esc(r.basket.how)} Хлеб с тех пор подешевел относительно мяса: по одной ржаной муке рубль — ${esc(rubs(r.basket.bread))}, по одной говядине — ${esc(rubs(r.basket.beef))}.</p>
      <p>Для проверки — два других счёта. ${esc(r.basket.check)}</p>
      <p><b>По серебру.</b> ${esc(r.silver_how[0].toUpperCase() + r.silver_how.slice(1))}. Грамм серебра по учётной цене Банка России на ${esc(t.metal_date)} — ${String(t.silver_rub_g).replace('.', ',')} ₽,
        значит рубль — ${esc(rubs(r.by_silver[0]))}${r.by_silver[1] !== r.by_silver[0] ? `–${esc(rubs(r.by_silver[1]))}` : ''}.</p>
      <p><b>По заработку.</b> ${esc(r.wage_how[0].toUpperCase() + r.wage_how.slice(1))}: рубль — это ${[...new Set(r.days)].map(d => String(d).replace('.', ',')).join('–')} дня такой работы.
        Сегодня МРОТ — ${sp(t.mrot)} ₽ в месяц, около ${sp(t.day_wage)} ₽ за рабочий день (${t.work_days} день в месяце), значит рубль — ${esc(rubs(r.by_wage[0]))}${r.by_wage[1] !== r.by_wage[0] ? `–${esc(rubs(r.by_wage[1]))}` : ''}.</p>
      <p>Чужие деньги переводятся в рубли ${esc(whose())}: ${esc(r.abroad)}</p>
      <p class="sub">Источники: ${[...r.basket.src, ...r.silver_src, r.wage_src, t.metal_src, t.mrot_src].map(s => link(s.url, s.title, s.quote)).join(' · ')}</p>
      ${compareHtml()}
      <h3>Монеты книги (${coins().length})</h3>${coins().map(coinHtml).join('')}
      ${group('daily', `Цены в пути: что ${esc(who())} платил и что видел`)}
      ${group('big', 'Крупные суммы', 'Цены зданий, сокровищ, состояния, торговля — для масштаба.')}
      ${group('aside', 'Цены в отступлениях', 'Суммы из рассуждений автора, не привязанные к месту пути.')}
      <p class="sub">Цены найдены в тексте программой и разобраны вручную; пересчёт — оценка по ясной методике, а не точная цена. Предложение редактору, не проверено человеком.</p>`;
    box.querySelectorAll('.coin').forEach(d => {
      const c = coins().find(x => `coin-${x.id}` === d.id), list = c.images.map(m => ({...m, src: m.src}));
      d.querySelectorAll('figure').forEach(f => { f.onclick = ev => { if (ev.target.closest('a')) return; showPics(list, +f.dataset.k, () => showMoney(null, c.id)); }; });
    });
    box.querySelectorAll('a[data-stop]').forEach(x => { x.onclick = ev => { ev.preventDefault(); closeStage(); stopPlay(); setT(+x.dataset.stop, false); }; });
    box.querySelectorAll('.cmp a[data-para]').forEach(x => { x.onclick = ev => {
      ev.preventDefault();
      const n = ps.findIndex(([p]) => p.para === x.dataset.para), d = box.querySelector(`#pr-${n}`); if (!d) return;
      box.querySelectorAll('.hit').forEach(h => h.classList.remove('hit')); d.classList.add('hit'); d.scrollIntoView({block: 'center'});
    }; });
    openStage('Деньги', box); st.stageStop = null;
    const k = phrase != null ? ps.findIndex(([p]) => p.amounts.some(a => a.phrase === phrase)) : -1;
    const target = k >= 0 ? box.querySelector(`#pr-${k}`) : coin ? box.querySelector(`#coin-${CSS.escape(coin)}`) : null;
    if (target) { target.classList.add('hit'); requestAnimationFrame(() => target.scrollIntoView({block: 'center'})); }
  }
  window.showMoney = showMoney;

  const orig = window.renderStop;
  window.renderStop = function (i) { const r = orig.apply(this, arguments); try { if (M) stopBlock(i); } catch (e) { console.warn(e); } return r; };

  fetch('data/money.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null).then(d => {
    M = d; if (!M) return;
    const b = $('b-money');
    let shown;
    const show = () => { shown = jk(); if (b) b.hidden = !prices().length; if (st.cur >= 0 && st.j) stopBlock(st.cur); };
    if (b) b.onclick = () => showMoney();
    show(); setInterval(() => { if (shown !== jk()) show(); }, 1000);
  });
})();
