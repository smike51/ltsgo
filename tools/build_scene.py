# Build "stop scenes" (a local map of one stay: places + outings with verbatim quotes) for proto/map.
# Source: kb/staging/<book>/scenes/<id>.json  ->  proto/map/scenes/<id>/data.json  (page: proto/map/scenes/scene.html?s=<id>)
# and the entries of these scenes in proto/map/data/scenes.json (entries of other scenes are kept).
# Every quote must be found verbatim in the paragraph it cites ("§ <chapter seq>.<paragraph>" of passages.jsonl);
# the build stops on a mismatch. Coordinates are modern; "approx" marks places located only roughly.
# Usage: python -I -X utf8 tools/build_scene.py
import glob, json, os, re, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI = json.load(open(f'{root}/kb/staging/_shared/wiki_links.json', encoding='utf-8'))
norm = lambda s: ' '.join(s.split())
books = {}

def paras(book):
    if book not in books:
        books[book] = {}
        for line in open(f'{root}/texts/{book}/passages.jsonl', encoding='utf-8'):
            p = json.loads(line)
            books[book][p['seq']] = [norm(b) for b in p['body'].split('\n\n')]
    return books[book]

index_path = f'{root}/proto/map/data/scenes.json'
index = json.load(open(index_path, encoding='utf-8')) if os.path.exists(index_path) else {}

for src in sorted(glob.glob(f'{root}/kb/staging/*/scenes/*.json')):
    S = json.load(open(src, encoding='utf-8'))
    sid, P = S['id'], paras(S['book'])
    places = []
    for k, v in S['places'].items():
        url = v.get('wiki') or (WIKI.get(v.get('q')) or {}).get('best')
        if url and 'wikipedia.org' not in url:
            sys.exit(f'{sid}/{k}: reader link must be Wikipedia')
        places.append({'key': k, 'name': v['name'], 'lat': v['lat'], 'lon': v['lon'], 'url': url,
                       'note': v['note'], 'approx': bool(v.get('approx'))})
    routes = []
    for n, r in enumerate(S['routes'], 1):
        for k in r['path']:
            if k not in S['places']:
                sys.exit(f'{sid}: route {n} uses unknown place {k}')
        qs = []
        for para, text in r['quotes']:
            m = re.fullmatch(r'§ (\d+)\.(\d+)', para)
            ch, i = int(m.group(1)), int(m.group(2))
            if norm(text) not in P[ch][i - 1]:
                sys.exit(f'{sid}: quote not found in {para}: {text[:60]}')
            qs.append({'para': para, 'text': text})
        routes.append({'id': n, 'group': r.get('group', 1), 'title': r['title'], 'when': r['when'], 'how': r['how'],
                       'path': r['path'], 'quotes': qs})
    out = {'id': sid, 'eyebrow': S['eyebrow'], 'title': S['title'], 'note': S['note'], 'all': S.get('all', 'Показать всё'),
           'groups': S['groups'], 'places': places, 'routes': routes}
    os.makedirs(f'{root}/proto/map/scenes/{sid}', exist_ok=True)
    json.dump(out, open(f'{root}/proto/map/scenes/{sid}/data.json', 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1)

    J = index.setdefault(S['journey'], {})
    for key in list(J):  # drop this scene's old entries, keep the others
        J[key] = [x for x in J[key] if x.get('id') != sid]
        if not J[key]:
            del J[key]
    for b in S['bind']:
        h = [f"s={sid}"] + [f"{k[0]}={b[k]}" for k in ('group', 'route') if k in b]
        e = {'id': sid, 'title': b['title'], 'sub': b['sub'], 'src': 'scenes/scene.html?' + '&'.join(h)}
        if 'passage' in b:
            e['passage'] = b['passage']  # the same stop key visited several times: show only at this chapter
        J.setdefault(b['stop'], []).append(e)
    print('ok', sid, len(places), 'places', len(routes), 'routes')

json.dump(index, open(index_path, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
