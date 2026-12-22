# Inventory: which people and places of each book have their own page, and what is still empty on it.
# Reads only what the site reads (proto/map/data/...). Writes research/inventory-pages.md.
# Usage: py -3 -I -X utf8 tools/inventory_pages.py
import json, os
from collections import Counter

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(root, 'proto', 'map', 'data')
rd = lambda *p: json.load(open(os.path.join(D, *p), encoding='utf-8'))
ex = lambda *p: os.path.exists(os.path.join(D, *p))
filled = lambda v: bool((v.get('text') or v.get('url')) if isinstance(v, dict) else v)

PEOPLE = {k[:-5]: None for k in os.listdir(os.path.join(D, 'people')) if k.endswith('.json') and k != 'index.json'}
P_FIELDS = [('portrait', 'портрет'), ('lead', 'вводка'), ('role_text', 'роль'), ('character', 'характер'),
            ('episodes', 'эпизоды'), ('bio', 'жизнь'), ('sources', 'источники')]
L_FIELDS = [('lead', 'вводка'), ('sections', 'история'), ('why_here', 'зачем здесь'), ('famous', 'чем знаменито'),
            ('interest', 'что интересно'), ('danger', 'чем опасно'), ('today', 'сегодня')]


def person(key):
    if PEOPLE.get(key) is None and key in PEOPLE:
        PEOPLE[key] = rd('people', key + '.json')
    return PEOPLE.get(key)


aliases = {}
for k in list(PEOPLE):
    for a in (person(k).get('alias_keys') or []):
        aliases[a] = k

out = ['# Инвентаризация страниц людей и мест', '',
       'Собрано `tools/inventory_pages.py` по данным сайта (`proto/map/data`). «Нет страницы» — человек или место есть на карте,',
       'но своей страницы нет: в «Кто здесь» он открывается цитатой и Википедией. Пустые поля — чего нет на существующей странице.', '']
summary = []
for J in rd('index.json'):
    jk = J['journey']
    j = rd(jk + '.json')
    about = rd('about', jk + '.json') if ex('about', jk + '.json') else {}
    # people: everyone named at a stop, plus the crew of the title page
    seen = Counter()
    names = {}
    for s in j['stops']:
        for p in s.get('people') or []:
            k = aliases.get(p.get('key'), p.get('key'))
            if k:
                seen[k] += 1
                names.setdefault(k, p.get('name') or k)
    for g in about.get('crew') or []:
        for p in g.get('people') or []:  # [key, role] or {key, name}
            k0, nm = (p[0], p[1]) if isinstance(p, list) else (p.get('key'), p.get('name'))
            k = aliases.get(k0, k0)
            if k:
                seen.setdefault(k, 0)
                names.setdefault(k, nm or k)
    has = [k for k in seen if person(k)]
    no = [k for k in seen if not person(k)]
    gaps = []
    for k in sorted(has):
        p = person(k)
        miss = [ru for f, ru in P_FIELDS if not filled(p.get(f))]
        if miss:
            gaps.append(f'- {p.get("name") or k} (`{k}`): нет — {", ".join(miss)}')
    # places: every stop; a page for a stay is expected
    pages = set(rd('places', jk + '.json')) if ex('places', jk + '.json') else set()
    if isinstance(rd('places', jk + '.json') if pages else [], dict):
        pages = set(rd('places', jk + '.json'))
    stays = [s for s in j['stops'] if s.get('kind') == 'stay']
    st_no = [s for s in stays if s['key'] not in pages]
    wp_no = [s for s in j['stops'] if s.get('kind') != 'stay' and s['key'] not in pages]
    lgaps, nomedia, nonow, nocity = [], [], [], []
    for s in j['stops']:
        then = [m for m in s.get('media') or [] if m.get('era') != 'now']
        now = [m for m in s.get('media') or [] if m.get('era') == 'now']
        if not then:
            nomedia.append(s['name'])
        elif len(then) == 1 and s.get('kind') == 'stay':
            nomedia.append(s['name'] + ' (одна)')
        if not now:
            nonow.append(s['name'])
        if not s.get('city'):
            nocity.append(s['name'])
    for k in sorted(pages):
        if not ex('places', jk, k + '.json'):
            continue
        p = rd('places', jk, k + '.json')
        miss = [ru for f, ru in L_FIELDS if not filled(p.get(f))]
        if p.get('myth'):
            miss = [m for m in miss if m != 'чем опасно']
        if len(miss) >= 3:
            lgaps.append(f'- {k}: нет — {", ".join(miss)}')
    title = f'{J.get("title_ru")} ({J.get("author_ru")})'
    summary.append(f'| {title} | {len(has)} из {len(seen)} | {len(stays) - len(st_no)} из {len(stays)} | {len(j["stops"]) - len(nomedia)} из {len(j["stops"])} | {len(j["stops"]) - len(nonow)} из {len(j["stops"])} |')
    out += [f'## {title}', '',
            f'**Люди:** страниц {len(has)} из {len(seen)} названных на стоянках и в команде.', '']
    if no:
        out += ['Без страницы (сколько стоянок называют):', '',
                ', '.join(f'{names[k]} ({seen[k]})' for k in sorted(no, key=lambda k: -seen[k])), '']
    if gaps:
        out += ['Страницы с пустыми полями:', ''] + gaps + ['']
    out += [f'**Места:** страниц у {len(stays) - len(st_no)} из {len(stays)} городов (stay); у промежуточных точек — {len(j["stops"]) - len(stays) - len(wp_no)} из {len(j["stops"]) - len(stays)}.', '']
    if st_no:
        out += ['Города без страницы: ' + ', '.join(s['name'] for s in st_no), '']
    if lgaps:
        out += ['Страницы мест, где пусто 3 и больше разделов:', ''] + lgaps + ['']
    if nomedia:
        out += ['Нет картинок того времени (или одна у города): ' + ', '.join(nomedia), '']
    if nonow:
        out += ['Нет снимков сегодня: ' + ', '.join(nonow), '']
    if nocity:
        out += ['Нет карточки «Место в … году»: ' + ', '.join(nocity), '']

out[5:5] = ['| Книга | Люди со страницей | Города со страницей | Стоянки с картинками эпохи | Стоянки со снимком сегодня |',
            '|---|---|---|---|---|'] + summary + ['']
p = os.path.join(root, 'research', 'inventory-pages.md')
open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print('\n'.join(summary))
