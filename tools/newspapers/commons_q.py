import sys, json, time, urllib.request, urllib.parse
UA = {"User-Agent": "ltsgo-research/0.1 (research script)"}
out = open(sys.argv[1], 'w', encoding='utf-8')
for q in sys.argv[2:]:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({'action':'query','list':'search','srsearch':q,'srnamespace':6,'srlimit':25,'format':'json'})
    for t in range(3):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()); break
        except Exception as e:
            print('ERR', e); time.sleep(45)
    out.write(f"## {q}\n")
    for s in d['query']['search']:
        out.write(s['title'] + ' | ' + s['snippet'].replace('<span class="searchmatch">','').replace('</span>','')[:150] + '\n')
    time.sleep(1.5)
