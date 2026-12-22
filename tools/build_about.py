# Title page of a book (history of the book, of the journey, the author, the crew):
# kb/staging/<book>/about.json -> proto/map/data/about/<journey>.json
# Crew keys must have a profile page (crawl/out/profiles/<key>.json or an alias_keys entry); a missing one is reported, kept as text.
# Usage: py -3 -I -X utf8 tools/build_about.py
import glob, json, os, re

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
keys = set()
for f in glob.glob(f'{root}/crawl/out/profiles/*.json'):
    p = json.load(open(f, encoding='utf-8'))
    keys.update([p['key'], *(p.get('alias_keys') or [])])
out = f'{root}/proto/map/data/about'
os.makedirs(out, exist_ok=True)
def lost_quotes(a):  # every quote with a § must stand word for word in that paragraph of the book
    body = {}
    for x in open(f'{root}/texts/{a["book"]}/passages.jsonl', encoding='utf-8'):
        d = json.loads(x); body[d['seq']] = d['body'].split('\n\n')
    norm = lambda t: ' '.join(t.split())
    qs = [(x['quote']['text'], x['quote'].get('from')) for x in a.get('sections', []) if x.get('quote')]
    for t in a.get('talks', []):
        qs += [(e['quote'], e.get('para')) for e in t.get('exchange', []) + [t.get('best_line') or {'quote': ''}]]
    qs += [(x['quote'], x.get('para')) for x in a.get('thoughts', [])]
    bad = []
    for q, para in qs:
        m = re.match(r'§ (\d+)\.(\d+)', para or '')
        if not m: continue
        ps = body.get(int(m[1]), []); n = int(m[2])
        if n > len(ps) or any(norm(part).strip(' .') not in norm(ps[n - 1]) for part in re.split(r'\s*\[?(?:…|\.\.\.)\]?\s*', q) if part): bad.append(f'{para}: {q[:50]}')
    return bad
for f in sorted(glob.glob(f'{root}/kb/staging/*/about.json')):
    a = json.load(open(f, encoding='utf-8'))
    miss = [k for g in a.get('crew', []) for k, _ in g['people'] if k not in keys]
    if a.get('author_key') and a['author_key'] not in keys: miss.append(a['author_key'])
    tk = os.path.join(os.path.dirname(f), 'talks.json')  # conversations of the traveller, quotes verbatim from the book
    if os.path.exists(tk):
        T = json.load(open(tk, encoding='utf-8'))
        a['talks'], a['thoughts'], a['talks_note'] = T.get('talks', []), T.get('thoughts', []), T.get('why')
        a['traveller'] = T.get('traveller') or a.get('traveller')
        for k in ('talks_lead', 'thoughts_lead'):  # a book of retold stories introduces its talks in its own words
            if T.get(k): a[k] = T[k]
    lost = lost_quotes(a)
    ns = {s['n'] for s in a.get('sources', [])}
    bad = [s['title'] for s in a.get('sections', []) for n in s.get('src', []) if n not in ns]
    with open(f'{out}/{a["journey"]}.json', 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(a, fh, ensure_ascii=False, indent=1)
    print(a['journey'], len(a.get('sections', [])), 'sections,', sum(len(g['people']) for g in a.get('crew', [])), 'crew', len(a.get('talks', [])), 'talks',
          '| no page:', miss or '-', '| bad src:', bad or '-', '| quote not in its paragraph:', lost or '-')
