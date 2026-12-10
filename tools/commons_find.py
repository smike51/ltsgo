"""Candidates for pictures from Wikimedia Commons: one search request per query, licence and author from the file page.

  py -3 -I -X utf8 tools/commons_find.py <queries.json> <out.jsonl> [per_query]

queries.json: {"<theme id>": ["search words", ...], ...}
out.jsonl:    one line per candidate {"theme", "query", "page", "file_url", "desc", "author", "date", "license", "cats", "w", "h"}
Only free files are kept (public domain, CC0, CC BY, CC BY-SA). The list is a proposal: a human or the next step picks from it.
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


def clean(v, n=220):
    return " ".join(TAG.sub(" ", (v or {}).get("value", "") if isinstance(v, dict) else (v or "")).split())[:n]


def main():
    qs = json.load(open(sys.argv[1], encoding="utf-8"))
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    seen = set()
    try:
        for l in open(sys.argv[2], encoding="utf-8"):
            r = json.loads(l); seen.add((r["theme"], r["query"]))
    except FileNotFoundError:
        pass
    out = open(sys.argv[2], "a", encoding="utf-8", newline="\n")
    for theme, queries in qs.items():
        for q in queries:
            if (theme, q) in seen:
                continue
            d = get({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": per * 2,
                     "gsrsearch": q + " filetype:bitmap", "prop": "imageinfo", "iiprop": "extmetadata|url|size|mime"})
            pages = sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
            n = 0
            for p in pages:
                ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata") or {}
                lic = clean(m.get("LicenseShortName"), 60)
                if not FREE.search(lic) or (ii.get("width") or 0) < 500 or ii.get("mime") not in ("image/jpeg", "image/png"):
                    continue
                out.write(json.dumps({"theme": theme, "query": q, "page": ii.get("descriptionurl"), "file_url": ii.get("url"),
                                      "desc": clean(m.get("ImageDescription")) or clean(m.get("ObjectName")), "author": clean(m.get("Artist"), 120),
                                      "date": clean(m.get("DateTimeOriginal"), 40), "license": lic, "cats": clean(m.get("Categories"), 200),
                                      "w": ii.get("width"), "h": ii.get("height")}, ensure_ascii=False) + "\n")
                n += 1
                if n >= per:
                    break
            if not n:  # remember an empty query, so that a rerun does not repeat it
                out.write(json.dumps({"theme": theme, "query": q, "page": None}, ensure_ascii=False) + "\n")
            out.flush()
            time.sleep(1.5)


main()
