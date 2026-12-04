# Resolve every Wikidata Q we use into the best Wikipedia article for a Russian reader.
# Rule (owner, 04.12.2026): the Russian article; another language only if it is clearly fuller
# (ru shorter than RU_SHARE of the longest one, or no ru at all). Wikidata is never shown to readers.
# Writes kb/staging/_shared/wiki_links.json: {Q: {"best": url, "lang": "ru", "links": {lang: url}, "len": {lang: bytes}}}
# Usage: python -I tools/wiki_links.py [--refresh]   (without --refresh, only Q's not yet in the file)
import glob, json, os, re, sys, time, urllib.parse, urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{root}/kb/staging/_shared/wiki_links.json'
LANGS = ['ru', 'en', 'de', 'fr', 'ja', 'it', 'es', 'nl', 'pt', 'zh', 'pl', 'uk']
RU_SHARE = 0.4
UA = {'User-Agent': 'ltsgo-wiki-links/1.0 (literary travel guide research script)'}

def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and i < tries - 1:
                time.sleep(5 * (i + 1)); continue
            raise

def collect():
    qs = set()
    for f in [f'{root}/kb/staging/_shared/entities.jsonl'] + glob.glob(f'{root}/crawl/out/*.jsonl'):
        for l in open(f, encoding='utf-8'):
            qs.update(re.findall(r'"(?:wikidata|author_wikidata|q)":\s*"(Q\d+)"', l))
    for f in glob.glob(f'{root}/proto/*/data.json'):
        qs.update(re.findall(r'"q":\s*"(Q\d+)"', open(f, encoding='utf-8').read()))
    return sorted(qs, key=lambda q: int(q[1:]))

def main():
    have = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) and '--refresh' not in sys.argv else {}
    todo = [q for q in collect() if q not in have]
    print('to resolve:', len(todo), 'already:', len(have))
    titles = {}  # q -> {lang: title}
    for i in range(0, len(todo), 50):
        batch = todo[i:i + 50]
        d = get('https://www.wikidata.org/w/api.php?action=wbgetentities&format=json&props=sitelinks&ids=' + '|'.join(batch))
        for q, e in d.get('entities', {}).items():
            q2 = e.get('id', q)  # redirects
            sl = e.get('sitelinks', {})
            titles[q] = {l: sl[l + 'wiki']['title'] for l in LANGS if l + 'wiki' in sl}
            if q2 != q: titles[q]['_redirect'] = q2
        time.sleep(1)
    by_lang = {}
    for q, t in titles.items():
        for l, ti in t.items():
            if not l.startswith('_'): by_lang.setdefault(l, []).append((q, ti))
    lens = {}
    for l, items in by_lang.items():
        for i in range(0, len(items), 50):
            chunk = items[i:i + 50]
            d = get(f'https://{l}.wikipedia.org/w/api.php?action=query&format=json&prop=info&redirects=1&titles='
                    + urllib.parse.quote('|'.join(t for _, t in chunk)))
            norm = {n['from']: n['to'] for n in d['query'].get('normalized', [])}
            redir = {n['from']: n['to'] for n in d['query'].get('redirects', [])}
            ln = {p['title']: p.get('length', 0) for p in d['query']['pages'].values() if 'missing' not in p}
            for q, t in chunk:
                t2 = redir.get(norm.get(t, t), norm.get(t, t))
                if t2 in ln: lens.setdefault(q, {})[l] = ln[t2]
            time.sleep(0.5)
        print(l, len(items))
    for q in todo:
        t = titles.get(q, {})
        L = lens.get(q, {})
        links = {l: f'https://{l}.wikipedia.org/wiki/' + urllib.parse.quote(t[l].replace(' ', '_')) for l in L}
        if not L:
            have[q] = {'best': None, 'lang': None, 'links': {}, 'len': {}}; continue
        top = max(L, key=L.get)
        lang = 'ru' if 'ru' in L and L['ru'] >= RU_SHARE * L[top] else top
        have[q] = {'best': links[lang], 'lang': lang, 'links': links, 'len': L}
    json.dump(have, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    from collections import Counter
    print('done', len(have), Counter(v['lang'] for v in have.values()).most_common())
    export(have)

def export(have):
    # the slim reader-facing map used by proto/map: Q -> best article URL
    json.dump({q: v['best'] for q, v in have.items() if v.get('best')},
              open(f'{root}/proto/map/data/wiki.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))

main()
