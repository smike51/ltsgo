/* The reader: read.html?b=<journey>#<seq>.<n>[-<m>]  (data: read/<journey>.json, read/<journey>/<seq>.json — tools/build_reader.py)
   ?embed=1 — opened over the map in an iframe (reader-links.js): «назад» and the stop marks talk to the map by postMessage.
   § is the map's own: chapter (seq) and paragraph (for the Odyssey: verse of the original) counted from 1. */
(() => {
  const Q = new URLSearchParams(location.search);
  const JK = Q.get('b') || 'karamzin-1789', EMBED = Q.get('embed') === '1';
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const dash = t => String(t || '').replace(/(^|\s)--(?=\s|$)/g, '$1—');  // the old texts write a dash as «--»
  const KEY = 'ltsgo-read-' + JK, PREF = 'ltsgo-read-pref';
  let M = null, CH = null, cur = 0, pref = {};
  try { pref = JSON.parse(localStorage.getItem(PREF)) || {}; } catch (e) {}
  const savePref = () => { try { localStorage.setItem(PREF, JSON.stringify(pref)); } catch (e) {} };

  // look: font size, theme, the original beside the translation
  function look() {
    document.documentElement.style.setProperty('--fs', pref.fs ? pref.fs + 'px' : '');
    document.body.classList.toggle('sepia', pref.theme === 'sepia');
    document.body.classList.toggle('dark', pref.theme === 'dark');
    $('page').classList.toggle('with-orig', !!pref.orig && !!(M?.poem || M?.orig));
    $('orig').setAttribute('aria-pressed', String(!!pref.orig));
  }
  const baseFs = () => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--fs')) || 20;
  $('fs-').onclick = () => { const a = topPara(); pref.fs = Math.max(14, Math.round(baseFs()) - 1); savePref(); look(); a && a.scrollIntoView({block: 'start', behavior: 'instant'}); };
  $('fs+').onclick = () => { const a = topPara(); pref.fs = Math.min(30, Math.round(baseFs()) + 1); savePref(); look(); a && a.scrollIntoView({block: 'start', behavior: 'instant'}); };
  $('theme').onclick = () => { pref.theme = {undefined: 'sepia', light: 'sepia', sepia: 'dark', dark: 'light'}[pref.theme]; savePref(); look(); };
  $('orig').onclick = () => { const a = topPara(); pref.orig = !pref.orig; savePref(); look(); a && a.scrollIntoView({block: 'start', behavior: 'instant'}); };

  // back to the map
  function back() {
    if (EMBED) { parent.postMessage({ltsgo: 'close'}, '*'); return; }
    if (document.referrer && new URL(document.referrer).origin === location.origin && history.length > 1) history.back();
    else location.href = M?.slug ? `../${M.slug}/` : '../';
  }
  $('back').onclick = back;
  function toStop(i, e) {
    if (!EMBED) return;  // a plain link opens the map at the stop
    e.preventDefault(); parent.postMessage({ltsgo: 'stop', i}, '*');
  }

  // address: #seq.n-m
  function parseHash() {
    const m = /^#?(\d+)(?:\.(\d+))?(?:-(\d+))?/.exec(decodeURIComponent(location.hash));
    if (!m) return null;
    return {seq: +m[1], n: m[2] ? +m[2] : 0, m: m[3] ? +m[3] : 0};
  }
  const chIndex = seq => M.chapters.findIndex(c => c.seq === seq);

  // table of contents
  function toc() {
    const l = $('toc-l'), q = $('toc-q').value.trim().toLowerCase();
    let part = null, h = '';
    M.chapters.forEach((c, k) => {
      if (q && !(c.heading + ' ' + (c.part || '')).toLowerCase().includes(q)) return;
      if (c.part && c.part !== part && !q) h += `<li class="part">${esc(c.part)}</li>`;
      part = c.part;
      h += `<li><a href="#${c.seq}" data-k="${k}"${k === cur ? ' aria-current="true"' : ''}>${esc(c.heading || 'Глава ' + c.seq)}</a></li>`;
    });
    l.innerHTML = h || '<li class="part">Ничего не нашлось</li>';
  }
  function tocOpen(on) {
    $('toc').hidden = !on; $('toc-b').setAttribute('aria-expanded', String(on));
    if (on) { toc(); $('toc-l').querySelector('[aria-current]')?.scrollIntoView({block: 'center'}); }
  }
  $('toc-b').onclick = () => tocOpen($('toc').hidden);
  $('toc-q').oninput = toc;
  $('toc-l').onclick = e => {
    const a = e.target.closest('a[data-k]'); if (!a) return;
    e.preventDefault(); tocOpen(false); open(+a.dataset.k, null);
  };

  // one chapter
  async function open(k, at) {
    k = Math.max(0, Math.min(M.chapters.length - 1, k));
    const c = M.chapters[k];
    if (!CH || CH.seq !== c.seq) {
      $('page').innerHTML = '<p class="loading">Загружаю главу…</p>';
      CH = await fetch(`read/${JK}/${c.seq}.json`, {cache: 'no-cache'}).then(r => r.json());
    }
    cur = k;
    render(c, at);
  }
  function render(c, at) {
    const poem = !!M.poem, P = CH.paras, O = CH.orig || [];
    const lo = at?.top ? 0 : at?.n || 0, hi = at?.m && at.m >= lo ? at.m : lo;
    let h = `<div class="chead">${c.part ? `<div class="part">${esc(c.part)}</div>` : ''}<h1>${esc(CH.heading || c.heading)}</h1></div><div class="txt">`;
    P.forEach((t, i) => {
      const n = i + 1, marks = M.stops[`${c.seq}.${n}`];
      if (marks) h += `<div class="stopm">${marks.map(([si, name]) => `<a href="../${esc(M.slug)}/#${esc(JK)}/${si}" data-stop="${si}" title="Открыть стоянку на карте">На карте: ${esc(name)}</a>`).join('')}</div>`;
      const cls = ['pa', n >= lo && n <= hi && lo ? 'hit' : '', poem && n % 5 === 0 ? 'five' : ''].filter(Boolean).join(' ');
      const g = poem && O[i] ? `<span class="g" lang="grc">${esc(O[i])}</span>` : M.orig && O[i] ? `<span class="g" lang="${esc(CH.lang)}">${esc(O[i])}</span>` : '';
      h += `<p class="${cls}" id="p${n}" data-n="${n}"><a class="n" href="#${c.seq}.${n}" title="Ссылка на это место">${n}</a>${poem ? `<span class="t">${esc(dash(t)) || '<i>—</i>'}</span>${g}` : esc(dash(t)) + g}</p>`;
    });
    h += '</div>';
    const pv = M.chapters[cur - 1], nx = M.chapters[cur + 1];
    h += `<nav class="cnav"><button class="pv" type="button"${pv ? '' : ' disabled'}><span>← Назад</span><b>${esc(pv?.heading || '')}</b></button>
      <button class="nx" type="button"${nx ? '' : ' disabled'}><span>Дальше →</span><b>${esc(nx?.heading || '')}</b></button></nav>
      <p class="src">${esc(M.title)}${M.by ? ', ' + esc(M.by) : ''}. ${esc(M.source || '')}${M.source_url ? ` <a href="${esc(M.source_url)}" target="_blank" rel="noopener">Источник текста</a>.` : ''}
      Текст — общественное достояние. ${M.unit === 'стих' ? 'Номера на полях — стихи оригинала' : 'Номера на полях — абзацы'}, как в ссылках «§ глава.${M.unit === 'стих' ? 'стих' : 'абзац'}» на карте.</p>`;
    const pg = $('page');
    pg.className = 'page' + (poem ? ' poem' : M.orig ? ' prose2' : '');
    pg.innerHTML = h;
    look();
    pg.querySelector('.pv').onclick = () => { open(cur - 1, null); };
    pg.querySelector('.nx').onclick = () => { open(cur + 1, null); };
    pg.querySelectorAll('[data-stop]').forEach(a => a.onclick = e => toStop(+a.dataset.stop, e));
    $('r-ch').textContent = c.heading || '';
    document.title = `${M.title} · ${c.heading || ''} · LTSGO`;
    history.replaceState(null, '', `${location.pathname}${location.search}#${c.seq}${lo ? '.' + lo + (hi > lo ? '-' + hi : '') : ''}`);
    const target = lo ? $('p' + lo) : null, top = at?.top > 1 ? $('p' + at.top) : null;
    requestAnimationFrame(() => {
      if (top) top.scrollIntoView({block: 'start', behavior: 'instant'});
      else if (target) { const y = target.getBoundingClientRect().top + scrollY - innerHeight * 0.28; scrollTo({top: Math.max(0, y), behavior: 'instant'}); }
      else scrollTo({top: 0, behavior: 'instant'});
      progress(); save();
    });
  }

  // where the reader is: the first paragraph at the top of the screen
  function topPara() {
    const y = 70;
    for (const p of document.querySelectorAll('.pa')) if (p.getBoundingClientRect().bottom > y) return p;
    return null;
  }
  function save() {
    const p = topPara(); if (!M || !CH) return;
    try { localStorage.setItem(KEY, `${CH.seq}.${p ? p.dataset.n : 1}`); } catch (e) {}
  }
  function progress() {
    const h = document.documentElement.scrollHeight - innerHeight;
    $('prog').style.width = (h > 0 ? Math.min(100, scrollY / h * 100) : 100) + '%';
  }
  let tm = 0;
  addEventListener('scroll', () => { progress(); clearTimeout(tm); tm = setTimeout(save, 400); }, {passive: true});

  addEventListener('keydown', e => {
    if (e.target.matches('input')) { if (e.key === 'Escape') tocOpen(false); return; }
    if (e.key === 'Escape') { if (!$('toc').hidden) tocOpen(false); else back(); }
    else if (e.key === 'ArrowRight' && !e.altKey) open(cur + 1, null);
    else if (e.key === 'ArrowLeft' && !e.altKey) open(cur - 1, null);
  });
  addEventListener('hashchange', () => { const a = parseHash(); if (a) { const k = chIndex(a.seq); if (k >= 0) open(k, a); } });
  // a number on the margin: copy the address of this place
  document.addEventListener('click', e => {
    const a = e.target.closest('a.n'); if (!a) return;
    e.preventDefault();
    const p = a.parentElement, n = +p.dataset.n;
    document.querySelectorAll('.pa.hit').forEach(x => x.classList.remove('hit'));
    p.classList.add('hit');
    history.replaceState(null, '', `${location.pathname}${location.search}#${CH.seq}.${n}`);
    const url = location.href.replace(/([?&])embed=1&?/, '$1').replace(/[?&]$/, '');
    navigator.clipboard?.writeText(url).then(() => { a.title = 'Ссылка скопирована'; }).catch(() => {});
  });

  fetch(`read/${JK}.json`, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(m => {
    M = m;
    $('r-title').textContent = M.title;
    $('orig').hidden = !(M.poem || M.orig);
    if (!EMBED && !M.slug) $('back').hidden = true;
    let at = parseHash();
    if (!at) { const s = (localStorage.getItem(KEY) || '').split('.'); if (s[0]) at = {seq: +s[0], n: +s[1] || 0, m: 0, saved: true}; }
    let k = at ? chIndex(at.seq) : 0;
    if (k < 0) k = 0;
    // a saved place is shown at the top of the screen, not lit
    open(k, at?.saved ? {top: at.n} : at);
  }).catch(() => { $('page').innerHTML = '<p class="loading">Текста этой книги в читалке пока нет.</p>'; });
})();
