# Build proto/people/data/: participant profiles (crawl/out/profiles/*.json, see crawl/TASK-profile.md)
# plus an index list. Book quotes are re-checked verbatim against the book text; a miss is flagged, not dropped.
# Usage: python -I tools/build_people.py [book]   (default goncharov-pallada)
import glob, json, os, re, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
book = sys.argv[1] if len(sys.argv) > 1 else 'goncharov-pallada'
norm = lambda s: re.sub(r'\s+', ' ', s).strip()
text = norm(open(f'{root}/texts/{book}/text.txt', encoding='utf-8').read())
links = json.load(open(f'{root}/kb/staging/_shared/wiki_links.json', encoding='utf-8')) \
    if os.path.exists(f'{root}/kb/staging/_shared/wiki_links.json') else {}

out = f'{root}/proto/people/data'
os.makedirs(out, exist_ok=True)
index = []
for f in sorted(glob.glob(f'{root}/crawl/out/profiles/*.json')):
    p = json.load(open(f, encoding='utf-8'))
    def found(t):
        parts = [x for x in re.split(r'\s*\[(?:\.\.\.|…)\]\s*|\s*…\s*', norm(t)) if x]
        return all(x.strip(' .') in text for x in parts)
    for q in p.get('book_quotes') or []:
        q['checked'] = found(q['text'])
    for e in p.get('episodes') or []:
        if e.get('quote'): e['checked'] = found(e['quote'])
    # reader-facing link: Wikipedia, never Wikidata
    if not p.get('wiki_best') or 'wikidata.org' in (p.get('wiki_best') or ''):
        p['wiki_best'] = (links.get(p.get('wikidata') or '') or {}).get('best')
    for s in p.get('sources') or []:
        m = re.match(r'https?://www\.wikidata\.org/wiki/(Q\d+)', s.get('url') or '')
        if m and (links.get(m.group(1)) or {}).get('best'):
            s['url'] = links[m.group(1)]['best']
    json.dump(p, open(f'{out}/{p["key"]}.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    bad = sum(not q.get('checked', True) for q in (p.get('book_quotes') or []) + (p.get('episodes') or []))
    index.append({'key': p['key'], 'name': p['name'], 'lead': p.get('lead', ''),
                  'years': '–'.join(x for x in [(p.get('born') or {}).get('gregorian', '')[:4],
                                                (p.get('died') or {}).get('gregorian', '')[:4]] if x),
                  'portrait': (p.get('portrait') or {}).get('url'), 'alias_keys': p.get('alias_keys') or []})
    print(p['key'], len(p.get('sources') or []), 'sources,', len(p.get('book_quotes') or []), 'quotes', f'({bad} not found)' if bad else '')
with open(f'{out}/index.json', 'w', encoding='utf-8', newline='\n') as fh:
    json.dump(index, fh, ensure_ascii=False, indent=1)
import shutil
mp = f'{root}/proto/map/data/people'  # the map screen opens the same pages in its stage
shutil.copytree(out, mp, dirs_exist_ok=True)  # no rmtree: the dev server may hold the folder
