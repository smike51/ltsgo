# Today's name of every stop and the country it lies in, from Wikidata (label ru, country P17 without an end date,
# Russian Wikipedia article). For the Odyssey the place of a stop is its first identification (versions[0] of the
# place page), shown as «вероятно».
#   -> kb/staging/_shared/modern-names.json {qid: {name, country: [..], wiki}}, {"odyssey": {stop key: qid}}
# enrich_stops.py puts it into stop.modern. Usage: py -3 -I -X utf8 tools/modern_names.py
import json, os, time, urllib.parse, urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(root, 'kb', 'staging', '_shared', 'modern-names.json')
API = 'https://www.wikidata.org/w/api.php'
UA = {'User-Agent': 'ltsgo-kb/0.1 (literary travel guide)'}
D = os.path.join(root, 'proto', 'map', 'data')


def get(params):
    url = API + '?' + urllib.parse.urlencode({**params, 'format': 'json'})
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(60 if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    return {}


def entities(ids, props):
    res = {}
    ids = list(ids)
    for i in range(0, len(ids), 50):
        d = get({'action': 'wbgetentities', 'ids': '|'.join(ids[i:i + 50]), 'props': props, 'languages': 'ru|en'})
        res.update(d.get('entities') or {})
        time.sleep(1)
    return res


def label(e):
    lb = e.get('labels') or {}
    return (lb.get('ru') or lb.get('en') or {}).get('value')


qids = set()
for J in json.load(open(os.path.join(D, 'index.json'), encoding='utf-8')):
    j = json.load(open(os.path.join(D, J['journey'] + '.json'), encoding='utf-8'))
    for s in j['stops']:
        if s.get('wikidata'):
            qids.add(s['wikidata'])

# the Odyssey: no Wikidata key at a stop; today's place = the first identification in the stop note (proto/map/data/homer-odyssey.json)
ODY = {
    'troy': ('холм Гиссарлык', 'Турция'), 'ismaros': ('Марония, Фракия', 'Греция'), 'lotophagi': ('остров Джерба', 'Тунис'),
    'cyclopes': ('Ачи-Трецца у Этны, Сицилия', 'Италия'), 'aeolia': ('остров Липари', 'Италия'),
    'ithaca-coast': ('море у Итаки', 'Греция'), 'laestrygonians': ('Леонтини, Сицилия', 'Италия'),
    'aeaea': ('мыс Монте-Чирчео, Лацио', 'Италия'), 'hades': ('Авернское озеро, Кампания', 'Италия'),
    'sirens': ('острова Ли-Галли у Позитано', 'Италия'), 'scylla-charybdis': ('Мессинский пролив', 'Италия'),
    'thrinacia': ('восточный берег Сицилии', 'Италия'), 'ogygia': ('остров Гоцо', 'Мальта'),
    'scheria': ('остров Корфу (Керкира)', 'Греция'), 'ithaca-phorcys': ('бухта Дексия у Вати, Итака', 'Греция'),
    'eumaeus': ('плато Марафия, Итака', 'Греция'), 'ithaca-palace': ('Ставрос, север Итаки', 'Греция'),
}
# other books, by stop key: the book's name is old (Кафа, Хаджи-Тархан) or the place is a guess (approx -> «вероятно»)
HAND = {'nikitin-1468': {
    'astrakhan': ('Астрахань (городище Шареный бугор)', 'Россия', False), 'sarai': ('Селитренное городище, Астраханская область', 'Россия', True),
    'buzan': ('река Бузан у Красного Яра', 'Россия', True), 'volga-mouth': ('дельта Волги', 'Россия', True),
    'shamakhi': ('Шемаха', 'Азербайджан', True), 'chapakur': ('побережье Мазандерана', 'Иран', True),
    'damavand': ('Демавенд', 'Иран', False), 'tarom': ('Хаджиабад, Хормозган', 'Иран', True),
    'bandar-abbas': ('Бендер-Аббас', 'Иран', False), 'hormuz': ('остров Ормуз', 'Иран', False),
    'khambhat': ('Кхамбхат, Гуджарат', 'Индия', False), 'pali': ('Пали, Махараштра', 'Индия', True),
    'srisailam': ('Шрисайлам', 'Индия', True), 'kalaburagi': ('Калабураги (Гулбарга)', 'Индия', False),
    'kollur': ('Коллур на Кришне', 'Индия', True), 'dabhol': ('Дабхол', 'Индия', False),
    'ethiopia': ('берег Сомали', 'Сомали', True), 'abarkuh': ('Аберкух', 'Иран', True),
    'trabzon': ('Трабзон', 'Турция', False), 'platana': ('Акчаабат', 'Турция', False),
    'kaffa': ('Феодосия', 'Украина, Россия', False), 'plyos': ('Плёс', 'Россия', False),
}, 'clavijo-1403': {
    'carpi': ('Керпе', 'Турция', True),
    'platana': ('Акчаабат', 'Турция', False),
    'delibaba': ('Делибаба, провинция Эрзурум', 'Турция', True),
    'surmari': ('берег Аракса у Тузлуджи', 'Турция', True),
    'soltaniyeh': ('Солтание', 'Иран', False),
    'lar-valley': ('долина Лар у Демавенда', 'Иран', True),
    'talicia': ('окрестности Самарканда', 'Узбекистан', True),
    'dilkusha': ('восточнее Самарканда', 'Узбекистан', True),
    'kanigil': ('Канигиль под Самаркандом', 'Узбекистан', True),
    'karabakh': ('Бейлаганский район', 'Азербайджан', True),
    'sarakhs': ('Серахс на реке Теджен', 'Иран, Туркменистан', True),
    'murghab': ('река Мургаб у Йолотена', 'Туркменистан', True),
}}
E = entities(qids, 'labels|claims|sitelinks')
countries = set()
for e in E.values():
    for c in (e.get('claims') or {}).get('P17', []):
        if c.get('rank') != 'deprecated' and 'P582' not in (c.get('qualifiers') or {}):
            v = c['mainsnak'].get('datavalue', {}).get('value', {}).get('id')
            if v:
                countries.add(v)
C = {k: label(v) for k, v in entities(countries, 'labels').items()}
out = {}
for q, e in E.items():
    cs = []
    claims = [c for c in (e.get('claims') or {}).get('P17', []) if c.get('rank') != 'deprecated' and 'P582' not in (c.get('qualifiers') or {})]
    if any(c.get('rank') == 'preferred' for c in claims):
        claims = [c for c in claims if c.get('rank') == 'preferred']
    for c in claims:
        v = c['mainsnak'].get('datavalue', {}).get('value', {}).get('id')
        if v and C.get(v) and C[v] not in cs:
            cs.append(C[v])
    sl = (e.get('sitelinks') or {}).get('ruwiki')
    out[q] = {'name': label(e), 'country': cs, 'wiki': 'https://ru.wikipedia.org/wiki/' + sl['title'].replace(' ', '_') if sl else None}
json.dump({'places': out, 'odyssey': {k: {'name': n, 'country': [c], 'approx': True} for k, (n, c) in ODY.items()},
           'hand': {j: {k: {'name': n, 'country': c.split(', '), 'approx': a, 'hand': True} for k, (n, c, a) in v.items()} for j, v in HAND.items()}}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(len(out), 'places,', len(ODY), 'odyssey stops,', sum(1 for v in out.values() if not v['country']), 'without a country')
