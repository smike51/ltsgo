"""Write the picked Oberland photos: scene themes (events of the walk) and stop media. Usage: py -3 -I -X utf8 tools/pick_place_photos.py crawl/out/commons/oberland.jsonl proto/map/data/karamzin-1789.json .
Candidates: tools/commons_find.py crawl/queries-oberland.json crawl/out/commons/oberland.jsonl 12. Picked by hand (numbers below).
"""
import json, sys, re, urllib.parse
C = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
C2 = [json.loads(l) for l in open(sys.argv[1].replace("oberland.jsonl", "oberland2.jsonl"), encoding="utf-8")]  # second search: numbers 1000+
C = dict(enumerate(C)) | {1000 + i: r for i, r in enumerate(C2)}
J = json.load(open(sys.argv[2], encoding="utf-8"))
ROOT = sys.argv[3]
st = {s["key"]: s for s in J["stops"]}

# number of candidate -> Russian caption
CAP = {
    2: "Водопад Штауббах в долине Лаутербруннен, фотохром 1890-х",
    7: "Штауббах и Юнгфрау у Лаутербруннена, фото 1896",
    9: "Водопад Штауббах сегодня",
    23: "Долина Лаутербруннен, фотохром 1890-х",
    31: "Долина Лаутербруннен, Юнгфрау и Белая Лючина, фотохром 1890-х",
    33: "Дно долины Лаутербруннен сегодня",
    96: "Дорога на Гриндельвальд от Цвейлючинена, фотохром 1890-х",
    59: "Венгернальп, Мёнх и Эйгер, фотохром 1890-х",
    62: "Венгернальп и Юнгфрау, фотохром 1890-х",
    65: "Юнгфрау и Зильберхорн с Венгернальпа сегодня",
    41: "Вид с Венгернальпа на юго-запад: Гиммельвальд, Мюррен, Гшпальтенхорн, 2003",
    101: "Нижний Гриндельвальдский ледник, фото Адольфа Брауна, около 1865",
    87: "Верхний Гриндельвальдский ледник, фотохром 1890-х",
    92: "Гриндельвальд и Веттерхорн, фотохром 1890-х",
    122: "Гриндельвальд с горы Фирст сегодня",
    105: "Лавина с Веттерхорна над Гриндельвальдом, 2007",
    111: "Веттерхорн, Шрекхорн и Верхний Гриндельвальдский ледник, 2007",
    127: "Интерлакен (рядом Унтерзеен) и Юнгфрау, фотохром 1890-х",
    135: "Крытый мост через Аре в Унтерзеене, 2022",
    1000: "Ледник и ущелье Розенлауи, фотохром 1890-х",
    1006: "Ледник Розенлауи сегодня",
    1028: "Мейринген и долина Хасли, фотохром 1890-х",
    1022: "Мейринген, общий вид, фотохром 1890-х",
    1044: "Бриенцское озеро, фотохром 1890-х",
    1048: "Изельтвальд на Бриенцском озере, фотохром 1890-х",
    1056: "Обер-Рид и Бриенц на Бриенцском озере, 2007",
    1064: "Тун, общий вид, фотохром 1890-х",
    1066: "Оберхофен на Тунском озере, фотохром 1890-х",
}
# scene themes: id, title, stems, picks, bbox [w, s, e, n] of the stop the leg ends at
THEMES = [
    ("oberland-staubbach", "Штауббах", ["штаубб?ах"], [2, 7, 9], [7.85, 46.55, 7.95, 46.65]),
    ("oberland-lauterbrunnen", "Долина Лаутербруннен", ["лаутербрунн", "литтин", "уншпунн"], [23, 31, 96, 33], [7.85, 46.55, 7.95, 46.65]),
    ("oberland-wengernalp", "Венгернальп", ["венгенальп", "венгернальп", "юнгфер", "эйгер", "в гору", "вершин"], [59, 62, 65, 41], [7.9, 46.55, 7.98, 46.6]),
    ("oberland-grindelwald", "Гриндельвальд и его ледники", ["гриндельвальд", "ледник", "льду", "льдом"], [101, 87, 92, 122], [7.98, 46.6, 8.08, 46.65]),
    ("oberland-scheidegg", "Большой Шейдег и Веттерхорн", ["шейдек", "веттергорн", "лавин"], [105, 111], [8.05, 46.63, 8.15, 46.68]),
    ("oberland-rosenlaui", "Ледник Розенлауи", ["розенлав"], [1000, 1006], [8.15, 46.7, 8.25, 46.76]),
    ("oberland-hasli", "Долина Хасли и Мейринген", ["гасли", "мейринген", "три версты"], [1028, 1022], [8.15, 46.7, 8.25, 46.76]),
    ("oberland-brienz", "Бриенцское озеро", ["бриенц", "трахт"], [1044, 1048, 1056], [7.6, 46.72, 7.7, 46.8]),
    ("oberland-thun", "Тунское озеро", ["тунск", "волнени"], [1066, 1064], [7.6, 46.72, 7.7, 46.8]),
    ("oberland-unterseen", "Унтерзеен и Тунское озеро", ["унтерзеен", "тунск", "долиною между лугов"], [127, 135], [7.8, 46.66, 7.9, 46.72]),
]


def year(r):
    m = re.search(r"(1[789]\d\d|20\d\d)", r.get("date") or "")
    return m.group(1) if m else None


def who(r):
    a = r.get("author") or ""
    if "Photochrom" in a:
        return "Photoglob Co. / Detroit Publishing Co. (Photochrom, Library of Congress)"
    return a.split("(")[0].strip()


scenes = []
for tid, title, stems, picks, bbox in THEMES:
    ims = []
    for n in picks:
        r = C[n]
        ims.append({"page": r["page"], "title": CAP[n], "author": who(r), "year": year(r), "license": r["license"], "why": (r.get("desc") or "")[:200]})
    scenes.append({"id": tid, "title": title, "stems": stems, "images": ims, "journeys": ["karamzin-1789"], "bbox": bbox, "place": True})

# stop media: photos of the place at the stop itself
STOPMEDIA = {"lauterbrunnen": [2, 7, 23, 9], "wengernalp": [59, 62, 65], "grindelwald": [101, 92], "grosse-scheidegg": [105, 111], "meiringen": [1022, 1000]}
media = []
for key, picks in STOPMEDIA.items():
    s = st[key]
    for n in picks:
        r = C[n]
        modern = int(year(r) or 0) >= 2000
        media.append({"book": "karamzin-letters", "place": s["name"], "place_wikidata": s.get("wikidata"), "kind": "photo",
                      "era": "now" if modern else "then", "title": CAP[n], "author": who(r), "year": year(r),
                      "institution": "Wikimedia Commons", "page_url": r["page"], "file_url": r.get("file_url"), "licence": r["license"],
                      "notes": "Снимок места, через которое шёл Карамзин" + (" (сегодня)." if modern else " (на сто лет позже его прогулки).")})
with open(ROOT + "/crawl/out/place-images-oberland.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for s in scenes:
        f.write(json.dumps(s, ensure_ascii=False) + "\n")
with open(ROOT + "/crawl/out/city-media/photos-oberland.jsonl", "w", encoding="utf-8", newline="\n") as f:
    for m in media:
        f.write(json.dumps(m, ensure_ascii=False) + "\n")
print(len(scenes), "themes", len(media), "stop photos", {k: st[k].get("wikidata") for k in STOPMEDIA})
