"""Picked pictures of things of the time for the events of the way: storm at sea, cabins of sailing ships,
ship and fortress guns, muskets, soldiers' uniforms -> crawl/out/theme-images-things.jsonl (read by build_glossary.py).

  py -3 -I -X utf8 tools/pick_things.py

Picks: crawl/out/commons/things-picks.json {"<theme>": [["c<n>|m<n>|d<n>", "caption"], ...]} with the numbering of
tools/things_review.py (chosen by eye on contact sheets of tools/things_sheets.py and by description: a proposal for the editor).
Every theme has `nogroup` (it never merges passages into one event) and, where the period matters, `journeys`.
"""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script folder out of the path
from things_review import SETS

B = "(^|[^а-яё])"
T = {  # theme: (title, stems, journeys)
    "storm-photo": ("Парусник в шторм", ["ураган", "шторм", "бур[яюеиь]", "тайфун", "вал за валом", "волн\\w* (залива|хлеста|вкатыва|ударя|бил)", "качк"], None),
    # B = start of a word: «кают» stands inside «отвлекают», «пушк» inside «опушка»
    "cabin-museum": ("Каюта парусного корабля", [B + "кают"], None),
    "guns-ship": ("Корабельные пушки", [B + "пушк", "пушеч", "орудий", "орудия", "каронад", "батаре"], ["goncharov-1852"]),
    "guns-fort": ("Пушки XVIII века", [B + "пушк", "пушеч", "орудий", "орудия", "батаре", "канонад"], ["karamzin-1789"]),
    "muskets-1789": ("Ружья XVIII века", ["ружь", "ружей", "мушкет", "фузе"], ["karamzin-1789"]),
    "muskets-1850": ("Ружья середины XIX века", ["ружь", "ружей", "мушкет", "штуцер", "фитильн"], ["goncharov-1852"]),
    "soldiers-1789": ("Солдаты и форма 1789 года", ["солдат", "гренадер", "гвардейц", "гвардии", "мундир", "часов(ой|ые|ых|ого)", "караул", "гарнизон"], ["karamzin-1789"]),
    "soldiers-1850": ("Самураи, солдаты и стража 1850-х", ["солдат", "мундир", "часов(ой|ые|ых|ого)", "караул", "гарнизон", "стража", "самура", "казак"], ["goncharov-1852"]),
}

picks = json.load(open("crawl/out/commons/things-picks.json", encoding="utf-8"))
with open("crawl/out/theme-images-things.jsonl", "w", encoding="utf-8") as f:
    for theme, (title, stems, journeys) in T.items():
        ims = []
        for ref, cap in picks.get(theme, []):
            L = SETS[ref[0]]
            n = int(ref[1:])
            if not 1 <= n <= len(L):  # a candidate found for another theme may serve this one (a gun deck among the cabins)
                print("bad pick", theme, ref); continue
            r = L[n - 1]
            ims.append({"page": r["page"], "src": r.get("file_url"), "title": cap, "author": html.unescape(r.get("author") or ""),
                        "year": (re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", r.get("date") or "") or [""])[0], "license": r.get("license"), "source": r.get("source") or "Wikimedia Commons"})
        if ims:
            rec = {"id": theme, "title": title, "stems": stems, "nogroup": True, "images": ims}
            if journeys:
                rec["journeys"] = journeys
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(theme, len(ims))
