"""Event cards: cross-cutting articles on the great events around a book (the race for Japan, sakoku, the Crimean War
and the Diana, the shogunate, China in 1853).

    py -3 -I -X utf8 tools/build_events.py

In:  crawl/out/events/<id>.json (proposals of agents, crawl/TASK-event.md).
Out: proto/map/data/events/<journey>.json — index {events: [{id, title, short, period, stops: [i], people: [key]}]}
     and proto/map/data/events/<id>.json — the card, book quotes checked against the text (§ chapter.paragraph, from 1),
     stop keys turned into stop numbers.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = {'goncharov-1852': 'goncharov-pallada', 'karamzin-1789': 'karamzin-letters', 'polo-1271': 'marco-polo', 'clavijo-1403': 'clavijo-samarkand', 'nikitin-1468': 'nikitin-khozhenie'}


def norm(s):
    return ' '.join(str(s).replace('ё', 'е').replace('Ё', 'Е').replace('«', '"').replace('»', '"')
                    .replace('—', '-').replace('–', '-').replace('…', '...').split())


def main():
    out_dir = os.path.join(ROOT, 'proto', 'map', 'data', 'events')
    os.makedirs(out_dir, exist_ok=True)
    cache, index = {}, {}
    people = json.load(open(os.path.join(ROOT, 'proto', 'map', 'data', 'people', 'index.json'), encoding='utf-8'))
    pkeys = set(people) if isinstance(people, dict) else {x.get('key') for x in people}
    titles = {x['journey']: x for x in json.load(open(os.path.join(ROOT, 'proto', 'map', 'data', 'index.json'), encoding='utf-8'))}

    def load(jk):
        if jk not in cache:
            paras = {}
            for line in open(os.path.join(ROOT, 'texts', BOOKS[jk], 'passages.jsonl'), encoding='utf-8'):
                r = json.loads(line)
                paras[r['seq']] = [norm(b) for b in r['body'].split('\n\n')]
            stops = json.load(open(os.path.join(ROOT, 'proto', 'map', 'data', jk + '.json'), encoding='utf-8'))['stops']
            cache[jk] = (paras, stops)
        return cache[jk]

    for p in sorted(glob.glob(os.path.join(ROOT, 'crawl', 'out', 'events', '*.json'))):
        e = json.load(open(p, encoding='utf-8-sig'))
        jk = e.get('journey', 'goncharov-1852')
        # a card may cross books: journeys = [main, other…]; then every stop is written "journey:number"
        # and a stop or quote of another book is given as "karamzin-1789:london" / quote.journey
        multi = len(e.get('journeys') or []) > 1
        jks = e.get('journeys') or [jk]
        paras, stops = load(jk)

        def stop_ix(v):  # a key (all its visits) or a stop number; "journey:key" for another book
            j = jk
            if isinstance(v, str) and ':' in v:
                j, v = v.split(':', 1)
            ss = load(j)[1]
            if isinstance(v, int) or (isinstance(v, str) and v.isdigit()):
                ix = [int(v)] if 0 <= int(v) < len(ss) else []
            else:
                ix = [k for k, s in enumerate(ss) if s['key'] == v]
            return [f'{j}:{k}' for k in ix] if multi else ix

        def sname(k):
            if isinstance(k, str):
                j, i = k.split(':')
                return load(j)[1][int(i)]['name']
            return stops[k]['name']

        def check(para, text, j=None):  # the quote must stand word for word in that paragraph (or, failing that, anywhere)
            paras = load(j or jk)[0]
            t = norm(text).strip('"').rstrip('.')
            m = re.findall(r'\d+', para or '')
            if len(m) >= 2:
                ch, i = int(m[0]), int(m[1])
                if ch in paras and 1 <= i <= len(paras[ch]) and t[:80] in paras[ch][i - 1]:
                    return para
            for ch, ps in paras.items():
                for i, b in enumerate(ps, 1):
                    if t[:80] in b:
                        return f'§ {ch}.{i}'
            return None

        bad = []
        qs = []
        for q in e.get('book_quotes') or []:
            ok = check(q.get('para'), q.get('text', ''), q.get('journey'))
            if ok:
                if q.get('journey') and q['journey'] != jk:
                    q = {**q, 'book': titles[q['journey']]['author_ru'] + ', «' + titles[q['journey']]['title_ru'] + '»'}
                qs.append({**q, 'para': ok})
            else:
                bad.append(q.get('text', '')[:50])
        e['book_quotes'] = qs
        for s in e.get('sections') or []:
            s['stops'] = sorted({k for v in s.get('stops') or [] for k in stop_ix(v)})
            s['people'] = [k for k in s.get('people') or [] if k in pkeys]
        for t in e.get('timeline') or []:
            ix = stop_ix(t['stop']) if t.get('stop') not in (None, '') else []
            t['stop'] = ix[0] if ix else None
        at = e.get('attach') or {}
        e['stops'] = sorted({k for v in at.get('stops') or [] for k in stop_ix(v)}, key=str)
        e['people'] = [k for k in at.get('people') or [] if k in pkeys]
        e['stop_names'] = {str(k): sname(k) for s in e.get('sections') or [] for k in s['stops']}
        e['stop_names'].update({str(t['stop']): sname(t['stop']) for t in e.get('timeline') or [] if t.get('stop') is not None})
        if multi:
            e['journey_slugs'] = {j: titles[j]['slug'] for j in jks}
            e['journey_titles'] = {j: titles[j]['title_ru'] for j in jks}
        json.dump(e, open(os.path.join(out_dir, e['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        for j in jks:  # in each book's index only its own stop numbers
            row = {k: e.get(k) for k in ('id', 'title', 'short', 'period', 'people', 'related')}
            row['stops'] = sorted(int(str(k).split(':')[1]) for k in e['stops'] if str(k).startswith(j + ':')) if multi else e['stops']
            index.setdefault(j, []).append(row)
        print(e['id'], len(e.get('sections') or []), 'sections,', len(qs), 'quotes ok', ('dropped: ' + ' | '.join(bad)) if bad else '',
              '; stops', len(e['stops']), '; route', len(e.get('route') or []))
    for jk, evs in index.items():
        json.dump({'events': evs}, open(os.path.join(out_dir, jk + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
