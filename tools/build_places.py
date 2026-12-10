# Place pages (crawl/out/place-pages/*.jsonl, see crawl/TASK-place-page.md) -> proto/map/data/places/<journey>/<key>.json
# and an index proto/map/data/places/<journey>.json (list of keys). Proposals of agents, not checked by a person.
# A section or number whose sources are not in `facts` is dropped; a fact without a quote or url is dropped.
# Usage: py -3 -I -X utf8 tools/build_places.py
import glob, json, os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, 'proto', 'map', 'data', 'places')
pages, drop = {}, []
os.makedirs(out, exist_ok=True)
for f in sorted(glob.glob(os.path.join(root, 'crawl', 'out', 'place-pages', '*.jsonl'))):
    for line in open(f, encoding='utf-8'):
        if not line.strip(): continue
        try: p = json.loads(line)
        except ValueError: drop.append((os.path.basename(f), 'bad json')); continue
        facts = [x for x in p.get('facts') or [] if x.get('quote') and x.get('source_url', '').startswith('http')]
        ns = {x['n'] for x in facts}
        ok = lambda src: bool(src) and all(n in ns for n in src)
        p['facts'] = facts
        p['sections'] = [s for s in p.get('sections') or [] if s.get('text') and ok(s.get('src'))]
        p['numbers'] = [x for x in p.get('numbers') or [] if ok(x.get('src'))]
        p['timeline'] = [x for x in p.get('timeline') or [] if ok(x.get('src'))]
        if not p['sections']:
            drop.append((p.get('key'), 'no sourced sections')); continue
        pages[(p['journey'], p['key'])] = p
idx = {'karamzin-1789': [], 'goncharov-1852': []}  # an index for every book, even empty: the map asks for it
for (jk, key), p in pages.items():
    os.makedirs(os.path.join(out, jk), exist_ok=True)
    with open(os.path.join(out, jk, f'{key}.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(p, fh, ensure_ascii=False, indent=1)
    idx.setdefault(jk, []).append(key)
for jk, keys in idx.items():
    with open(os.path.join(out, f'{jk}.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(sorted(keys), fh, ensure_ascii=False)
    print(jk, len(keys), 'places')
print('dropped', drop or '-')
