import sys, json, time, urllib.request, os, re
out = sys.argv[1]
UA = {"User-Agent": "ltsgo-research/0.1"}
h = json.load(open(os.path.join(out, 'hits.json'), encoding='utf-8'))
sel = {}
for r in h:
    t = (r['title'] or '').upper()
    if r['q'].startswith(('Poutiatin', '(Diana', 'Nagasaki', 'Pallas')) or any(k in t for k in ('JAPAN', 'JAPON', 'KAMSCHATKA', 'CHINA', 'SIMODA')) or (r['q'].startswith('Petro') and r['date'] < '1855/01/15') or (r['q'].startswith('Shanghai') and r['date'] < '1854/01/15'):
        sel[r['id']] = r
d = os.path.join(out, 'ocr'); os.makedirs(d, exist_ok=True)
for i, r in sel.items():
    fn = os.path.join(d, re.sub(r'[^A-Za-z0-9]', '_', i.split('urn=')[1]) + '.xml')
    if os.path.exists(fn): continue
    for t in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(i, headers=UA), timeout=60).read(); open(fn, 'wb').write(b); break
        except Exception as e:
            print('ERR', i, e, flush=True); time.sleep(30 if getattr(e,'code',0)==429 else 5)
    time.sleep(1.2)
print('done', len(sel))
