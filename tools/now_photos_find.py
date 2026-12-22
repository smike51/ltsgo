"""Candidates for photos of the stops as they look today, from Wikimedia Commons.

  py -3 -I -X utf8 tools/now_photos_find.py <out.jsonl> [journey ...]

For every stop with a Wikidata key (each key once): the item's own image (P18), its Wikivoyage banner (P948),
the files of its Commons category (P373) and, when those are few, a text search by the stop's name.
Only free files (PD, CC0, CC BY, CC BY-SA), bitmaps at least 1000 px wide, taken in 1990 or later (or undated).
out.jsonl: one line per candidate {"journey", "key", "name", "wikidata", "src": p18|banner|cat|search, "page", "file_url",
"desc", "author", "date", "license", "cats", "w", "h"}. A proposal: the pick is made by hand or by an agent.
"""
import json, re, sys, time, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
WD = "https://www.wikidata.org/wiki/Special:EntityData/{}.json"
UA = {"User-Agent": "ltsgo-kb/0.1 (literary travel guide; contact via project)"}
FREE = re.compile(r"public domain|^pd|cc0|cc[ -]by", re.I)
TAG = re.compile(r"<[^>]+>")
BAD = re.compile(r"map|karte|carte|plan |locator|flag|coat of arms|wappen|seal|logo|diagram|\.svg|\.pdf|\.tif", re.I)


def get(url):
    for _ in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                time.sleep(1.5)
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(45 if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    return {}


def api(**p):
    p.update(format="json")
    return get(API + "?" + urllib.parse.urlencode(p))


def clean(v, n=240):
    v = v.get("value", "") if isinstance(v, dict) else (v or "")
    return " ".join(TAG.sub(" ", str(v)).split())[:n]


def info(titles):
    out = {}
    for i in range(0, len(titles), 40):
        d = api(action="query", prop="imageinfo|categories", iiprop="url|size|extmetadata", cllimit="max", clshow="!hidden",
                titles="|".join(titles[i:i + 40]))
        for p in (d.get("query", {}).get("pages", {}) or {}).values():
            ii = (p.get("imageinfo") or [{}])[0]
            m = ii.get("extmetadata", {})
            lic = clean(m.get("LicenseShortName"))
            date = clean(m.get("DateTimeOriginal"), 40)
            y = re.search(r"(1[89]\d\d|20\d\d)", date)
            if not ii.get("url") or not FREE.search(lic) or BAD.search(p["title"]) or ii.get("width", 0) < 1000:
                continue
            if y and int(y.group(1)) < 1990:
                continue
            out[p["title"]] = {"page": ii.get("descriptionurl"), "file_url": ii["url"], "desc": clean(m.get("ImageDescription")),
                               "author": clean(m.get("Artist"), 120), "date": date, "license": lic,
                               "cats": [c["title"][9:] for c in p.get("categories", [])][:8], "w": ii.get("width"), "h": ii.get("height")}
    return out


def main():
    out_path = sys.argv[1]
    journeys = sys.argv[2:] or ["goncharov-1852", "karamzin-1789"]
    seen, n = set(), 0
    with open(out_path, "w", encoding="utf-8") as f:
        for j in journeys:
            for s in json.load(open(f"proto/map/data/{j}.json", encoding="utf-8"))["stops"]:
                q = s.get("wikidata")
                if not q or q in seen:
                    continue
                seen.add(q)
                ent = get(WD.format(q)).get("entities", {}).get(q, {})
                cl = ent.get("claims", {})
                val = lambda p: [c["mainsnak"].get("datavalue", {}).get("value") for c in cl.get(p, []) if c["mainsnak"].get("datavalue")]
                titles = {}
                for p, src in (("P18", "p18"), ("P948", "banner")):
                    for v in val(p):
                        titles["File:" + v] = src
                for cat in val("P373")[:1]:
                    d = api(action="query", list="categorymembers", cmtitle="Category:" + cat, cmtype="file", cmlimit=60)
                    for m in d.get("query", {}).get("categorymembers", []):
                        titles.setdefault(m["title"], "cat")
                if len(titles) < 8:
                    name = (ent.get("labels", {}).get("en") or {}).get("value") or s.get("name_en") or s["name"]
                    d = api(action="query", list="search", srsearch=f"{name} view filetype:bitmap", srnamespace=6, srlimit=20)
                    for m in d.get("query", {}).get("search", []):
                        titles.setdefault(m["title"], "search")
                got = info(list(titles))
                for t, r in got.items():
                    f.write(json.dumps({"journey": j, "key": s["key"], "name": s["name"], "wikidata": q, "src": titles[t], **r},
                                       ensure_ascii=False) + "\n")
                    n += 1
                f.flush()
                print(j, s["key"], len(got), flush=True)
    print("candidates:", n)


if __name__ == "__main__":
    main()
