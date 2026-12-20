# Newspaper items, round 5 (11.12.2026): the Dutch in Japan (Dejima), Spanish Manila, Manila cigars.
# Usage: py -3 -I -X utf8 items_g5.py <delpher-dl3 dir> <iln-dl dir> <out.jsonl>
# delpher-dl3/*.txt: first line = SRU record (json), rest = OCR text (made by the scratch script ocr.py).
import sys, os, re, json, html, gzip, glob, urllib.parse
D3, ILN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
def norm(s): return ' '.join(html.unescape(s).split())
def cut(t, a, b):
    i = t.find(a)
    if i < 0: raise ValueError('start not found: ' + a)
    j = t.find(b, i)
    if j < 0: raise ValueError('end not found: ' + b)
    return t[i:j + len(b)]
def delpher(urn, a, b):
    fn = os.path.join(D3, re.sub(r'[^\w]', '_', urn if urn.endswith(':ocr') else urn + ':ocr') + '.txt')
    head, body = open(fn, encoding='utf-8').read().split('\n', 1)
    r = json.loads(head); art = urn.replace(':ocr', '')
    issue = re.sub(r':a\d+$', '', art)
    return {'paper': (r.get('paper') or '').split(' : ')[0].strip(), 'date': {'gregorian': r['date'][:10].replace('/', '-')},
            'title': r.get('title'), 'quote': cut(norm(body), a, b),
            'url_scan': 'https://www.delpher.nl/nl/kranten/view?coll=ddd&identifier=' + art,
            'url_item': 'https://resolver.kb.nl/resolve?urn=' + issue, 'source_archive': 'Delpher (KB)',
            'ocr_url': 'https://resolver.kb.nl/resolve?urn=' + art + ':ocr'}
def iln(ident, a, b, qword):
    t = gzip.open(os.path.join(ILN, ident + '_hocr_searchtext.txt.gz')).read().decode('utf-8', 'replace')
    pi = json.loads(gzip.open(os.path.join(ILN, ident + '_hocr_pageindex.json.gz')).read())
    q = cut(norm(t), a, b)
    m = re.search(r'\s+'.join(re.escape(w) for w in a.split()), t)
    pg = next((n for n, p in enumerate(pi) if p[0] <= (m.start() if m else 0) < p[1]), None)
    return {'paper': 'The Illustrated London News', 'date': {'gregorian': re.search(r'(\d{4}-\d\d-\d\d)', ident).group(1)}, 'quote': q,
            'url_scan': f'https://archive.org/details/{ident}/page/n{pg}/mode/1up?q=' + urllib.parse.quote_plus('"' + qword + '"'),
            'url_item': f'https://archive.org/details/{ident}', 'source_archive': 'Internet Archive (pub_illustrated-london-news)'}
J = 'goncharov-1852'
IMG = lambda f, title, author, lic: {'url': 'https://commons.wikimedia.org/wiki/File:' + f.replace(' ', '_'), 'title': title, 'author': author, 'licence': lic}
items = []
def add(base, **kw):
    x = {'journey': J}; x.update(base); x.update(kw); x.setdefault('status', 'proposal'); items.append(x)

# --- The Dutch in Japan ---
add(delpher('MMKB32:164587085:mpeg21:a00007', 'oordeelde de Nederlandsche regering', 'stelsel van afzondering'),
    lang='nl', place='Batavia', theme='dutch-in-japan',
    summary_ru='Официальная справка батавийской газеты накануне прихода Перри: в 1844 году голландский фрегат «Палембанг» привёз сёгуну письмо короля Виллема II с предупреждением, что двухсотлетняя закрытость Японии опасна; Япония вежливо и твёрдо ответила, что законы предков не изменит. Голландцы — единственные европейцы, допущенные в Нагасаки, — объясняют, почему их «опекунство» над Японией кончается.',
    translation_ru='…нидерландское правительство сочло, что пришло время, и почло себя призванным обратиться к японскому с торжественным предостережением от государя к государю против растущих опасностей поддерживаемой там более двух столетий системы обособления',
    image=IMG('View of Dejima in Nagasaki Bay Folding Screen by Kawahara Keiga c1836.jpg', 'Вид Дэдзимы в Нагасакской бухте (ширма, ок. 1836)', 'Кавахара Кэйга', 'CC BY-SA 4.0 (реставрация; оригинал PD)'),
    stop='nagasaki-port', stop_i=25, people=[], event='sakoku',
    why='Цитата дословно из OCR Delpher (ошибка распознавания «lot» вместо «tot» оставлена). Справка правительственная, перепечатка сообщения Министерства колоний (то же — Provinciale Drentsche en Asser courant 19.08.1852, «Nederland en Japan»). Фон для §10.116 (Гончаров о голландцах «в тюрьме»).')
add(delpher('MMKB32:164584040:mpeg21:a00004' if False else 'ddd:010788093:mpeg21:a0005', 'dat voor de Nederlanders van nu af', 'zullen zijn opengesteld'),
    lang='nl', place="'s-Gravenhage", theme='dutch-in-japan',
    summary_ru='Министерство колоний сообщает: капитан-лейтенант Фабиус на пароходе «Сумбинг» ушёл из Японии 26 октября 1854 года с вестью, что голландцы никогда не будут поставлены ниже других народов и что им, кроме Дэдзимы, открыты Симода и Хакодате. Директор фактории Донкер Курциус получил от японцев «почётные знаки доверия». Это тот самый обер-гофт, который в 1853 году сказался больным и не приехал к Путятину (§10.116).',
    translation_ru='…что для нидерландцев отныне, кроме их поселения на Дециме, будут открыты также гавани Симода и Хакодате',
    image=IMG('Paddle steamer Soembing gift by King William III.jpg', 'Колёсный пароход «Сумбинг» (позже «Канко-мару»)', 'неизвестный автор', 'Public domain'),
    stop='nagasaki-port', stop_i=25, people=[], event='japan-race',
    why='Цитата дословно из OCR Delpher (Nederlandsche staatscourant 25.01.1855). Голландцы получили то же, что Перри и Путятин, — подтверждение «гонки за Японию». Донкер Курциус — en.wikipedia.org/wiki/Janus_Henricus_Donker_Curtius (последний опперхофд, 1852–1855).')
add(delpher('ddd:010788094:mpeg21:a0009', 'aan de Japanezen is alle handel', 'voortdurend verboden.'),
    lang='nl', place="'s-Gravenhage", theme='dutch-in-japan',
    summary_ru='Перепечатка отчёта о визите британского адмирала Стирлинга в Нагасаки осенью 1854 года: англичане получили то же, что Перри, но торговать японцам по-прежнему разрешено только с голландцами и китайцами. Двухсотлетняя монополия Дэдзимы ещё держится.',
    translation_ru='…японцам вся торговля с иностранцами, за исключением нидерландцев и китайцев, по-прежнему запрещена.',
    stop='nagasaki-port', stop_i=35, people=[], event='sakoku',
    why='Цитата дословно из OCR Delpher (Nederlandsche staatscourant 26.01.1855, «Japan»). Стирлинг пришёл в Нагасаки в сентябре 1854 — в тот же год, когда там стояла эскадра Путятина.')
add(iln('sim_illustrated-london-news_1855-01-13_26_723', 'The Ditch factory, or prison, at Desima is next passed', 'is next passed', 'Desima'),
    title='Admiral Stirling at Nagasaki', lang='en', place='London', theme='dutch-in-japan',
    summary_ru='Рассказ ILN о входе британской эскадры Стирлинга в Нагасаки (с картой бухты): мимо проходят «голландскую факторию, или тюрьму, на Десиме». Англичанин видит Дэдзиму так же, как Гончаров за год до него: «Жалкое положение — сидеть в тюрьме» (§10.116).',
    translation_ru='Затем проходят голландскую факторию, или тюрьму, на Десиме',
    image=IMG('Picture of Dejima, Japan, 1852.jpg', 'Дэдзима, литография ок. 1850 (Нагасаки)', 'неизвестный японский литограф', 'Public domain'),
    stop='nagasaki-port', stop_i=25, people=[], event='japan-race',
    why='Цитата дословно из OCR (Ditch = Dutch, ошибка распознавания оставлена). Страница по индексу hOCR; на той же странице — карта бухты Нагасаки, её стоит посмотреть по скану. Перекличка с §10.116 и §10.156 («Вот, наконец, и голландская фактория. Несколько голландцев сидят на балконе»).')
add(delpher('ddd:010073921:mpeg21:a0004', 'Zijne standvastigheid, volharding en onkreukbare trouw', 'in onze oogen'),
    lang='nl', place='Amsterdam', theme='dutch-in-japan',
    summary_ru='Амстердамская газета в январе 1854 года, когда вся Европа заговорила о Японии, вспоминает Хендрика Дуфа — директора Дэдзимы в 1803–1817 годах, который все наполеоновские войны продержал голландский флаг на крошечном острове. Его бумаги за 17 лет утонули вместе с кораблём на пути домой. Газета называет и книгу Лаутса о голландцах «в Фирадо и на Дециме».',
    translation_ru='Его стойкость, упорство и неподкупная верность возвышают его в наших глазах',
    stop='nagasaki-port', stop_i=25, people=[], event='sakoku',
    why='Цитата дословно из OCR Delpher (hein = hem, ошибка распознавания). Дуф — en.wikipedia.org/wiki/Hendrik_Doeff. Повод — статья парижского «Монитёра» о Дуфе (конец 1853).')
add(delpher('ddd:010086151:mpeg21:a0003', 'Wij zullen ons niet inlaten met den oorsprong van den Kambanghandel', 'op Decima.'),
    lang='nl', place='Amsterdam', theme='dutch-in-japan',
    summary_ru='Как торговали на Дэдзиме: кроме казённой торговли, служащие фактории вели «камбанг» — частную торговлю, возникшую после событий 1685 года. Газета ссылается на Зибольда, жившего на Дециме, и пишет, что правительство выкупило у батавийских откупщиков право на японскую торговлю за 250 тысяч гульденов, чтобы вернуть её казённым служащим на Дециме.',
    translation_ru='Мы не будем входить в происхождение камбанговой торговли вследствие событий 1685 года на Дециме.',
    stop='nagasaki-port', stop_i=25, people=[], event='sakoku',
    why='Цитата дословно из OCR Delpher (Algemeen Handelsblad 19.02.1856). Хорошо для страницы места: на что жила фактория в год визита Гончарова.')
add(delpher('ddd:010980343:mpeg21:a0011', 'De Nederlanders hebben van den eersten december 1855 volkomen persoonlijk vrijheid', 'van Desima uitgaan'),
    lang='nl', place='Rotterdam', theme='dutch-in-japan',
    summary_ru='Полный текст соглашения Донкер Курциуса с нагасакскими губернаторами 9 ноября 1855 года. Статья первая: с 1 декабря 1855 года голландцы свободны и могут выходить с Дэдзимы без провожатых. Через два года после визита «Паллады» «тюрьма» открылась.',
    translation_ru='Нидерландцы с первого декабря 1855 года имеют полную личную свободу и, следственно, могут выходить с Десимы',
    stop='nagasaki-port', stop_i=35, people=[], event='japan-race',
    why='Цитата дословно из OCR Delpher (Rotterdamsche courant 20.02.1856, «Traktaat tusschen Nederland en Japan»). Подписи японских губернаторов даны в голландской транскрипции, их не сверяли.')
add(delpher('ddd:010245246:mpeg21:a0001', 'Een oorlogschip vervreemd', 'Japan!'),
    lang='nl', place="'s-Gravenhage", theme='dutch-in-japan',
    summary_ru='Спор в нидерландском парламенте: король подарил сёгуну военный пароход «Сумбинг» (в Японии — «Канко-мару», первый паровой военный корабль страны и учебное судно Нагасакской военно-морской школы). Оппозиция возмущена, газета защищает подарок: соседи дарят Японии щедро, и Голландия не должна отстать, если хочет сохранить свою торговлю.',
    translation_ru='Военный корабль отчуждён, подарен японскому императору!',
    image=IMG('Paddle steamer Soembing gift by King William III.jpg', 'Колёсный пароход «Сумбинг»', 'неизвестный автор', 'Public domain'),
    stop='nagasaki-port', stop_i=35, people=[], event='japan-race',
    why='Распознавание этой заметки очень грязное; в цитату взят заголовок, он дословно из OCR (cadean = cadeau, e\'zer = Keizer). «Канко-мару» — en.wikipedia.org/wiki/Japanese_barque_Kankō_Maru.')

# --- Spanish Manila, cigars ---
add(iln('sim_illustrated-london-news_1852-10-23_21_586', 'At Manilla, in the Philippine Islands, a suspension-bridge', 'pathon it.', 'Manilla'),
    title='(news paragraph)', lang='en', place='London', theme='manila-spanish',
    summary_ru='Короткая заметка ILN: в Маниле только что построен висячий мост длиной 390 футов, с двумя проезжими дорогами и тротуаром. Это Пуэнте-Колганте (1852), первый в Азии висячий мост на тросах. Гончаров через полтора года въезжал в крепость «по длинному, но довольно узкому мосту через Пассиг» (§14.51) — вероятно, другой, каменный мост Испании.',
    translation_ru='В Маниле, на Филиппинских островах, только что построен висячий мост длиной 390 футов. На нём две проезжие дороги и пешеходная дорожка.',
    stop='manila', stop_i=31, people=[], event=None,
    why='Цитата дословно из OCR («pathon» = path on). Какой мост в §14.51 — не установлено: от Бинондо к крепости вёл каменный Пуэнте-де-Эспанья, висячий мост соединял Киапо и Эрмиту (en.wikipedia.org/wiki/Puente_Colgante_(Manila)).')
add(delpher('ddd:010924371:mpeg21:a0009', 'Er zijn hier berigten ontvangen van Manilla', 'middelen van gemeenschap met Europa.'),
    lang='nl', place='Madrid', theme='manila-spanish',
    summary_ru='Из Мадрида: в Маниле сильный пожар уничтожил 745 деревянных домов; русская эскадра ушла оттуда на север; новый генерал-губернатор Павиа (маркиз Новаличес — «маркиз Новичелис» у Гончарова, §14.144) особенно заботится о сообщении с Европой.',
    translation_ru='Здесь получены известия из Манилы о том, что там свирепствовал сильный пожар, уничтоживший 745 деревянных домов. Русская эскадра ушла оттуда на север. Генерал Павиа уделяет особое внимание средствам сообщения с Европой.',
    stop='manila', stop_i=31, people=['putyatin'], event='crimean-war-diana',
    why='Цитата дословно из OCR Delpher (Leydse courant 02.06.1854, «Spanje. Madrid, 27 Mei»). Гончаров: «От нового губернатора, маркиза Новичелиса, ждут много доброго. Он затевает разные реформы» (§14.144). Пожар деревянных кварталов — та самая Манила «избушек на курьих ножках» (§14.141).')
add(delpher('ddd:010482878:mpeg21:a0015', 'bemerkt, dat aldaar', 'ieder inhoudende 500 stuks.'),
    lang='nl', place='Batavia', theme='manila-cigars',
    summary_ru='Батавийская хроника: из лавки на Базар-Писанг ночью украли сорок полуящиков манильских сигар по 500 штук — двадцать тысяч сигар, без следов взлома. Манильские сигары — ходовой товар всего Востока, как и говорил Гончарову альфорадор: «их все курят, начиная от Индии до Америки» (§14.111).',
    translation_ru='…обнаружено, что там прошлой ночью украдено сорок полуящиков манильских сигар, по 500 штук в каждом.',
    stop='manila', stop_i=31, people=[], event=None,
    why='Цитата дословно из OCR Delpher (Java-bode 03.12.1853). Мелкая заметка, но живая — показывает, как широко расходились манильские сигары.')

with open(OUT, 'w', encoding='utf-8') as f:
    for x in items: f.write(json.dumps(x, ensure_ascii=False) + '\n')
print('items', len(items))
