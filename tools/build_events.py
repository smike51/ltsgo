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
BOOKS = {'goncharov-1852': 'goncharov-pallada', 'karamzin-1789': 'karamzin-letters'}


def norm(s):
    return ' '.join(str(s).replace('ё', 'е').replace('Ё', 'Е').replace('«', '"').replace('»', '"')
                    .replace('—', '-').replace('–', '-').replace('…', '...').split())


def main():
    out_dir = os.path.join(ROOT, 'proto', 'map', 'data', 'events')
    os.makedirs(out_dir, exist_ok=True)
    cache, index = {}, {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'crawl', 'out', 'events', '*.json'))):
        e = json.load(open(p, encoding='utf-8-sig'))
        jk = e.get('journey', 'goncharov-1852')
        if jk not in cache:
            paras = {}
            for line in open(os.path.join(ROOT, 'texts', BOOKS[jk], 'passages.jsonl'), encoding='utf-8'):
                r = json.loads(line)
                paras[r['seq']] = [norm(b) for b in r['body'].split('\n\n')]
            stops = json.load(open(os.path.join(ROOT, 'proto', 'map', 'data', jk + '.json'), encoding='utf-8'))['stops']
            people = json.load(open(os.path.join(ROOT, 'proto', 'map', 'data', 'people', 'index.json'), encoding='utf-8'))
            cache[jk] = (paras, stops, people)
        paras, stops, people = cache[jk]
        pkeys = set(people) if isinstance(people, dict) else {x.get('key') for x in people}

        def stop_ix(v):  # a key (all its visits) or a stop number
            if isinstance(v, int) or (isinstance(v, str) and v.isdigit()):
                return [int(v)] if 0 <= int(v) < len(stops) else []
            return [k for k, s in enumerate(stops) if s['key'] == v]

        def check(para, text):  # the quote must stand word for word in that paragraph (or, failing that, anywhere)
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
            ok = check(q.get('para'), q.get('text', ''))
            if ok:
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
        e['stops'] = sorted({k for v in at.get('stops') or [] for k in stop_ix(v)})
        e['people'] = [k for k in at.get('people') or [] if k in pkeys]
        e['stop_names'] = {str(k): stops[k]['name'] for s in e.get('sections') or [] for k in s['stops']}
        e['stop_names'].update({str(t['stop']): stops[t['stop']]['name'] for t in e.get('timeline') or [] if t.get('stop') is not None})
        json.dump(e, open(os.path.join(out_dir, e['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        index.setdefault(jk, []).append({k: e.get(k) for k in ('id', 'title', 'short', 'period', 'stops', 'people', 'related')})
        print(e['id'], len(e.get('sections') or []), 'sections,', len(qs), 'quotes ok', ('dropped: ' + ' | '.join(bad)) if bad else '',
              '; stops', len(e['stops']), '; route', len(e.get('route') or []))
    for jk, evs in index.items():
        json.dump({'events': evs}, open(os.path.join(out_dir, jk + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
