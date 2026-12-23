# The reader: full texts of the books for proto/map/read.html (only public-domain texts from texts/<book>/).
#   proto/map/read/<journey>.json      title, author, source note, chapters (seq, part, heading, paragraphs), stops by §
#   proto/map/read/<journey>/<seq>.json  one chapter: paragraphs (and for a poem the original verses beside the translation)
# § is the same as everywhere on the map: "§ <seq>.<n>", n = index in body.split('\n\n') + 1.
# For the Odyssey § counts the Greek verses; the Russian lines are numbered by the Greek verse (texts/homer-odyssey/parallel.json, shift).
# Usage: py -3 -I -X utf8 tools/build_reader.py
import ast, json, os, re

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(root, 'proto', 'map', 'read')
BOOKS = {  # journey -> text folder
    'karamzin-1789': 'karamzin-letters',
    'goncharov-1852': 'goncharov-pallada',
    'polo-1271': 'marco-polo',
    'clavijo-1403': 'clavijo-samarkand',
    'nikitin-1468': 'nikitin-khozhenie',
    'homer-odyssey': 'homer-odyssey',
}
PARA = re.compile(r'§\s*(\d+)\.(\d+)')


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


SRC = {  # what the reader is told about the text (from texts/<book>/SOURCE.md)
    'karamzin-letters': ['Текст по изданию: Карамзин Н. М. Избранные сочинения в двух томах. М.–Л., 1964; без комментариев издания.',
                         'http://az.lib.ru/k/karamzin_n_m/text_0320.shtml'],
    'goncharov-pallada': ['Текст окончательной авторской редакции (с предисловием к 3-му изданию и очерком «Через двадцать лет», 1879).',
                          'http://az.lib.ru/g/goncharow_i_a/text_0082.shtml'],
    'marco-polo': ['Перевод И. П. Минаева (изд. 1902, под ред. В. В. Бартольда); главы CC–CCIX в переводе нет. Примечания позднейших изданий не берём.',
                   'https://ru.wikisource.org/wiki/Книга_о_разнообразии_мира_(Поло;_Минаев)'],
    'clavijo-samarkand': ['Перевод под редакцией И. И. Срезневского, СПб., 1881 (Сборник Отделения русского языка и словесности, т. 28, № 1), в современной орфографии; текст распознан со скана. Испанский текст — оттуда же, по изданию 1782 года, распознан со скана и не вычитан.',
                          'https://commons.wikimedia.org/wiki/File:Сборник_ОРЯиС-28-1881-Toronto.pdf'],
    'nikitin-khozhenie': ['Наш перевод на современный русский (2026, редактор не проверял); оригинал — древнерусский текст Троицкого списка по Викитеке. Деление на 8 частей — наше, в рукописи глав нет.',
                          'https://ru.wikisource.org/wiki/Хождение_за_три_моря_Афанасия_Никитина'],
    'homer-odyssey': ['Перевод В. А. Жуковского; оригинал — издание A. T. Murray, 1919 (Perseus Digital Library). Номера — стихи оригинала.',
                      'https://www.perseus.tufts.edu/'],
}


def source_note(folder):
    return SRC.get(folder, ['', ''])


def write(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def shift_of(table, book, v):  # Greek verse -> Russian line (1-based)
    s = 0
    for frm, sh in table.get(str(book), []):
        if v >= frm:
            s = sh
    return v + s


index = json.load(open(os.path.join(root, 'proto', 'map', 'data', 'index.json'), encoding='utf-8'))
for J in index:
    jk = J['journey']
    folder = BOOKS.get(jk)
    if not folder:
        continue
    P = load(os.path.join(root, 'texts', folder, 'passages.jsonl'))
    poem = jk == 'homer-odyssey'
    RU, shift = {}, {}
    if poem:
        RU = {x['seq']: x for x in load(os.path.join(root, 'texts', folder, 'passages.ru.jsonl'))}
        par = json.load(open(os.path.join(root, 'texts', folder, 'parallel.json'), encoding='utf-8'))
        shift = par.get('shift') or {}
        if isinstance(shift, str):
            shift = ast.literal_eval(shift)
    # prose with the original paragraph by paragraph: texts/<book>/original/reader.json {file, lang, by}
    rp = os.path.join(root, 'texts', folder, 'original', 'reader.json')
    OC = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else None
    OT = {x['seq']: [' '.join(t.split()) for t in x['body'].split('\n\n')] for x in load(os.path.join(root, 'texts', folder, 'original', OC['file']))} if OC else {}
    # our translation as the main text, the original under it (texts/<book>/parallel.json "reader": "tr" - Nikitin)
    pj = os.path.join(root, 'texts', folder, 'parallel.json')
    PJ = json.load(open(pj, encoding='utf-8')) if os.path.exists(pj) and not poem else None
    if PJ and PJ.get('reader') == 'tr':
        OC = {'lang': PJ['lang'], 'by': PJ['by']}
        OT = {x['seq']: [' '.join(t.split()) for t in x['body'].split('\n\n')] for x in P}
        P = load(os.path.join(root, 'texts', folder, PJ['file']))
    TEXT = {x['seq']: [' '.join(t.split()) for t in x['body'].split('\n\n')] for x in P}
    # stops by §: where the map quotes this place
    j = json.load(open(os.path.join(root, 'proto', 'map', 'data', jk + '.json'), encoding='utf-8'))
    stops = {}
    for i, s in enumerate(j['stops']):
        refs = set()
        for q in (s.get('quotes') or []) + (s.get('passages') or []):
            if isinstance(q, str):  # a bare quote: find its paragraph in the stop's chapter
                body = TEXT.get(s.get('passage'))
                k = ' '.join(q.split())[:60]
                hit = next((n for n, t in enumerate(body or []) if k and k in t), None)
                if hit is not None:
                    refs.add(f"{s['passage']}.{hit + 1}")
                continue
            for m in PARA.finditer(json.dumps(q, ensure_ascii=False)):
                refs.add(f'{m[1]}.{m[2]}')
        for r in sorted(refs, key=lambda x: tuple(map(int, x.split('.')))):
            stops.setdefault(r, []).append([i, s['name']])
    chapters = []
    for x in P:
        seq = x['seq']
        paras = [' '.join(t.split()) for t in x['body'].split('\n\n')]
        ch = {'seq': seq, 'heading': x.get('heading') or '', 'part': x.get('part')}
        if poem:
            ru = RU.get(seq)
            lines = [' '.join(t.split()) for t in ru['body'].split('\n\n')] if ru else []
            ch['heading'] = ru['heading'] if ru else re.sub(r'\s*\(.*\)$', '', ch['heading'])
            # Russian line for each Greek verse; a Russian line that no Greek verse points to joins the previous one
            tr = []
            for v in range(1, len(paras) + 1):
                r = shift_of(shift, seq, v)
                tr.append(lines[r - 1] if 0 < r <= len(lines) else '')
            body = {'seq': seq, 'heading': ch['heading'], 'paras': tr, 'orig': paras, 'lang': 'grc'}
        else:
            body = {'seq': seq, 'heading': ch['heading'], 'part': ch['part'], 'paras': paras}
            if OC:
                body.update({'orig': OT.get(seq, []), 'lang': OC['lang']})
        ch['n'] = len(paras)
        chapters.append(ch)
        write(os.path.join(out, jk, f'{seq}.json'), body)
    meta = {'journey': jk, 'slug': J.get('slug'), 'title': J.get('title_ru'), 'author': J.get('author_ru'), 'years': J.get('years'),
            'poem': poem, 'unit': 'стих' if poem else 'абзац', 'by': 'пер. В. А. Жуковского' if poem else (OC or {}).get('by', ''), **({'orig': True} if OC else {}),
            'source': source_note(folder)[0], 'source_url': source_note(folder)[1], 'chapters': chapters, 'stops': stops}
    write(os.path.join(out, jk + '.json'), meta)
    print(jk, len(chapters), 'chapters,', sum(c['n'] for c in chapters), 'paragraphs,', len(stops), 'stop marks')
