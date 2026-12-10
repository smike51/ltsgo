# Picked PastVu photos (by a person, from crawl/out/commons/pastvu.jsonl and targeted searches) -> local copies
# proto/map/img/pastvu/<cid>.jpg|webp and records crawl/out/city-media/pastvu.jsonl (enrich_stops.py puts them on the map).
# PastVu has no licences: captioned "из открытых источников (pastvu.com)" by the owner's decision of 10.12.2026.
# Usage: py -3 -I -X utf8 tools/pastvu_pick.py
import html, json, os, re, time, urllib.parse, urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (journey, stop index, cid, why it is here)
PICK = [
 ('goncharov-1852', 0, 2445529, 'Итальянский дворец в Кронштадте, старейшее здание города, — его Гончаров видел с рейда.'),
 ('goncharov-1852', 7, 2705644, 'Портсмут, где «Паллада» почти два месяца стояла в доке.'),
 ('goncharov-1852', 8, 2321762, 'Трафальгарская площадь около 1850 г. — Лондон, по которому Гончаров ходил осенью 1852-го.'),
 ('goncharov-1852', 8, 886164, 'Уайтхолл, один из самых ранних снимков Лондона (1839).'),
 ('goncharov-1852', 10, 1287424, 'Фуншал в 1851 г., за полтора года до стоянки фрегата.'),
 ('goncharov-1852', 10, 1298687, 'Бухта Фуншала с Санта-Катарины.'),
 ('goncharov-1852', 11, 2225229, 'Прая, площадь Альбукерке; снимок на полвека позже стоянки.'),
 ('goncharov-1852', 13, 1757734, 'Замок Доброй Надежды в Кейптауне — стоял и при Гончарове (снимок 1899 г.).'),
 ('goncharov-1852', 21, 2128331, 'Собор Святого Андрея в Сингапуре, 1860 г.'),
 ('goncharov-1852', 22, 1942430, 'Виктория (Гонконг), собор, 1860 г.'),
 ('goncharov-1852', 22, 1942420, 'Плац, ратуша и собор Виктории, 1865 г.'),
 ('goncharov-1852', 25, 508196, 'На Нагасакском рейде, 1870 г.: те же холмы, на которые смотрели с «Паллады».'),
 ('goncharov-1852', 25, 469248, 'Нагасакский рейд, 1889 г.'),
 ('goncharov-1852', 27, 700281, 'Таможня на Бунде в Шанхае, 1852 г. — за год до прихода русских судов.'),
 ('goncharov-1852', 27, 1149248, 'Храм на восточной стене Китайского города, около 1850 г.: этот город Гончаров обходил пешком.'),
 ('goncharov-1852', 27, 954808, 'Чайный домик Хусинтин в Китайском городе Шанхая, около 1850 г.'),
 ('goncharov-1852', 31, 1834748, 'Форт Сантьяго в Маниле, 1880 г.'),
 ('goncharov-1852', 31, 1833783, 'Манильский собор, 1880 г.'),
 ('goncharov-1852', 42, 1483523, 'Восточный берег Аянского полуострова, 1895 г.'),
 ('goncharov-1852', 48, 171230, 'Большая улица и Троицкий собор Якутска, 1880-е.'),
 ('goncharov-1852', 48, 171210, 'Гостиный двор Якутска, построенный в 1820–1830-х, — его Гончаров застал.'),
 ('goncharov-1852', 49, 2363472, 'Вид Олёкминска около 1900 г.'),
 ('goncharov-1852', 51, 436880, 'Киренск с высоты птичьего полёта, около 1900 г.'),
 ('goncharov-1852', 52, 305210, 'Спасская церковь и Знаменское предместье Иркутска, 1893 г.'),
 ('karamzin-1789', 0, 251074, 'Москва с колокольни Ивана Великого, 1852 г.'),
 ('karamzin-1789', 0, 684019, 'Грановитая палата и Красное крыльцо, 1855 г.'),
 ('karamzin-1789', 2, 680787, 'Дворцовая набережная Петербурга, 1853 г.'),
 ('karamzin-1789', 11, 819805, 'Старейший снимок Кёнигсберга, 1843 г. — города, где Карамзин был у Канта.'),
 ('karamzin-1789', 11, 289533, 'Кнайпхоф, Зелёные ворота и Старая биржа Кёнигсберга, около 1860 г.'),
 ('karamzin-1789', 17, 1511844, 'Данциг, Длинный мост, около 1860 г.'),
 ('karamzin-1789', 23, 673842, 'Бранденбургские ворота — их достраивали как раз летом 1789 г. (снимок около 1850 г.).'),
 ('karamzin-1789', 23, 564758, 'Унтер-ден-Линден, 1855 г.'),
 ('karamzin-1789', 26, 200580, 'Фрауэнкирхе в Дрездене, 1839 г.'),
 ('karamzin-1789', 26, 186119, 'Дрезден с мостом Августа, около 1860 г.'),
 ('karamzin-1789', 30, 1444717, 'Наумбургский собор, 1859 г.'),
 ('karamzin-1789', 37, 2312723, 'Ратуша Рёмер во Франкфурте, около 1850 г.'),
 ('karamzin-1789', 40, 1984292, 'Майнц, площадь у собора, около 1850 г.'),
 ('karamzin-1789', 44, 1313621, 'Страсбургский собор с набережной, 1854 г.'),
 ('karamzin-1789', 45, 386871, 'Рейнский мост в Базеле, 1855 г.'),
 ('karamzin-1789', 48, 1637585, 'Старая гавань Цюриха, 1858 г.'),
 ('karamzin-1789', 49, 388914, 'Рейнский водопад, 1855 г.'),
 ('karamzin-1789', 50, 388918, 'Вид Шаффхаузена, 1855 г.'),
 ('karamzin-1789', 55, 1568826, 'Арау, 1848 г.'),
 ('karamzin-1789', 56, 2456734, 'Берн со стороны собора, 1854 г.'),
 ('karamzin-1789', 57, 2456702, 'Тун на берегу озера, 1854 г.'),
 ('karamzin-1789', 68, 388368, 'Лозанна: замок и собор, 1855 г.'),
 ('karamzin-1789', 69, 388937, 'Веве, 1855 г.'),
 ('karamzin-1789', 70, 1642979, 'Кларан, место «Новой Элоизы» Руссо, около 1850 г.'),
 ('karamzin-1789', 72, 335533, 'Площадь Молар в Женеве, около 1850 г.'),
 ('karamzin-1789', 75, 402900, 'Церковь в Жанто — деревне, где жил Бонне.'),
 ('karamzin-1789', 77, 388112, 'Рынок в Нёвшателе, 1855 г.'),
 ('karamzin-1789', 81, 386877, '«Пропасть Роны» у Бельгарда, 1855 г.'),
 ('karamzin-1789', 82, 504886, 'Каменный мост в Лионе до сноса в 1843 г.'),
 ('karamzin-1789', 82, 540190, 'Собор Святого Иоанна в Лионе, 1841 г.'),
 ('karamzin-1789', 86, 407074, 'Замок Фонтенбло, около 1860 г.'),
 ('karamzin-1789', 87, 387027, 'Ратуша Парижа и мост Арколь, 1842 г.'),
 ('karamzin-1789', 87, 2466051, 'Башня Сен-Жак, 1853 г.'),
 ('karamzin-1789', 89, 531284, 'Замок Шантийи, около 1860 г.'),
 ('karamzin-1789', 93, 993422, 'Рочестерский замок, 1847 г.'),
 ('karamzin-1789', 94, 993414, 'Хорс-Гардс в Лондоне, 1847 г.'),
 ('karamzin-1789', 95, 2338803, 'Виндзорский замок, 1851 г.'),
 ('karamzin-1789', 97, 929245, 'Королевская площадь (Конгенс-Нюторв) в Копенгагене, 1840 г.'),
]
BOOK = {'goncharov-1852': 'goncharov-pallada', 'karamzin-1789': 'karamzin-letters'}
UA = {'User-Agent': 'ltsgo-kb/0.1'}
img = os.path.join(root, 'proto', 'map', 'img', 'pastvu'); os.makedirs(img, exist_ok=True)
stops = {jk: json.load(open(os.path.join(root, 'proto', 'map', 'data', jk + '.json'), encoding='utf-8'))['stops'] for jk in BOOK}
clean = lambda s: html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()
out = []
for jk, i, cid, why in PICK:
    q = urllib.parse.urlencode({'method': 'photo.giveForPage', 'params': json.dumps({'cid': cid})})
    p = json.load(urllib.request.urlopen(urllib.request.Request(f'https://pastvu.com/api2?{q}', headers=UA), timeout=60))['result']['photo']
    have = [e for e in ('jpg', 'webp') if os.path.exists(os.path.join(img, f'{cid}.{e}'))]
    if have: ext = have[0]
    else:
        data = urllib.request.urlopen(urllib.request.Request('https://pastvu.com/_p/d/' + p['file'], headers=UA), timeout=90).read()
        ext = 'jpg' if data[:2] == b'\xff\xd8' else 'webp' if data[8:12] == b'WEBP' else None
        if not ext:
            print('not an image', cid); continue
        open(os.path.join(img, f'{cid}.{ext}'), 'wb').write(data)
    s = stops[jk][i]
    y = p.get('y') or str(p.get('year'))
    src = clean(p.get('source'))
    out.append({'book': BOOK[jk], 'place': s['name'], 'place_wikidata': s.get('wikidata'), 'kind': 'photo', 'era': 'then',
                'title': f"{clean(p.get('title')).rstrip('. ')}, {y}", 'author': clean(p.get('author')) or 'автор не указан',
                'year': p.get('year'), 'institution': 'pastvu.com', 'page_url': f'https://pastvu.com/p/{cid}',
                'file_url': f'img/pastvu/{cid}.{ext}', 'licence': 'из открытых источников (pastvu.com)', 'notes': why,
                'provenance': f"загружено на pastvu.com участником {p.get('user', {}).get('login', '?')}; источник по PastVu: {src or 'не указан'}; "
                              'лицензия не указана; публикуется с подписью «из открытых источников» по решению владельца проекта 10.12.2026'})
    print(jk, i, s['name'], cid, y)
    time.sleep(1.2)
with open(os.path.join(root, 'crawl', 'out', 'city-media', 'pastvu.jsonl'), 'w', encoding='utf-8', newline='\n') as fh:
    for r in out: fh.write(json.dumps(r, ensure_ascii=False) + '\n')
print('picked', len(out))
