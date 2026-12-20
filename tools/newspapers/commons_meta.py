import sys, json, time, urllib.request, urllib.parse, re, html
UA = {"User-Agent": "ltsgo-research/0.1 (research script)"}
titles = sys.argv[2:]
res = {}
for i in range(0, len(titles), 20):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({'action':'query','prop':'imageinfo','iiprop':'extmetadata|url|size','titles':'|'.join(titles[i:i+20]),'format':'json'})
    d = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
    for p in d['query']['pages'].values():
        ii = (p.get('imageinfo') or [{}])[0]; m = ii.get('extmetadata', {})
        g = lambda k: ' '.join(html.unescape(re.sub('<[^>]+>', ' ', m.get(k, {}).get('value', ''))).split())
        res[p['title']] = {'url': 'https://commons.wikimedia.org/wiki/' + p['title'].replace(' ', '_'), 'file': ii.get('url'), 'w': ii.get('width'), 'author': g('Artist'), 'license': g('LicenseShortName'), 'date': g('DateTimeOriginal'), 'desc': g('ImageDescription')[:400], 'credit': g('Credit')[:200]}
    time.sleep(1.5)
json.dump(res, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
