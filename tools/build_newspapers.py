# Period newspapers and theme notes at the stops.
# crawl/out/newspapers/<book>.jsonl (items) and <book>-themes.jsonl (themes) -> proto/map/data/newspapers.json
# {journey: {"stops": {stop_i: [item...]}, "themes": {stop_i: [theme...]}, "events": {event_id: [item...]}, "unplaced": n}}
# Every item with an event also goes to its event card (by date); items without a stop are shown only there.
# An item is placed by stop_i, else by its stop key (every visit of that key whose dates fit, else the first visit).
# Usage: py -3 -I -X utf8 tools/build_newspapers.py
import json, os, glob, re, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'proto/map/data/newspapers.json')
BOOKS = {'goncharov-1852': 'goncharov-pallada', 'karamzin-1789': 'karamzin-letters'}

def thumb(page_url):  # Commons file page -> a small copy served by Commons itself
    if not page_url or 'commons.wikimedia.org/wiki/File:' not in page_url: return None
    f = urllib.parse.unquote(page_url.split('/wiki/File:', 1)[1])
    return 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(f.replace(' ', '_')) + '?width=320'

def place(x, stops):
    if isinstance(x.get('stop_i'), int): return x['stop_i']
    idx = [i for i, s in enumerate(stops) if s['key'] == x.get('stop')]
    return idx[0] if idx else None

out = {}
for journey, book in BOOKS.items():
    stops = json.load(open(os.path.join(ROOT, f'proto/map/data/{journey}.json'), encoding='utf-8'))['stops']
    res = {'stops': {}, 'themes': {}, 'events': {}, 'unplaced': 0}
    p = os.path.join(ROOT, f'crawl/out/newspapers/{book}.jsonl')
    for l in open(p, encoding='utf-8') if os.path.exists(p) else []:
        x = json.loads(l)
        i = place(x, stops)
        img = x.get('image') or None
        rec = {
            'paper': x['paper'], 'place': x.get('place'), 'date': x['date'], 'title': x.get('title'), 'lang': x.get('lang'),
            'summary': x.get('summary_ru'), 'quote': x.get('quote'), 'tr': x.get('translation_ru'),
            'scan': x.get('url_scan'), 'item': x.get('url_item'), 'archive': x.get('source_archive'),
            'image': {'title': img.get('title'), 'author': img.get('author'), 'licence': img.get('licence'), 'page': img.get('url'), 'src': thumb(img.get('url'))} if img else None,
            'book': x.get('book') or [], 'why': x.get('why')}
        if x.get('event'): res['events'].setdefault(x['event'], []).append({**rec, 'stop_i': i, 'j': journey})
        if i is None: res['unplaced'] += 1; continue
        res['stops'].setdefault(str(i), []).append(rec)
    for v in list(res['stops'].values()) + list(res['events'].values()): v.sort(key=lambda y: y['date'].get('gregorian') or '')
    p = os.path.join(ROOT, f'crawl/out/newspapers/{book}-themes.jsonl')
    for l in open(p, encoding='utf-8') if os.path.exists(p) else []:
        t = json.loads(l)
        i = place(t, stops)
        if i is None: continue
        for im in t.get('images', []): im['src'] = thumb(im['url'])
        res['themes'].setdefault(str(i), []).append({k: t.get(k) for k in ('theme', 'title_ru', 'background_ru', 'book', 'facts', 'images', 'wikipedia', 'why')})
    out[journey] = res
    print(journey, 'items at stops', sum(len(v) for v in res['stops'].values()), 'on', len(res['stops']), 'stops; themes', sum(len(v) for v in res['themes'].values()), '; without a stop', res['unplaced'], '; events', {k: len(v) for k, v in res['events'].items()})
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
