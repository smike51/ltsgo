import sys, json, os, re, html
d = sys.argv[1]; pat = re.compile(sys.argv[2], re.I); w = int(sys.argv[3]) if len(sys.argv) > 3 else 300
h = {r['id'].split('urn=')[1]: r for r in json.load(open(os.path.join(d, 'hits.json'), encoding='utf-8'))}
for fn in sorted(os.listdir(os.path.join(d, 'ocr'))):
    t = open(os.path.join(d, 'ocr', fn), encoding='utf-8', errors='replace').read()
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t)); t = ' '.join(t.split())
    urn = next((k for k in h if re.sub(r'[^A-Za-z0-9]', '_', k) + '.xml' == fn), fn)
    r = h.get(urn, {})
    ms = list(pat.finditer(t))
    if not ms: continue
    print(f"\n=== {r.get('date','')[:10]} | {r.get('paper','')[:40]} | {r.get('title','')[:50]} | {urn} | len {len(t)}")
    last = -1
    for m in ms[:4]:
        if m.start() < last: continue
        a = max(0, m.start() - w); b = m.end() + w; last = b
        print('  …' + t[a:b] + '…')
