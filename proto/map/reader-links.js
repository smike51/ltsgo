/* Links from the map to the full text (read.html, read.js) — kept apart from app.js and uses its globals (st, $, setT, stopPlay, flyToStop, closeStage):
   - every «§ 12.3», «§ 13.2–13.3», «§ 9.39–61» in the panel and on the stage becomes a link to that place of the book;
   - the link opens the reader over the map (iframe); «назад» in the reader, Esc or the browser's Back closes it and the map is where it was;
   - «На карте: …» in the reader closes it and goes to that stop;
   - the button «Читать книгу» under the title opens the book where the reader stopped last time. */
(() => {
  const RX = /§\s*(\d+)(?:\.(\d+))?(?:\s*[–-]\s*(?:(\d+)\.)?(\d+))?/g;
  const SKIP = 'a,script,style,textarea,input,select,option,#rd-ov,.rd-link';
  const has = new Map();  // journey -> the reader's contents of this book (read/<journey>.json), false if none
  const jk = () => st.jkey || st.j?.journey;

  function hashOf(m) {
    const seq = m[1], n = m[2];
    if (!n) return seq;
    const endCh = m[3], end = m[4];
    return `${seq}.${n}` + (end && (!endCh || endCh === seq) && +end > +n ? `-${end}` : '');
  }

  function wrap(node) {
    const t = node.nodeValue; RX.lastIndex = 0;
    if (!RX.test(t)) return;
    RX.lastIndex = 0;
    const f = document.createDocumentFragment();
    let last = 0, m;
    while ((m = RX.exec(t))) {
      if (m.index > last) f.append(t.slice(last, m.index));
      // inside a button (a person in «Кто здесь») a link is not allowed: a span that takes the click first
      const inBtn = !!node.parentElement.closest('button');
      const a = document.createElement(inBtn ? 'span' : 'a');
      a.className = 'rd-link'; if (!inBtn) a.href = '#'; else a.setAttribute('role', 'link');
      a.dataset.rd = hashOf(m); a.textContent = m[0];
      a.title = 'Открыть это место в полном тексте книги';
      f.append(a); last = m.index + m[0].length;
    }
    if (last < t.length) f.append(t.slice(last));
    node.replaceWith(f);
  }

  // under the quotes of the stop: where this stop stands in the book
  function here() {
    const box = document.getElementById('s-quotes'), M = has.get(jk());
    if (!box || !M || st.cur == null || st.cur < 0) return;
    const old = box.parentNode.querySelector('.rd-here');
    if (old && +old.dataset.i === st.cur) return;
    old?.remove();
    const refs = Object.keys(M.stops).filter(k => M.stops[k].some(x => x[0] === st.cur));
    const s = st.j.stops[st.cur];
    const at = refs[0] || (s?.passage ? String(s.passage) : '');
    if (!at) return;
    const p = document.createElement('p'); p.className = 'rd-here'; p.dataset.i = st.cur;
    const a = document.createElement('a'); a.className = 'rd-link rd-go'; a.href = '#'; a.dataset.rd = at;
    a.textContent = 'Читать это место в книге →';
    p.append(a); box.after(p);
  }

  function scan() {
    const j = jk(); if (!j || !has.get(j)) return;
    here();
    for (const root of [document.getElementById('story'), document.getElementById('stage'), document.getElementById('arrive')]) {
      if (!root) continue;
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {acceptNode: n =>
        n.nodeValue.includes('§') && !n.parentElement.closest(SKIP) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT});
      const list = []; while (w.nextNode()) list.push(w.currentNode);
      list.forEach(wrap);
    }
  }

  // the reader over the map
  let ov = null;
  function openReader(hash) {
    const j = jk(); if (!j) return;
    if (!ov) {
      ov = document.createElement('div'); ov.id = 'rd-ov';
      ov.innerHTML = '<iframe title="Текст книги" allow="clipboard-write"></iframe>';
      document.body.append(ov);
      history.pushState({rd: 1}, '', location.href);
    }
    ov.querySelector('iframe').src = `read.html?embed=1&b=${encodeURIComponent(j)}${hash ? '#' + hash : ''}`;
    ov.querySelector('iframe').focus();
  }
  function removeOv() { if (ov) { ov.remove(); ov = null; } }
  function closeReader() { if (!ov) return; if (history.state?.rd) history.back(); else removeOv(); }
  addEventListener('popstate', () => { if (ov) removeOv(); });
  addEventListener('message', e => {
    if (e.origin !== location.origin || !e.data?.ltsgo) return;
    if (e.data.ltsgo === 'close') closeReader();
    else if (e.data.ltsgo === 'stop') {
      closeReader();
      const i = +e.data.i;
      if (Number.isInteger(i) && st.j?.stops?.[i]) {
        try { stopPlay(); } catch (x) {}
        try { if (!document.getElementById('stage').hidden) closeStage(); } catch (x) {}
        setT(i, false); try { flyToStop(i); } catch (x) {}
      }
    }
  });
  document.addEventListener('click', e => {
    const a = e.target.closest('.rd-link'); if (!a) return;
    e.preventDefault(); e.stopPropagation();
    openReader(a.dataset.rd);
  }, true);

  // «Читать книгу» under the title
  const btn = document.createElement('button');
  btn.className = 'ghost alldocs'; btn.id = 'b-read'; btn.type = 'button'; btn.hidden = true;
  btn.textContent = 'Читать книгу целиком';
  btn.onclick = () => openReader('');
  const about = document.getElementById('b-about');
  about?.parentNode.insertBefore(btn, about);

  let lastJ = null;
  function check() {
    const j = jk(); if (!j || j === lastJ) return;
    lastJ = j; btn.hidden = true;
    if (has.has(j)) { btn.hidden = !has.get(j); scan(); return; }
    has.set(j, null);
    fetch(`read/${j}.json`, {cache: 'no-cache'}).then(r => r.ok ? r.json() : false).catch(() => false).then(M => {
      has.set(j, M || false); if (jk() === j) { btn.hidden = !M; if (M) scan(); }
    });
  }

  let tm = 0;
  new MutationObserver(() => { clearTimeout(tm); tm = setTimeout(() => { check(); scan(); }, 120); })
    .observe(document.body, {childList: true, subtree: true, characterData: true});
})();
