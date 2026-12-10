# Documents of an expedition (reports, letters of participants) for proto/map.
# Source: kb/staging/<book>/docs/<id>.json (+ the text in texts/<book>/related/<id>/text.txt, public domain only)
#   ->  proto/map/docs/<id>.json   (the full text by paragraphs, where it was printed, links to the scan and the text source)
#   ->  proto/map/data/docs.json   {journey: {docs: [...], stops: {stop key: [{id, passage?, quote, p, note}]}}}
# A document is tied to a stop only by a phrase ("find") that stands verbatim in its text; the sentence around it is shown
# at the stop. "book_ref.find" must stand in the book (passages.jsonl) and gives the "§ chapter.paragraph" of the reference.
# The build stops on any phrase that is not found. Usage: py -3 -I -X utf8 tools/build_docs.py
import glob, json, os, re, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
norm = lambda s: ' '.join(s.split())
SENT = re.compile(r'(?<=[.!?]) (?=[А-ЯЁ0-9«])')

srcs = {}
for src in sorted(glob.glob(f'{root}/kb/staging/*/docs/*.json')):
    D = json.load(open(src, encoding='utf-8'))
    if D.get('licence') != 'PD':
        sys.exit(f"{D['id']}: only public domain texts are published in full")
    D['paras'] = [norm(p) for p in open(f"{root}/{D['text']}", encoding='utf-8').read().split('\n\n') if p.strip()]
    srcs[D['id']] = D


def locate(doc, phrase, who):
    """(paragraph index, sentence) of the phrase in the document."""
    for i, p in enumerate(srcs[doc]['paras']):
        if phrase in p:
            parts = []
            for x in SENT.split(p):              # "г. Бутакова", "С. Петербург" are not sentence ends
                if parts and re.search(r'(?:^|[ (])(?:г|гг|стат|т|[А-ЯЁ])\.$', parts[-1]):
                    parts[-1] += ' ' + x
                else:
                    parts.append(x)
            s = next(x for x in parts if phrase in x or phrase[:40] in x)
            if len(s) > 460:                       # a very long period: keep the part around the phrase
                a = max(0, s.find(phrase[:40]) - 160)
                cut = s[a:a + 440].rsplit(' ', 1)[0]
                s = ('… ' + cut.split(' ', 1)[1] if a else cut) + ' …'
            return i, re.sub(r' ?\[\d+\] ?', ' ', s).strip()
    sys.exit(f'{who}: phrase not found in {doc}: {phrase}')


index = {}
os.makedirs(f'{root}/proto/map/docs', exist_ok=True)
for did, D in srcs.items():
    J = index.setdefault(D['journey'], {'docs': [], 'stops': {}})
    card = {k: D[k] for k in ('id', 'kind', 'short', 'author', 'person', 'published') if D.get(k)}
    J['docs'].append(card)
    for s in D.get('stops', []):
        src_doc = s.get('find_in', did)
        p, quote = locate(src_doc, s['find'], did)
        e = {'id': did, 'quote': quote}
        if src_doc == did:
            e['p'] = p
        else:
            e['quote_from'] = srcs[src_doc]['short']
        for k in ('passage', 'note'):
            if k in s:
                e[k] = s[k]
        J['stops'].setdefault(s['key'], []).append(e)
    out = {k: D[k] for k in ('id', 'kind', 'title', 'short', 'author', 'person', 'written', 'published', 'licence', 'about',
                             'url_text', 'url_text_label', 'text_note', 'url_scan', 'scan_note') if D.get(k) is not None}
    if D.get('book_ref'):
        ref, hit = D['book_ref'], None
        for line in open(f"{root}/texts/{D['book']}/passages.jsonl", encoding='utf-8'):
            P = json.loads(line)
            for n, b in enumerate(P['body'].split('\n\n'), 1):
                if ref['find'] in norm(b):
                    hit = f"§ {P['seq']}.{n}"
        if not hit:
            sys.exit(f'{did}: book_ref not found in the book')
        out['book_ref'] = {'para': hit, 'note': ref['note']}
    out['paras'] = D['paras']
    json.dump(out, open(f'{root}/proto/map/docs/{did}.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(did, 'paragraphs', len(D['paras']), 'stops', len(D.get('stops', [])), out.get('book_ref', {}).get('para', ''))

def when(c):                                    # the list goes in the order of printing: year, issue number
    m = re.search(r'(1[78]\d\d), № (\d+)', c.get('published', ''))
    return (int(m.group(1)), int(m.group(2))) if m else (9999, 0)


for J in index.values():
    J['docs'].sort(key=when)
    order = [c['id'] for c in J['docs']]
    for v in J['stops'].values():
        v.sort(key=lambda e: order.index(e['id']))
json.dump(index, open(f'{root}/proto/map/data/docs.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
