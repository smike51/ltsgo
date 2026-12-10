# Old photos near each stop from PastVu (pastvu.com, open API, no key): candidates for a person to pick.
# PastVu has no licences: photos are uploaded by users with a source link. Published only as
# "из открытых источников (pastvu.com)" by the owner's decision (10.12.2026), each one named to the owner.
# Usage: py -3 -I -X utf8 tools/pastvu_find.py [radius_km=3]  -> crawl/out/commons/pastvu.jsonl
import json, math, os, sys, time, urllib.parse, urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAD = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
API = 'https://pastvu.com/api2'
JOURNEYS = {'goncharov-1852': ('goncharov-pallada', 1852, 1854), 'karamzin-1789': ('karamzin-letters', 1789, 1790)}

def call(method, params):
    q = urllib.parse.urlencode({'method': method, 'params': json.dumps(params)})
    req = urllib.request.Request(f'{API}?{q}', headers={'User-Agent': 'ltsgo-kb/0.1'})
    return json.load(urllib.request.urlopen(req, timeout=60)).get('result') or {}

def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return 6371 * 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))

out = os.path.join(root, 'crawl', 'out', 'commons', 'pastvu.jsonl')
seen, n = set(), 0
with open(out, 'w', encoding='utf-8', newline='\n') as fh:
    for jk, (book, y0, y1) in JOURNEYS.items():
        D = json.load(open(os.path.join(root, 'proto', 'map', 'data', jk + '.json'), encoding='utf-8'))
        for i, s in enumerate(D['stops']):
            if s.get('lat') is None:
                continue
            # the oldest photos there are: up to ~70 years after the journey (photography starts ~1840)
            try:
                res = call('photo.giveNearestPhotos', {'geo': [s['lat'], s['lon']], 'limit': 30, 'year': 1826, 'year2': y1 + 70})
            except Exception as e:
                print('fail', s['name'], e); time.sleep(5); continue
            got = 0
            for p in res.get('photos') or []:
                d = km((s['lat'], s['lon']), p['geo'])
                if d > RAD or (book, s['key'], p['cid']) in seen:
                    continue
                seen.add((book, s['key'], p['cid']))
                fh.write(json.dumps({'journey': jk, 'book': book, 'stop_i': i, 'stop': s['name'], 'stop_key': s['key'],
                    'place_wikidata': s.get('wikidata'), 'cid': p['cid'], 'title': p.get('title'), 'year': p.get('year'),
                    'year2': p.get('year2'), 'km': round(d, 2), 'file': p['file'],
                    'thumb': 'https://pastvu.com/_p/h/' + p['file'], 'page': f"https://pastvu.com/p/{p['cid']}"}, ensure_ascii=False) + '\n')
                got += 1; n += 1
            print(jk, i, s['name'], got)
            time.sleep(1.2)
print('candidates', n, '->', out)
