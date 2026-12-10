# Title page of a book (history of the book, of the journey, the author, the crew):
# kb/staging/<book>/about.json -> proto/map/data/about/<journey>.json
# Crew keys must have a profile page (crawl/out/profiles/<key>.json or an alias_keys entry); a missing one is reported, kept as text.
# Usage: py -3 -I -X utf8 tools/build_about.py
import glob, json, os

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
keys = set()
for f in glob.glob(f'{root}/crawl/out/profiles/*.json'):
    p = json.load(open(f, encoding='utf-8'))
    keys.update([p['key'], *(p.get('alias_keys') or [])])
out = f'{root}/proto/map/data/about'
os.makedirs(out, exist_ok=True)
for f in sorted(glob.glob(f'{root}/kb/staging/*/about.json')):
    a = json.load(open(f, encoding='utf-8'))
    miss = [k for g in a.get('crew', []) for k, _ in g['people'] if k not in keys]
    if a.get('author_key') and a['author_key'] not in keys: miss.append(a['author_key'])
    tk = os.path.join(os.path.dirname(f), 'talks.json')  # conversations of the traveller, quotes verbatim from the book
    if os.path.exists(tk):
        T = json.load(open(tk, encoding='utf-8'))
        a['talks'], a['thoughts'], a['talks_note'] = T.get('talks', []), T.get('thoughts', []), T.get('why')
        a['traveller'] = T.get('traveller') or a.get('traveller')
    ns = {s['n'] for s in a.get('sources', [])}
    bad = [s['title'] for s in a.get('sections', []) for n in s.get('src', []) if n not in ns]
    with open(f'{out}/{a["journey"]}.json', 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(a, fh, ensure_ascii=False, indent=1)
    print(a['journey'], len(a.get('sections', [])), 'sections,', sum(len(g['people']) for g in a.get('crew', [])), 'crew', len(a.get('talks', [])), 'talks',
          '| no page:', miss or '-', '| bad src:', bad or '-')
