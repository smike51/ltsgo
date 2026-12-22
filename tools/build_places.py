# Place pages (crawl/out/place-pages/*.jsonl, see crawl/TASK-place-page.md) -> proto/map/data/places/<journey>/<key>.json
# and an index proto/map/data/places/<journey>.json (list of keys). Proposals of agents, not checked by a person.
# A section or number whose sources are not in `facts` is dropped; a fact without a quote or url is dropped.
# Usage: py -3 -I -X utf8 tools/build_places.py [journey]   (one book only; files of the other books stay as they are)
import glob, json, os, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
books = {'goncharov-1852': 'goncharov-pallada', 'karamzin-1789': 'karamzin-letters', 'polo-1271': 'marco-polo', 'clavijo-1403': 'clavijo-samarkand', 'homer-odyssey': 'homer-odyssey', 'nikitin-1468': 'nikitin-khozhenie'}
texts = {}
def book_has(jk, q):
    if jk not in texts:
        d = os.path.join(root, 'texts', books[jk])
        # a book in a foreign language: the parallel translation counts as its text too
        fs = [f for f in ('passages.jsonl', 'passages.ru.jsonl') if os.path.exists(os.path.join(d, f))]
        texts[jk] = ' '.join(' '.join(json.loads(l)['body'].split()) for f in fs for l in open(os.path.join(d, f), encoding='utf-8'))
    return bool(q) and ' '.join(q.split()).strip('«»"')[:80] in texts[jk]
def keep(jk, y):  # a fact needs a quote and an address; from the book itself - only if the quote stands in the text (shown without a link)
    u = str(y.get('source_url') or '')
    return bool(y.get('quote')) and (u.startswith('http') or (u.startswith('texts/') and book_has(jk, y['quote'])))
def bare(y): return {**y, 'source_url': ''} if y['source_url'].startswith('texts/') else y
out = os.path.join(root, 'proto', 'map', 'data', 'places')
pages, drop = {}, []
only = sys.argv[1] if len(sys.argv) > 1 else None
os.makedirs(out, exist_ok=True)
for f in sorted(glob.glob(os.path.join(root, 'crawl', 'out', 'place-pages', '*.jsonl'))):
    for line in open(f, encoding='utf-8'):
        if not line.strip(): continue
        try: p = json.loads(line)
        except ValueError: drop.append((os.path.basename(f), 'bad json')); continue
        if only and p.get('journey') != only: continue
        facts = [bare(x) for x in p.get('facts') or [] if keep(p['journey'], x)]
        ns = {x['n'] for x in facts}
        ok = lambda src: bool(src) and all(n in ns for n in src)
        p['facts'] = facts
        p['sections'] = [s for s in p.get('sections') or [] if s.get('text') and (ok(s.get('src')) or s.get('ours'))]  # ours: a remark about our own map
        p['numbers'] = [x for x in p.get('numbers') or [] if ok(x.get('src'))]
        p['timeline'] = [x for x in p.get('timeline') or [] if ok(x.get('src'))]
        if p.get('ident') and not ok(p['ident'].get('src')): del p['ident']  # why the place of the book is this point
        if not p['sections']:
            drop.append((p.get('key'), 'no sourced sections')); continue
        pages[(p['journey'], p['key'])] = p
# the face of a place (crawl/TASK-place-profile.md): famous / danger / interest / why here / today, merged into the page;
# new facts are numbered from 101; a block whose sources are missing is dropped, the book quote must stand in the text
tags = {}
for f in sorted(glob.glob(os.path.join(root, 'crawl', 'out', 'place-profiles', '*.jsonl'))):
    for line in open(f, encoding='utf-8'):
        if not line.strip(): continue
        try: x = json.loads(line)
        except ValueError: drop.append((os.path.basename(f), 'bad profile json')); continue
        if only and x.get('journey') != only: continue
        p = pages.get((x.get('journey'), x.get('key')))
        if not p: drop.append((x.get('key'), 'profile without page')); continue
        new = [bare(y) for y in x.get('facts') or [] if keep(p['journey'], y)]
        p['facts'] = [y for y in p['facts'] if y['n'] not in {z['n'] for z in new}] + new
        ns = {y['n'] for y in p['facts']}
        for k in ('famous', 'danger', 'interest', 'today'):
            b = x.get(k)
            if b and b.get('text') and b.get('src') and all(n in ns for n in b['src']): p[k] = b
        w = x.get('why_here')
        if w and w.get('text'):
            if not book_has(p['journey'], w.get('quote')): w = {k: v for k, v in w.items() if k not in ('quote', 'para')}
            p['why_here'] = w
        if x.get('tagline'): p['tagline'] = x['tagline']; tags.setdefault(p['journey'], {})[p['key']] = x['tagline']
        if x.get('why'): p['why'] = (p.get('why', '') + ' | Лицо места: ' + x['why']).strip(' |')
idx = {'karamzin-1789': [], 'goncharov-1852': [], 'polo-1271': [], 'clavijo-1403': [], 'homer-odyssey': [], 'nikitin-1468': []}  # an index for every book, even empty: the map asks for it
for (jk, key), p in pages.items():
    os.makedirs(os.path.join(out, jk), exist_ok=True)
    with open(os.path.join(out, jk, f'{key}.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(p, fh, ensure_ascii=False, indent=1)
    idx.setdefault(jk, []).append(key)
for jk, keys in idx.items():
    if only and jk != only: continue
    with open(os.path.join(out, f'{jk}.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(sorted(keys), fh, ensure_ascii=False)
    print(jk, len(keys), 'places,', len(tags.get(jk, {})), 'with a face')
    with open(os.path.join(out, f'{jk}.tags.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(tags.get(jk, {}), fh, ensure_ascii=False)
print('dropped', drop or '-')
