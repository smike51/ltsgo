import sys, time, urllib.request, urllib.parse, re, json, os
out = sys.argv[1]; UA = {"User-Agent": "ltsgo-research/0.1"}
QS = [('Greta', '01-08-1855', '31-03-1856'), ('Ajan OR Ayan', '01-06-1855', '31-03-1856'), ('Manilla AND Russisch', '01-02-1854', '31-08-1854'),
      ('Loo-Choo OR Lioe-Kioe OR Napa', '01-01-1854', '31-08-1854'), ('Hakodadi AND Russisch', '01-01-1855', '31-12-1855'), ('Kaap AND Pallas', '01-03-1853', '31-08-1853'),
      ('Sjanghai OR Shanghae', '01-09-1853', '31-01-1854')]
res = []
for q, a, b in QS:
    cql = f'({q}) AND date within "{a} {b}"'
    url = "https://jsru.kb.nl/sru/sru?" + urllib.parse.urlencode({'query': cql, 'x-collection': 'DDD_artikel', 'recordSchema': 'ddd', 'maximumRecords': 60})
    t = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode('utf-8')
    n = re.search(r'<srw:numberOfRecords>(\d+)', t)
    for rec in re.findall(r'<srw:recordData>(.*?)</srw:recordData>', t, re.S):
        g = lambda tag: (re.search(f'<{tag}>([^<]*)</{tag}>', rec) or [None, None])[1]
        res.append({'q': q, 'date': g('dc:date'), 'title': g('dc:title'), 'paper': g('ddd:papertitle'), 'id': g('dc:identifier'), 'page': g('ddd:page'), 'type': g('dc:type')})
    print(q, n and n.group(1), flush=True); time.sleep(1.5)
json.dump(res, open(os.path.join(out, 'hits.json'), 'w', encoding='utf-8'), ensure_ascii=False)
os.makedirs(os.path.join(out, 'ocr'), exist_ok=True)
for r in res:
    if r['type'] != 'artikel': continue
    fn = os.path.join(out, 'ocr', re.sub(r'[^A-Za-z0-9]', '_', r['id'].split('urn=')[1]) + '.xml')
    if os.path.exists(fn): continue
    try: open(fn, 'wb').write(urllib.request.urlopen(urllib.request.Request(r['id'].replace('http:', 'https:'), headers=UA), timeout=30).read())
    except Exception as e: print('ERR', e)
    time.sleep(1)
