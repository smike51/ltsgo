"""Candidates for pictures from categories of Wikimedia Commons (works when the text search answers "too busy").

  py -3 -I -X utf8 tools/commons_cats.py <cats.json> <out.jsonl> [subs]

cats.json: {"<theme>": ["Category name", ...]}; out.jsonl: the same lines as tools/commons_find.py ("query" = the category).
Only free files. With `subs` the subcategories of every category are printed too, to choose from.
"""
import json, re, sys, time, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "text-archive/0.1"}
FREE = re.compile(r"public domain|^pd|cc0|cc[ -]by", re.I)
TAG = re.compile(r"<[^>]+>")


def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(45)
            else:
                time.sleep(5)
        except Exception:
            time.sleep(5)
    return {}


Q = json.load(open(sys.argv[1], encoding="utf-8"))
cl = lambda m, k: " ".join(TAG.sub(" ", (m.get(k) or {}).get("value", "")).split())
with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as out:
    for theme, cats in Q.items():
        seen, n = set(), 0
        for c in cats:
            d = get({"action": "query", "generator": "categorymembers", "gcmtitle": "Category:" + c, "gcmtype": "file", "gcmlimit": 200, "prop": "imageinfo",
                     "iiprop": "url|size|extmetadata", "iiextmetadatafilter": "ImageDescription|Artist|DateTimeOriginal|LicenseShortName|ObjectName", "format": "json", "formatversion": 2})
            P = d.get("query", {}).get("pages", [])
            k = 0
            for p in P:
                ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata") or {}
                lic = cl(m, "LicenseShortName")
                if p["title"] in seen or not FREE.search(lic) or not re.search(r"\.(jpe?g|png|tiff?)$", p["title"], re.I):
                    continue
                seen.add(p["title"]); k += 1
                out.write(json.dumps({"theme": theme, "query": c, "page": "https://commons.wikimedia.org/wiki/" + p["title"].replace(" ", "_"), "file_url": ii.get("url"),
                                      "desc": cl(m, "ImageDescription")[:300], "author": cl(m, "Artist")[:120], "date": cl(m, "DateTimeOriginal")[:60], "license": lic, "cats": [], "w": ii.get("width"), "h": ii.get("height")}, ensure_ascii=False) + "\n")
            n += k
            line = f"{theme} | {c}: {k} of {len(P)}"
            if "subs" in sys.argv:
                s = get({"action": "query", "list": "categorymembers", "cmtitle": "Category:" + c, "cmtype": "subcat", "cmlimit": 60, "format": "json", "formatversion": 2})
                line += " > " + "; ".join(x["title"][9:] for x in s.get("query", {}).get("categorymembers", []))
            print(line, flush=True)
            time.sleep(1)
