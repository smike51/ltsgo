import sys, os, re, gzip, json
d = sys.argv[1]; pat = re.compile(sys.argv[2]); w = int(sys.argv[3]); mx = int(sys.argv[4]) if len(sys.argv) > 4 else 3
for fn in sorted(os.listdir(d)):
    if not fn.endswith('_hocr_searchtext.txt.gz'): continue
    i = fn[:-len('_hocr_searchtext.txt.gz')]
    try:
        t = gzip.open(os.path.join(d, fn)).read().decode('utf-8', 'replace')
        pi = json.loads(gzip.open(os.path.join(d, i + '_hocr_pageindex.json.gz')).read())
    except Exception as e:
        continue
    ms = list(pat.finditer(t))
    if not ms: continue
    print(f"\n=== {i} ({len(ms)} hits)")
    last = -1; k = 0
    for m in ms:
        if m.start() < last: continue
        pg = next((n for n, p in enumerate(pi) if p[0] <= m.start() < p[1]), '?')
        a = max(0, m.start() - w); b = m.end() + w; last = b
        print(f'  [p n{pg}] …' + ' '.join(t[a:b].split()) + '…')
        k += 1
        if k >= mx: break
