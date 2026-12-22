"""Picked pictures of everyday things of each book's time for the events of the way: writing desks and writing things,
rooms, luggage (trunks, nécessaires, sea chests), clothes -> crawl/out/theme-images-life.jsonl (read by build_glossary.py).

  py -3 -I -X utf8 tools/pick_life.py

Candidates: crawl/queries-life*.json -> commons_find.py / museum_find.py -> crawl/out/commons/life*.jsonl, numbered by
THINGS_SET=life tools/things_review.py (c<n> Commons, m<n> museums), picked by eye on contact sheets (tools/things_sheets.py).
Picks: crawl/out/commons/life-picks.json {"<theme>": [["c<n>", "caption"], ...]}. A proposal for the editor.
"""
import html, json, os, re, sys
os.environ["THINGS_SET"] = "life"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script folder out of the path
from things_review import SETS

B = "(^|[^а-яё])"  # start of a word
WRITE = [B + "пишу", B + "писал", B + "пера" + "($|[^а-яё])", B + "перо($|[^а-яё])", "чернил", B + "бумаг", B + "журнал", B + "записк"]
T = {  # theme: (title, stems, journeys)
    "desk-1789": ("Письменный стол и бюро XVIII века", WRITE, ["karamzin-1789"]),
    "room-1789": ("Комната и кабинет конца XVIII века", [B + "комнат", B + "горниц", B + "кабинет", B + "спальн"], ["karamzin-1789"]),
    "bag-1789": ("Дорожный несессер XVIII века", [B + "чемодан", B + "сундук", B + "багаж", B + "пожитк", B + "несессер", B + "шкатулк"], ["karamzin-1789"]),
    "dress-1789": ("Мужской костюм 1780-х", [B + "кафтан", B + "фрак", B + "камзол", B + "парик", B + "шляп", B + "платье", B + "башмак", B + "наряд"], ["karamzin-1789"]),
    # without «бумаг»: in Goncharov it is mostly Japanese paper and official papers, not his own writing
    "desk-1850": ("Письменный стол и бюро 1840-х", [x for x in WRITE if "бумаг" not in x], ["goncharov-1852"]),
    "bag-1850": ("Сундук моряка и дорожный ящик", [B + "чемодан", B + "сундук", B + "багаж", B + "ящик", B + "пожитк", B + "вещи"], ["goncharov-1852"]),
    "dress-1850": ("Как одевались в 1852 году", [B + "сюртук", B + "фрак", B + "пальто", B + "шинел", B + "шляп", B + "галстук", B + "платье", B + "наряд"], ["goncharov-1852"]),
    "bag-polo": ("Купеческие сундуки XII–XIII веков", [B + "сундук", B + "ларец", B + "ларц", B + "товар", B + "поклаж"], ["polo-1271"]),
}

picks = json.load(open("crawl/out/commons/life-picks.json", encoding="utf-8"))
with open("crawl/out/theme-images-life.jsonl", "w", encoding="utf-8") as f:
    for theme, (title, stems, journeys) in T.items():
        ims = []
        for ref, cap in picks.get(theme, []):
            L = SETS[ref[0]]
            n = int(ref[1:])
            if not 1 <= n <= len(L):
                print("bad pick", theme, ref); continue
            r = L[n - 1]
            ims.append({"page": r["page"], "src": r.get("file_url"), "title": cap, "author": html.unescape(r.get("author") or ""),
                        "year": (re.findall(r"\b(1[0-9]\d\d|20\d\d)\b", r.get("date") or "") or [""])[0], "license": r.get("license"),
                        "source": r.get("source") or "Wikimedia Commons"})
        if ims:
            f.write(json.dumps({"id": theme, "title": title, "stems": stems, "nogroup": True, "images": ims, "journeys": journeys}, ensure_ascii=False) + "\n")
        print(theme, len(ims))
