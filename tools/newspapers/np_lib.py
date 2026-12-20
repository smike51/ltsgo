import os, re, json, html, gzip, glob, urllib.parse
SP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_hits = {}
for d in ('delpher-dl', 'delpher-dl2'):
    p = os.path.join(SP, d, 'hits.json')
    if os.path.exists(p):
        for r in json.load(open(p, encoding='utf-8')):
            _hits[r['id'].split('urn=')[1]] = r
def norm(s): return ' '.join(s.split())
def delpher_text(urn):
    fn = re.sub(r'[^A-Za-z0-9]', '_', urn) + '.xml'
    for d in ('delpher-dl', 'delpher-dl2'):
        p = os.path.join(SP, d, 'ocr', fn)
        if os.path.exists(p):
            return norm(html.unescape(re.sub(r'<[^>]+>', ' ', open(p, encoding='utf-8').read())))
    raise FileNotFoundError(urn)
def cut(t, a, b):
    i = t.find(a)
    if i < 0: raise ValueError('start not found: ' + a)
    j = t.find(b, i)
    if j < 0: raise ValueError('end not found: ' + b)
    return t[i:j + len(b)]
def delpher(urn, a, b):
    urn = urn if urn.endswith(':ocr') else urn + ':ocr'
    r = _hits.get(urn, {})
    art = urn[:-4]
    issue = re.sub(r':a\d+$', '', art)
    q = cut(delpher_text(urn), a, b)
    return {'paper': (r.get('paper') or '').split(' : ')[0].strip(), 'date': {'gregorian': (r.get('date') or '')[:10].replace('/', '-')},
            'title': r.get('title'), 'quote': q,
            'url_scan': 'https://www.delpher.nl/nl/kranten/view?coll=ddd&identifier=' + art,
            'url_item': 'https://resolver.kb.nl/resolve?urn=' + issue, 'source_archive': 'Delpher (KB)', 'ocr_url': 'https://resolver.kb.nl/resolve?urn=' + urn}
def iln(ident, a, b, qword):
    d = os.path.join(SP, 'iln-dl')
    t = gzip.open(os.path.join(d, ident + '_hocr_searchtext.txt.gz')).read().decode('utf-8', 'replace')
    pi = json.loads(gzip.open(os.path.join(d, ident + '_hocr_pageindex.json.gz')).read())
    # quote is taken from normalised text; page from raw offset of first words
    i = t.find(a.split()[0] + ' ' + a.split()[1]) if len(a.split()) > 1 else t.find(a)
    nt = norm(t); q = cut(nt, a, b)
    # locate page: map normalised position back by searching raw text for first 25 chars normalised
    raw_pos = None
    words = a.split()
    pat = r'\s+'.join(re.escape(w) for w in words)
    m = re.search(pat, t)
    raw_pos = m.start() if m else 0
    pg = next((n for n, p in enumerate(pi) if p[0] <= raw_pos < p[1]), None)
    date = re.search(r'(\d{4}-\d\d-\d\d)', ident).group(1)
    return {'paper': 'The Illustrated London News', 'date': {'gregorian': date}, 'quote': q, 'page_n': pg,
            'url_scan': f'https://archive.org/details/{ident}/page/n{pg}/mode/1up?q=' + urllib.parse.quote_plus('"' + qword + '"'),
            'url_item': f'https://archive.org/details/{ident}', 'source_archive': 'Internet Archive (pub_illustrated-london-news)'}
