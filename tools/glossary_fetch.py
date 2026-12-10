"""Raw material for the glossary of the way: for each term of crawl/glossary-terms.json take the lead of its Russian Wikipedia article
(and the article's lead picture, if it is a free Commons file), and sentences of the books where the term stands.

  py -3 -I -X utf8 tools/glossary_fetch.py            -> crawl/out/glossary-raw.jsonl (a rerun skips terms already fetched)

The explanation for readers is written afterwards from this material (crawl/out/glossary.jsonl); build_glossary.py checks it.
"""
import json, os, re, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "text-archive/0.1"}
BOOKS = {"goncharov-1852": "goncharov-pallada", "karamzin-1789": "karamzin-letters"}
SPLIT = re.compile(r'(?<=[.!?…])\s+(?=[«"А-ЯЁA-Z—-])')
TAG = re.compile(r"<[^>]+>")


def get(api, params):
    url = api + "?" + urllib.parse.urlencode(params)
    for _ in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(60 if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    return {}


def wiki(title):
    d = get("https://ru.wikipedia.org/w/api.php", {"action": "query", "format": "json", "redirects": 1, "titles": title,
                                                    "prop": "extracts|pageimages|info", "explaintext": 1, "exintro": 1,
                                                    "piprop": "name", "inprop": "url"})
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        ext = " ".join((p.get("extract") or "").split())
        if ext and "может означать" not in ext[:300] and "— село" not in ext[:200]:
            return {"title": p["title"], "url": p.get("fullurl"), "extract": ext[:1500], "image": p.get("pageimage")}
    return None


def commons(name):
    d = get("https://commons.wikimedia.org/w/api.php", {"action": "query", "format": "json", "titles": "File:" + name,
                                                         "prop": "imageinfo", "iiprop": "extmetadata|url"})
    for p in ((d.get("query") or {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata") or {}
        v = lambda k, n=200: " ".join(TAG.sub(" ", (m.get(k) or {}).get("value", "")).split())[:n]
        if ii.get("descriptionurl") and re.search(r"public domain|^pd|cc0|cc[ -]by", v("LicenseShortName"), re.I):
            return {"page": ii["descriptionurl"], "license": v("LicenseShortName", 60), "author": v("Artist", 120) or "автор неизвестен",
                    "date": v("DateTimeOriginal", 40), "desc": v("ImageDescription")}
    return None


def examples(stems, journeys, books):
    rx = re.compile("|".join(stems), re.I)
    out = []
    for j in journeys:
        for ch in books[j]:
            for n, para in enumerate(ch["body"].split("\n\n"), 1):
                para = " ".join(para.split())
                if not rx.search(para):
                    continue
                for s in SPLIT.split(para):
                    if rx.search(s) and 40 <= len(s) <= 280:
                        out.append({"book": BOOKS[j], "para": f"§ {ch['seq']}.{n}", "text": s}); break
    return out


def main():
    terms = json.load(open(f"{ROOT}/crawl/glossary-terms.json", encoding="utf-8"))
    books = {j: [json.loads(l) for l in open(f"{ROOT}/texts/{b}/passages.jsonl", encoding="utf-8")] for j, b in BOOKS.items()}
    dst = f"{ROOT}/crawl/out/glossary-raw.jsonl"
    done = set()
    if os.path.exists(dst):
        done = {json.loads(l)["id"] for l in open(dst, encoding="utf-8")}
    out = open(dst, "a", encoding="utf-8", newline="\n")
    for t in terms:
        if t["id"] in done:
            continue
        w = None
        for title in t["wiki"]:
            w = wiki(title); time.sleep(2)
            if w:
                break
        img = None
        if w and w.get("image"):
            img = commons(w["image"]); time.sleep(2)
        ex = examples(t["stems"], t["journeys"], books)
        out.write(json.dumps({"id": t["id"], "wiki": w, "image": img, "n_examples": len(ex), "examples": ex[:6]}, ensure_ascii=False) + "\n")
        out.flush()
        print(t["id"], "wiki" if w else "-", "img" if img else "-", len(ex))


main()
