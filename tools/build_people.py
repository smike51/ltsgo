# Build proto/people/data/: participant profiles (crawl/out/profiles/*.json, see crawl/TASK-profile.md)
# plus an index list. Book quotes are re-checked verbatim against the book text; a miss is flagged, not dropped.
# Usage: python -I tools/build_people.py [book]   (default goncharov-pallada; a profile may name its own "book")
import glob, json, os, re, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
book = sys.argv[1] if len(sys.argv) > 1 else 'goncharov-pallada'
norm = lambda s: re.sub(r'\s+', ' ', s).strip()
texts = {}
def book_text(b):
    if b not in texts: texts[b] = norm(open(f'{root}/texts/{b}/text.txt', encoding='utf-8').read())
    return texts[b]
links = json.load(open(f'{root}/kb/staging/_shared/wiki_links.json', encoding='utf-8')) \
    if os.path.exists(f'{root}/kb/staging/_shared/wiki_links.json') else {}

out = f'{root}/proto/people/data'
os.makedirs(out, exist_ok=True)
index = []
rel = {}  # other texts of the book's folder: letters, reports, memoirs -- an episode may quote them instead of the book
for d in sorted(glob.glob(f'{root}/texts/{book}/related/*/text.txt')):
    k = os.path.basename(os.path.dirname(d)); t = open(d, encoding='utf-8').read()
    rel[k] = (norm(t), norm(t.split('\n', 1)[0])[:120])
def year(d):  # dates come with a calendar, sometimes only as printed in the source
    m = re.search(r'\d{4}', ' '.join(str((d or {}).get(k) or '') for k in ('gregorian', 'julian', 'as_given')))
    return m.group(0) if m else ''
for f in sorted(glob.glob(f'{root}/crawl/out/profiles/*.json')):
    p = json.load(open(f, encoding='utf-8'))
    text = book_text(p.get('book') or book)
    def found(t):
        parts = [x for x in re.split(r'\s*\[(?:\.\.\.|…)\]\s*|\s*…\s*', norm(t)) if x]
        return all(x.strip(' .') in text for x in parts)
    for q in p.get('book_quotes') or []:
        q['checked'] = found(q['text'])
    for e in p.get('episodes') or []:
        if not e.get('quote'): continue
        if e.get('para'): e['checked'] = found(e['quote']); continue
        # not from the book: look the quote up in the related texts; unfound is 'not checked', not 'wrong'
        parts = [x.strip(' .') for x in re.split(r'\s*\[(?:\.\.\.|…)\]\s*|\s*…\s*', norm(e['quote'])) if x]
        hit = next((k for k in [e.get('doc'), e.get('rel')] + list(rel) if k in rel and all(x in rel[k][0] for x in parts)), None)
        e['checked'] = True if hit else None
        e['from'] = e.get('source') or (rel[hit][1] if hit else (rel.get(e.get('rel')) or ('', ''))[1]) or 'источник не указан'
        if hit and os.path.exists(f'{root}/kb/staging/{book}/docs/{hit}.json'): e['doc'] = hit
    # reader-facing link: Wikipedia, never Wikidata
    if not p.get('wiki_best') or 'wikidata.org' in (p.get('wiki_best') or ''):
        p['wiki_best'] = (links.get(p.get('wikidata') or '') or {}).get('best')
    for s in p.get('sources') or []:
        m = re.match(r'https?://www\.wikidata\.org/wiki/(Q\d+)', s.get('url') or '')
        if m and (links.get(m.group(1)) or {}).get('best'):
            s['url'] = links[m.group(1)]['best']
    json.dump(p, open(f'{out}/{p["key"]}.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    bad = sum(q.get('checked', True) is not True for q in (p.get('book_quotes') or []) + (p.get('episodes') or []))
    index.append({'key': p['key'], 'name': p['name'], 'lead': p.get('lead', ''),
                  'years': '–'.join(x for x in [year(p.get('born')), year(p.get('died'))] if x),
                  'portrait': (p.get('portrait') or {}).get('url'), 'alias_keys': p.get('alias_keys') or []})
    print(p['key'], len(p.get('sources') or []), 'sources,', len(p.get('book_quotes') or []), 'quotes', f'({bad} not found)' if bad else '')
with open(f'{out}/index.json', 'w', encoding='utf-8', newline='\n') as fh:
    json.dump(index, fh, ensure_ascii=False, indent=1)
import shutil
mp = f'{root}/proto/map/data/people'  # the map screen opens the same pages in its stage
shutil.copytree(out, mp, dirs_exist_ok=True)  # no rmtree: the dev server may hold the folder
