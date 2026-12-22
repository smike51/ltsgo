"""People of Clavijo's book: profiles (crawl/out/profiles, book clavijo-samarkand) -> kb/staging/_shared/entities.jsonl, with the Wikidata
item and the portrait of each.

  py -3 -I -X utf8 tools/clavijo_people.py

NAMES: the short name on the map. The Wikidata item is the one of the Wikipedia article the profile names (wiki_best), cached in
kb/staging/clavijo-samarkand/people-wikidata.json. Portraits were picked by eye: kb/staging/clavijo-samarkand/portraits.json
({key: {url, title, author, year, license}}). Run after tools/clavijo_staging.py, before tools/build_people.py and build_proto_data.py.
"""
import glob, json, os, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = "clavijo-samarkand"
ST = os.path.join(ROOT, "kb", "staging")
UA = {"User-Agent": "ltsgo-kb/0.1"}
NAMES = {
    "abu-bakr-mirza": "Абу-Бакр-мирза", "ahmad-jalayir": "Ахмед Джалаир", "alexios-iv-trebizond": "Алексей IV Комнин", "alfonso-paez": "Альфонсо Паэс",
    "bayezid": "Баязид I", "benedict-xiii": "Бенедикт XIII", "boucicaut": "Маршал Бусико", "edigu": "Едигей", "egypt-envoy": "Посол египетского султана",
    "enrique-iii": "Энрике III", "francesco-gattilusio": "Франческо II Гаттилузио", "george-vii": "Георгий VII", "gomez-de-salazar": "Гомес де Салазар",
    "hajji-muhammad": "Хаджи Мухаммед", "hilario-doria": "Иларио Дориа", "isfendiyar": "Исфендияр-бей", "jahan-shah": "Джаханшах", "john-vii": "Иоанн VII Палеолог",
    "khalil-sultan": "Халиль-Султан", "khanzada": "Ханзаде", "ladislaus-naples": "Ладислав Неаполитанский", "leo-kabazites": "Леон Кабасика",
    "manuel-ii": "Мануил II Палеолог", "manuel-iii-trebizond": "Мануил III Комнин", "miran-shah": "Миран-шах", "muhammad-sultan": "Мухаммад-Султан",
    "mutahharten": "Мутаххартен", "naillac": "Филибер де Найяк", "nur-ad-din-maku": "Нур-ад-дин из Маку", "omar-mirza": "Омар-мирза", "pir-muhammad": "Пир-Мухаммад",
    "qara-osman": "Кара Юлук Осман", "ruy-clavijo": "Руи Гонсалес де Клавихо", "saray-mulk": "Сарай-мульк ханым", "shah-malik": "Шах-Малик", "shah-rukh": "Шахрух",
    "sulayman-mirza": "Сулейман-мирза", "suleyman-celebi": "Сулейман Челеби", "timur": "Тимур", "tokhtamysh": "Тохтамыш", "tuman-aga": "Туман-ага", "yongle": "Юнлэ"}
load = lambda p, d: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d


def save(p, x):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(x, f, ensure_ascii=False, indent=1)


P = {}
for f in glob.glob(os.path.join(ROOT, "crawl", "out", "profiles", "*.json")):
    p = json.load(open(f, encoding="utf-8"))
    if p.get("book") == BOOK:
        P[p["key"]] = (f, p)
cache_path = os.path.join(ST, BOOK, "people-wikidata.json")
wd = load(cache_path, {})
for lang in ("ru", "en"):
    t = {urllib.parse.unquote(p["wiki_best"].split("/wiki/")[1]).replace("_", " "): k for k, (_, p) in P.items()
         if k not in wd and str(p.get("wiki_best")).startswith(f"https://{lang}.")}
    if t:
        q = urllib.parse.urlencode({"action": "wbgetentities", "sites": lang + "wiki", "titles": "|".join(t), "props": "claims|sitelinks", "sitefilter": lang + "wiki", "format": "json"})
        d = json.load(urllib.request.urlopen(urllib.request.Request("https://www.wikidata.org/w/api.php?" + q, headers=UA), timeout=60))
        for qid, e in d["entities"].items():
            k = t.get(e.get("sitelinks", {}).get(lang + "wiki", {}).get("title"))
            if k:
                img = [c["mainsnak"].get("datavalue", {}).get("value") for c in e.get("claims", {}).get("P18", [])]
                wd[k] = {"wikidata": qid, "images": img}
save(cache_path, wd)
portraits = load(os.path.join(ST, BOOK, "portraits.json"), {})
ep = os.path.join(ST, "_shared", "entities.jsonl")
have = {json.loads(x)["key"]: json.loads(x) for x in open(ep, encoding="utf-8") if x.strip()}
for k, (f, p) in sorted(P.items()):
    q = wd.get(k, {}).get("wikidata")
    old = have.get(k)
    if old and (old.get("meta") or {}).get("book") != BOOK:
        raise SystemExit(f"key taken by another book: {k}")
    y = lambda x: (p.get(x) or {}).get("year")
    have[k] = {"key": k, "kind": "person", "wikidata": q, "name": {"ru": NAMES[k], "en": None}, "names_then": [], "parent_key": None, "lat": None, "lon": None,
               "geo_precision": None, "born": y("born"), "died": y("died"), "starts": None, "ends": None, "preservation": None, "status": "book_only",
               "meta": {"book": BOOK}, "created_by": "tools/clavijo_people.py"}
    new = {**p, "wikidata": q, "portrait": portraits.get(k)}
    if new != p:
        save(f, new)
with open(ep, "w", encoding="utf-8", newline="\n") as f:
    for e in sorted(have.values(), key=lambda e: (e.get("kind", ""), e["key"])):
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("people", len(P), "with Wikidata", len(wd), "with portrait", sum(k in portraits for k in P))
