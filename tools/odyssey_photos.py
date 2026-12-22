"""Photos of today for the Odyssey: the stops (crawl/out/city-media/odyssey-now.jsonl) and the islands passed ("images" in places.hand.json).
Chosen by eye from contact sheets; author and licence come from Commons in one request. Usage: py -3 -I -X utf8 tools/odyssey_photos.py [thumbs dir]
"""
import json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ST = os.path.join(ROOT, "kb", "staging", "homer-odyssey")
STOPS = {  # key: [(file, title)]
    "troy": [("Walls of Troy (2).jpg", "Стены Трои"), ("Hisarlık (Troy).jpg", "Холм Гиссарлык, раскопки"), ("Troy Museum 9913.jpg", "Музей Трои")],
    "ismaros": [("20091122 Marwneia Rhodope Greece 2.jpg", "Марония под горой Исмарос"), ("20100913 Ancient Theater Marwneia Rhodope Greece panoramic 3.jpg", "Античный театр Маронии"), ("Maronia harbour.jpg", "Гавань Маронии")],
    "lotophagi": [("Jerba Agim.jpg", "Аджим, Джерба"), ("Ajim-Anchorhead-rapidtravelchai.jpg", "Берег Джербы у Аджима"), ("Ziziphus lotus 20200928 191923.jpg", "Ююба Ziziphus lotus — возможный «лотос»")],
    "cyclopes": [("Faraglioni di Aci Trezza.jpg", "Скалы циклопов на рассвете, Ачи-Трецца"), ("Cyclopean Isles 060413.JPG", "Острова циклопов"), ("Basalti colonnari di Aci Trezza.jpg", "Базальтовые столбы Ачи-Треццы")],
    "aeolia": [("Aeolian Islands (25).jpg", "Липари, гавань Марина-Корта"), ("C2.15 Lipari Stadt, Akropolis.jpg", "Акрополь Липари с моря"), ("01-01-LIPARI002.jpg", "Крепость Липари")],
    "ithaca-coast": [("North ithaca.jpg", "Северная Итака"), ("20140411 ithaki131.JPG", "Памятник Одиссею на Итаке")],
    "laestrygonians": [("Lentini Leontinoi Ausgrabungen.jpg", "Раскопки Леонтин"), ("Ingresso sud di Leontinoi.JPG", "Южные ворота Леонтин"), ("Veduta di Lentini 02.jpg", "Лентини сегодня")],
    "aeaea": [("Terracina-vista01.jpg", "Гора Чирчео, вид от Террачины"), ("Monte Circeo panorama da Sperlonga.JPG", "Чирчео от Сперлонги: гора похожа на остров"), ("Scorcio circeo.JPG", "Берег Чирчео")],
    "hades": [("Lago d'Averno 1.jpg", "Авернское озеро"), ("Cumae Cave of the Sibyl AvL.JPG", "«Пещера Сивиллы» в Кумах"), ("Cumae acropolis wall AvL.JPG", "Акрополь Кум")],
    "sirens": [("Isolotti de Li Galli (Costiera Sorrentina).jpg", "Острова Ли-Галли"), ("Alba su Li Galli.jpg", "Рассвет над Ли-Галли")],
    "scylla-charybdis": [("Scilla (RC) - la chjanalèa e il castello.jpg", "Шилла: Кьяналеа и замок на скале"), ("Strait of Messina 21-1-2016.jpg", "Мессинский пролив")],
    "thrinacia": [("Aerial image of the coast of Taormina (view from the southeast).jpg", "Берег Таормины с воздуха"), ("Walls at Naxos, Sicily (71735239).jpg", "Стены древнего Наксоса"), ("Naxos archeological park 5-2-23.jpg", "Археологический парк Наксоса")],
    "ogygia": [("Calypso Cave, Gozo, Malta (8272543788).jpg", "Скалы над пещерой Калипсо, Гоцо"), ("Ggantija Temple on Gozo.jpg", "Храм Джгантия"), ("Mgarr Ix-Xini large.jpg", "Мджарр-иш-Шини, Гоцо")],
    "scheria": [("Angelokastro (Corfu).jpg", "Крепость Ангелокастро на западе Корфу"), ("Pontikonisi.jpg", "Понтикониси и монастырь Влахерна"), ("Corfu Achilleion R05.jpg", "Дворец Ахиллион")],
    "ithaca-phorcys": [("20140411 ithaki094.JPG", "Набережная Вати"), ("Odysseus -01.jpg", "Древняя монета Итаки с головой Одиссея")],
    "eumaeus": [("Olivetree 1500yrs.jpg", "Старая маслина на Итаке")],
    "ithaca-palace": [("Palais d'Ulysse Ithaque.JPG", "Раскопки, которые называют дворцом Одиссея")],
}
PASSES = {
    "Тенедос": ("Bozcaada - ISS027.JPG", "Бозджаада из космоса"), "Имброс": ("Gökçeada Manzarası.jpg", "Гёкчеада"), "Самофракия": ("View Chora Castle Samothraki.jpg", "Хора, Самофракия"),
    "Лемнос": ("MirinaLimnosGreece.jpg", "Мирина, Лемнос"), "Скирос": ("Skyros-chora.JPG", "Хора Скироса"), "Мыс Сунион": ("Cape Sounion AC.JPG", "Мыс Сунион"),
    "Крит": ("Island of Crete, Greece.JPG", "Крит из космоса"), "Мальта": ("Mellieha Bay beach Malta 1.jpg", "Залив Меллиха, Мальта"), "Ортигия (Сиракузы)": ("Ortigia dall'alto.jpg", "Ортиджа с воздуха"),
    "Козий остров (Лачеа)": ("Islas Cíclope, Aci Trezza, Sicilia, Italia, 2025-04-08, DD 10.jpg", "Остров Лачеа"), "Этна": ("Mt Etna and Catania1.jpg", "Этна над Катанией"),
    "Вулькано": ("Aerial image of Vulcano (view from the east).jpg", "Вулькано с воздуха"), "Стромболи": ("Aerial image of Stromboli (view from the northeast).jpg", "Стромболи с воздуха"),
    "Закинф": ("Zakintos - panorama.jpg", "Закинф"), "Кефалония (Зам)": ("Asos, Kefalonia.jpg", "Асос, Кефалония"), "Капри": ("Italie 2020 (49608950896).jpg", "Капри"),
    "Искья (Питекуссы)": ("Nestorbecher auf Ischia.jpg", "«Чаша Нестора» с Искьи"), "Понца": ("Ponza cala feola3.JPG", "Кала-Феола, Понца"), "Мыс Мизено": ("Napoli 3722.jpg", "Мыс Мизено"),
    "Байи": ("Settore di Sosandra 20.JPG", "Раскопки в Байях"), "Мыс Ликоза": ("Licosa2.JPG", "Мыс Ликоза"), "Окаменевший корабль": ("Pontikonisi Island.jpg", "Островок Понтикониси"),
    "Паксос": ("GaiosPaxiJuly192022 01.jpg", "Гаиос, Паксос"), "Левкада": ("Lefkada-2007.JPG", "Лефкада"), "Мыс Малея": ("Kaap Malea.JPG", "Мыс Малея"),
    "Кифера": ("Cythera Capital and the Castle.jpg", "Хора Киферы"),
}
info = {}
names = [f for v in STOPS.values() for f, _ in v] + [f for f, _ in PASSES.values()]
for a in range(0, len(names), 45):
    q = {"action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 330,
         "iiextmetadatafilter": "LicenseShortName|Artist|DateTimeOriginal", "redirects": 1, "titles": "|".join("File:" + n for n in names[a:a + 45])}
    r = json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php", data=urllib.parse.urlencode(q).encode(),
                                                                headers={"User-Agent": "text-archive/0.1"}), timeout=40))["query"]
    back = {x["to"]: x["from"] for x in r.get("normalized", []) + r.get("redirects", [])}
    for p in r["pages"]:
        if p.get("imageinfo"):
            i = p["imageinfo"][0]
            m = lambda k: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", i["extmetadata"].get(k, {}).get("value", ""))).strip()
            y = re.search(r"\b(1[89]\d\d|20\d\d)\b", m("DateTimeOriginal"))
            d = {"licence": m("LicenseShortName"), "author": m("Artist")[:80], "year": int(y[1]) if y else None, "page_url": i["descriptionurl"], "file_url": i["url"].split("?")[0], "thumb": i["thumburl"]}
            for t in (p["title"], back.get(p["title"], "")):
                info[t[5:]] = d
    time.sleep(1.5)
print("missing", [n for n in names if n not in info], "\nno author or licence", [n for n in names if n in info and not (info[n]["author"] and info[n]["licence"])])
ent = {s["key"]: s["ru"] for s in json.load(open(os.path.join(ST, "stops.hand.json"), encoding="utf-8"))["stops"]}
ok = lambda n: bool(n in info and info[n]["author"] and info[n]["licence"])
with open(os.path.join(ROOT, "crawl", "out", "city-media", "odyssey-now.jsonl"), "w", encoding="utf-8", newline="\n") as f:
    for k, v in STOPS.items():
        for n, t in v:
            if ok(n):
                f.write(json.dumps({"book": "homer-odyssey", "place": ent[k], "place_wikidata": None, "kind": "photo", "era": "now", "title": t, "institution": "Wikimedia Commons",
                                    **{x: y for x, y in info[n].items() if x != "thumb"}, "notes": "выбрано по снимку"}, ensure_ascii=False) + "\n")
p = os.path.join(ST, "places.hand.json")
t = open(p, encoding="utf-8").read()
im = {k: {"title": ti, **{x: info[n][x] for x in ("author", "year", "licence", "page_url", "file_url")}} for k, (n, ti) in PASSES.items() if ok(n)}
t = re.sub(r'\n"images": .*\n', lambda _: '\n"images": ' + json.dumps(im, ensure_ascii=False) + ',\n', t, count=1)
json.loads(t)
open(p, "w", encoding="utf-8", newline="\n").write(t)
print("stops", sum(ok(n) for v in STOPS.values() for n, _ in v), "passes", len(im))
if len(sys.argv) > 1:
    json.dump({"File:" + n: {"thumb": info[n]["thumb"], "mime": "image/", "lic": "x", "g": ""} for n in names if n in info}, open(os.path.join(sys.argv[1], "cand.json"), "w", encoding="utf-8"))
