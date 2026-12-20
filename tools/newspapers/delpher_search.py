import sys, time, urllib.request, urllib.parse, re, json, os
out = sys.argv[1]
UA = {"User-Agent": "ltsgo-research/0.1"}
QS = [
 ('Poutiatin OR Poutiatine OR Putiatin OR Putiatine OR Poutjatin', '01-01-1852', '31-12-1856'),
 ('Nagasaki AND (Russen OR Russische)', '01-08-1853', '31-12-1854'),
 ('Simoda OR Simodha OR Shimoda', '01-01-1854', '31-12-1855'),
 ('(Diana AND fregat) AND (Japan OR Simoda)', '01-01-1855', '31-12-1855'),
 ('Petropaulowski OR Petropawlowsk OR Petropaulovski OR Petropavlovsk', '01-06-1854', '31-12-1855'),
 ('Perry AND Japan', '01-01-1853', '31-12-1854'),
 ('Shanghai AND (opstandelingen OR rebellen OR insurgenten)', '01-09-1853', '31-03-1854'),
 ('Pallas AND (Japan OR Russisch)', '01-01-1853', '31-12-1854'),
 ('Desima OR Decima', '01-08-1853', '31-12-1855'),
]
res = []
for q, a, b in QS:
    cql = f'({q}) AND date within "{a} {b}"'
    for start in (1, 51):
        url = "https://jsru.kb.nl/sru/sru?" + urllib.parse.urlencode({'query': cql, 'x-collection': 'DDD_artikel', 'recordSchema': 'ddd', 'maximumRecords': 50, 'startRecord': start})
        t = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode('utf-8')
        n = re.search(r'<srw:numberOfRecords>(\d+)', t)
        for rec in re.findall(r'<srw:recordData>(.*?)</srw:recordData>', t, re.S):
            g = lambda tag: (re.search(f'<{tag}>([^<]*)</{tag}>', rec) or [None, None])[1]
            res.append({'q': q, 'date': g('dc:date'), 'title': g('dc:title'), 'paper': g('ddd:papertitle'), 'id': g('dc:identifier'), 'page': g('ddd:page'), 'type': g('dc:type')})
        print(q, start, n and n.group(1), flush=True)
        time.sleep(1.5)
        if not n or int(n.group(1)) <= 50: break
json.dump(res, open(os.path.join(out, 'hits.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
