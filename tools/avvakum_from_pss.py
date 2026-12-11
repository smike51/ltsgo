"""Archimandrite Avvakum's diary of 1853, as quoted in the commentary to Goncharov's Complete Works, vol. 3 (2000),
tied to the paragraphs and stops of "Фрегат «Паллада»".

    py -3 -I -X utf8 tools/avvakum_from_pss.py <feb page .htm, cp1251> [--fetch]

The FEB page (http://feb-web.ru/feb/gonchar/texts/gon97/g03/g03-391-.htm?cmd=p) holds the whole commentary. Each note starts
"С. <page>. <lemma from Goncharov> — <commentary>"; Avvakum's words stand in «...» followed by "(Аввакум. С. N)" — pages of
«Дневник кругосветного плавания на фрегате „Паллада“ (1853 год)…», Тверь, 1998. Only his words (public domain: he died in 1866),
the date he wrote them, his page and the lemma (Goncharov's words) are kept — never the editors' commentary.

Out: crawl/out/avvakum-pss3.jsonl (all notes, with the Goncharov paragraph found) and proto/map/data/avvakum.json
({journey: {"<stop index>": [notes]}}). A note is a proposal: the paragraph is found by the lemma, the stop by the date.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK, JOURNEY = 'goncharov-pallada', 'goncharov-1852'
MON = ['январ', 'феврал', 'март', 'апрел', 'ма', 'июн', 'июл', 'август', 'сентябр', 'октябр', 'ноябр', 'декабр']
MONTH_RE = '|'.join(m + (r'[яй]' if m == 'ма' else '') for m in MON)
GEN = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
SRC = ('Архимандрит Аввакум (Честной). Дневник кругосветного плавания на фрегате «Паллада» (1853 год). Тверь, 1998; '
       'выписка по комментарию: Гончаров И. А. Полн. собр. соч. и писем. Т. 3. СПб., 2000')


def page_text(path):
    t = open(path, 'rb').read().decode('cp1251', 'replace')
    t = re.sub(r'(?is)<(script|style).*?</\1>', ' ', t)
    t = re.sub(r'(?i)<br\s*/?>|</p>|</div>', '\n', t)
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    t = re.sub(r'[ \t\xa0]+', ' ', t)
    t = re.sub(r'\n- \d+ -\n', ' ', t)  # page numbers of the printed volume inside a paragraph
    return '\n'.join(x.strip() for x in t.split('\n') if x.strip())


def norm(s):
    s = s.lower().replace('ё', 'е')
    return ' '.join(re.sub(r'[^0-9a-zа-я ]+', ' ', s).split())


def notes(t):
    out = []
    for p in re.split(r'\n(?=С\. \d+\. )', t):
        if 'Аввакум. С' not in p:
            continue
        m = re.match(r'С\. (\d+)\. (.*?)(?: — |\n)', p, re.S)
        if not m:
            continue
        page, lemma = int(m.group(1)), ' '.join(m.group(2).split())
        lemma = re.split(r';\s*см\.', lemma)[0].strip()  # the editors' "see also" is not Goncharov's text
        pos = 0
        for c in re.finditer(r'\(Аввакум\. С\. ([\d—–-]+)\)', p):
            seg, pos = p[pos:c.start()], c.end()
            qs, tail = [], seg
            while True:  # the run of «...» right before the citation
                mm = re.search(r'«((?:[^«»]|«[^«»]*»)*)»\s*[;,.]?\s*$', tail)
                if not mm:
                    break
                qs.insert(0, ' '.join(mm.group(1).split()))
                tail = tail[:mm.start()]
            plain = re.sub(r'«(?:[^«»]|«[^«»]*»)*»', ' ', seg)
            d = re.findall(r'(\d{1,2})(?:\s*(?:и|—|-)\s*\d{1,2})?\s+(' + MONTH_RE + r')\w*(?:\s+(18\d\d))?', plain)
            date = None
            if d:
                day, mon, yr = d[-1]
                date = {'day': int(day), 'month': next(k for k, x in enumerate(MON) if mon.startswith(x)) + 1, 'year': int(yr or 1853)}
            if qs:
                out.append({'pss_page': page, 'lemma': lemma, 'avv_page': c.group(1).replace('—', '–'), 'quotes': qs, 'date': date})
    return out


def main():
    t = page_text(sys.argv[1])
    ns = [n for n in notes(t) if not (n['date'] and n['date']['year'] != 1853) and n['pss_page'] >= 200]  # vol. 3 is 1853 only
    paras = []  # (chapter seq, i, normalised text)
    for line in open(os.path.join(ROOT, 'texts', BOOK, 'passages.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        for i, b in enumerate(r['body'].split('\n\n')):
            paras.append((r['seq'], i, norm(b)))
    j = json.load(open(os.path.join(ROOT, 'proto', 'map', 'data', JOURNEY + '.json'), encoding='utf-8'))
    stops = j['stops']
    last = None
    for n in ns:
        # the lemma: Goncharov's words, "~" marks a gap; find the longest piece in the book
        pieces = sorted((norm(x) for x in n['lemma'].replace('...', ' ').split('~')), key=len, reverse=True)
        n['para'] = None
        for pc in pieces:
            w = pc.split()
            for k in (len(w), 8, 5):  # the whole piece, then its first words
                key = ' '.join(w[:k])
                if len(key) < 12:
                    continue
                hit = [(s, i) for s, i, b in paras if key in b]
                if hit:
                    # several hits: the one nearest after the previous note (notes go in the order of the book)
                    hit.sort(key=lambda h: (last is not None and h < last, h))
                    n['para'] = f'{hit[0][0]}.{hit[0][1] + 1}'
                    last = hit[0]
                    break
            if n['para']:
                break
        lm = re.match(r'\.*\s*(\d{1,2})-?го(?:\s+(' + MONTH_RE + r'))?', n['lemma'])
        if lm and lm.group(2):  # "2-го августа." — Goncharov's own date of the entry
            n['date'] = {'day': int(lm.group(1)), 'month': next(k for k, x in enumerate(MON) if lm.group(2).startswith(x)) + 1, 'year': 1853}
        elif lm and out_prev and not n['date']:  # "21-го." — the month of the previous note, the next one if the day went back
            mo = out_prev['month'] + (1 if int(lm.group(1)) < out_prev['day'] else 0)
            n['date'] = {'day': int(lm.group(1)), 'month': mo, 'year': 1853}
        if n['date']:
            out_prev = dict(n['date'])
        n['date_text'] = f"{n['date']['day']} {GEN[n['date']['month'] - 1]} {n['date']['year']}" if n['date'] else None
    # stop: by date — the last stop reached on or before the day of the entry (the diary and the book both keep the
    # Russian, Julian, calendar); arrivals the route data lacks or gives as a month only are set here, approximately
    ARR = {24: '1853-07-25', 27: '1853-11-20', 28: '1853-12-21'}  # Peel Island, Shanghai, Nagasaki again
    arr = sorted((ARR.get(k) or s.get('arrived'), k) for k, s in enumerate(stops)
                 if len(ARR.get(k) or s.get('arrived') or '') == 10)
    res, prev = {}, None
    for n in ns:
        n['stop'] = prev
        if n['date']:
            d = f"{n['date']['year']}-{n['date']['month']:02d}-{n['date']['day']:02d}"
            before = [k for a, k in arr if a <= d]
            n['stop'] = before[-1] if before else None
        prev = n['stop']
        if n['stop'] is not None:
            res.setdefault(str(n['stop']), []).append(
                {'date': n['date_text'], 'quotes': n['quotes'], 'avv_page': n['avv_page'], 'para': n['para'],
                 'lemma': n['lemma'], 'pss_page': n['pss_page']})
    os.makedirs(os.path.join(ROOT, 'crawl', 'out'), exist_ok=True)
    with open(os.path.join(ROOT, 'crawl', 'out', 'avvakum-pss3.jsonl'), 'w', encoding='utf-8') as f:
        for n in ns:
            f.write(json.dumps({**n, 'status': 'proposal', 'source': SRC}, ensure_ascii=False) + '\n')
    with open(os.path.join(ROOT, 'proto', 'map', 'data', 'avvakum.json'), 'w', encoding='utf-8') as f:
        json.dump({JOURNEY: {'source': SRC, 'stops': res}}, f, ensure_ascii=False, indent=1)
    print(len(ns), 'notes;', sum(1 for n in ns if n['para']), 'with a paragraph;', sum(1 for n in ns if n['date']), 'dated;',
          'stops:', {stops[int(k)]['name']: len(v) for k, v in res.items()})


out_prev = None
if __name__ == '__main__':
    main()
