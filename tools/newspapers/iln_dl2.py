import json, sys, time, urllib.request, os
from concurrent.futures import ThreadPoolExecutor
out = sys.argv[1]
UA = {"User-Agent": "ltsgo-research/0.1"}
def get(url):
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r: return r.read()
        except Exception as e:
            print('ERR', url, e, flush=True); time.sleep(60 if getattr(e,'code',0)==429 else 8)
docs = json.load(open(os.path.join(out, '_list.json')))
def job(i):
    for suf in ('_hocr_searchtext.txt.gz', '_hocr_pageindex.json.gz'):
        p = os.path.join(out, i + suf)
        if os.path.exists(p): continue
        b = get(f"https://archive.org/download/{i}/{i}{suf}")
        if b: open(p, 'wb').write(b)
        time.sleep(1)
    print(i, flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(job, sorted(d['identifier'] for d in docs)))
