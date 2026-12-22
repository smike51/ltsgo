"""Candidates for pictures from Wikimedia Commons categories (one request per 50 files, much quicker than a search per title).

  py -3 -I -X utf8 tools/commons_category.py <out.jsonl> <depth> "<Category>" ["<Category>" ...]

out.jsonl: the same fields as tools/commons_find.py ("theme" = the category). Free licences only; a file is written once.
"""
import json, re, sys, time, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "text-archive/0.1"}
FREE = re.compile(r"public domain|^pd|cc0|cc[ -]by|no restrictions", re.I)
TAG = re.compile(r"<[^>]+>")


def get(params):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + "?" + urllib.parse.urlencode(params), headers=UA), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(45 if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    print("no answer:", params.get("gcmtitle") or params.get("cmtitle"))
    return {}


def clean(v, n=260):
    return " ".join(TAG.sub(" ", (v or {}).get("value", "") or "").split())[:n]


def main():
    out, depth, cats = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    seen, todo, files = set(), [(c, 0) for c in cats], {}
    while todo:
        c, d = todo.pop(0)
        if c in seen:
            continue
        seen.add(c)
        p = {"action": "query", "format": "json", "generator": "categorymembers", "gcmtitle": "Category:" + c, "gcmtype": "file",
             "gcmlimit": 50, "prop": "imageinfo", "iiprop": "extmetadata|url|size|mime",
             "iiextmetadatafilter": "LicenseShortName|ImageDescription|ObjectName|Artist|DateTimeOriginal|Categories"}
        while True:
            r = get(p)
            for x in ((r.get("query") or {}).get("pages") or {}).values():
                ii = (x.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata") or {}
                lic = clean(m.get("LicenseShortName"), 60)
                if x["title"] in files or not FREE.search(lic) or (ii.get("width") or 0) < 500 or ii.get("mime") not in ("image/jpeg", "image/png"):
                    continue
                files[x["title"]] = {"theme": c, "page": ii.get("descriptionurl"), "file_url": ii.get("url"),
                    "desc": clean(m.get("ImageDescription")) or clean(m.get("ObjectName")), "author": clean(m.get("Artist"), 120),
                    "date": clean(m.get("DateTimeOriginal"), 40), "license": lic, "cats": clean(m.get("Categories"), 300),
                    "w": ii.get("width"), "h": ii.get("height")}
            time.sleep(.7)
            if "continue" not in r:
                break
            p.update(r["continue"])
        print(f"{len(files):5d}  {c}", flush=True)
        if d < depth:
            r = get({"action": "query", "format": "json", "list": "categorymembers", "cmtitle": "Category:" + c, "cmtype": "subcat", "cmlimit": 100})
            todo += [(x["title"][9:], d + 1) for x in (r.get("query") or {}).get("categorymembers", [])]
            time.sleep(.7)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for v in files.values():
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    print(len(files), "files from", len(seen), "categories")


main()
