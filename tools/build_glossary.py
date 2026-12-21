# Build proto/map/data/glossary.json from crawl/out/glossary.jsonl (agents' proposals: terms of the way -- reefing, calm,
# running aground, post station -- with a plain explanation, its source and quote, and a period picture from Commons).
# A term is taken only with a source and a quote; a picture only with licence, author and a Commons file page.
# Usage: python -I -X utf8 tools/build_glossary.py
import glob, json, os, re, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def who(a):
    """Commons and museum author fields carry biographies ('Hovhannes Aivazovsky (1817 - 1900) – painter ...'): keep the name."""
    a = re.sub(r"^(\{\{|\[|Creator |Print made by: |Photo by )+|\}\}$|\]", "", (a or "").strip())
    a = re.split(r"\s+Printed by|, \d{4}|\. Painting|: \* ", a)[0]
    a = re.split(r"\s*\(|\s+–\s+|\s+-\s+painter|;\s*", a or "")[0].strip()
    return (a[:60] or "автор неизвестен")


src = f"{ROOT}/crawl/out/glossary.jsonl"
out, dropped, noimg = [], 0, 0
extra = f"{ROOT}/crawl/out/glossary-extra.jsonl"  # terms written by hand (not rebuilt by glossary_compose.py)
coins = f"{ROOT}/crawl/out/coins-glossary.jsonl"  # coins of the books (tools/build_money.py): they replace the older coin terms of the same id
lines = [l for f in (src, extra, coins) if os.path.exists(f) for l in open(f, encoding="utf-8")]
for line in lines:
    if not line.strip():
        continue
    r = json.loads(line)
    stems = []
    for s in r.get("stems") or []:
        try:
            re.compile(s); stems.append(s)
        except re.error:
            pass
    if not (r.get("id") and r.get("title") and r.get("text_ru") and r.get("source_url") and r.get("quote") and stems) \
            or "wikidata.org" in r["source_url"]:
        dropped += 1; continue
    t = {k: r.get(k) for k in ("id", "title", "text_ru", "source_url", "source_title", "quote")}
    t["stems"] = stems
    if r.get("journeys"):
        t["journeys"] = r["journeys"]
    if r.get("coin"):
        t["coin"] = True
    if r.get("book_example"):
        t["book_example"] = r["book_example"]
    o = r.get("origin") or {}
    if o.get("word") and o.get("lang") and o.get("source_url") and "wikidata.org" not in o["source_url"]:
        t["origin"] = {k: o.get(k) for k in ("lang", "word", "meaning", "source_url", "source_title", "quote")}
    g = r.get("book_glossary") or {}
    if g.get("quote") and g.get("edition"):
        q = g["quote"] if g.get("pd") else " ".join(g["quote"].split()[:15])  # a modern editors' list: at most 15 words
        t["book_glossary"] = {"edition": g["edition"], "by": g.get("by"), "url": g.get("url"), "quote": q}
    im = r.get("image") or {}
    m = re.search(r"commons\.wikimedia\.org/wiki/(File(?::|%3A)[^?#]+)", im.get("page") or "")
    if m and im.get("license") and im.get("author"):
        name = urllib.parse.unquote(m.group(1)).split(":", 1)[1]
        t["image"] = {"src": "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=640",
                      "page": im["page"], "title": im.get("title"), "author": who(im["author"]), "year": im.get("year"), "licence": im["license"]}
    else:
        noimg += 1
    out = [x for x in out if x["id"] != t["id"]]  # a later file wins
    out.append(t)
OPEN = re.compile(r"^https://(www\.artic\.edu/(artworks|iiif)/|(openaccess-api\.)?clevelandart\.org/|openaccess-cdn\.clevelandart\.org/|www\.metmuseum\.org/|images\.metmuseum\.org/|www\.harvardartmuseums\.org/collections/|nrs\.harvard\.edu/)")


def pic(im):
    m = re.search(r"commons\.wikimedia\.org/wiki/(File(?::|%3A)[^?#]+)", im.get("page") or "")
    if not m and im.get("src") and OPEN.match(im.get("page") or "") and OPEN.match(im["src"]) and im.get("license") and im.get("author"):
        # open-access museum (CC0): the file is served by the museum itself
        return {"src": im["src"], "page": im["page"], "title": im.get("title"), "author": who(im["author"]), "year": im.get("year"),
                "licence": im["license"], "source": im.get("source")}
    if not (m and im.get("license") and im.get("author")):
        return None
    name = urllib.parse.unquote(m.group(1)).split(":", 1)[1]
    return {"src": "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=640",
            "page": im["page"], "title": im.get("title"), "author": who(im["author"]), "year": im.get("year"), "licence": im["license"]}
# scene themes (crawl/out/scene-images.jsonl): no definition, several period pictures for the events of the way
# place-images-<place>.jsonl: photos of the places of one stretch of the way (the Oberland walk), shown first;
# "bbox" [w, s, e, n] keeps a theme to the legs that end inside it
# theme-images-<set>.jsonl: more themes of things (storm photos, cabins, guns, muskets, uniforms: tools/pick_things.py)
sc = ([f"{ROOT}/crawl/out/scene-images.jsonl"] + sorted(glob.glob(f"{ROOT}/crawl/out/place-images-*.jsonl"))
      + sorted(glob.glob(f"{ROOT}/crawl/out/theme-images-*.jsonl")))
ns = ni = 0
for line in (l for f in sc if os.path.exists(f) for l in open(f, encoding="utf-8")):
    if not line.strip():
        continue
    r = json.loads(line)
    stems = []
    for s in r.get("stems") or []:
        try:
            re.compile(s); stems.append(s)
        except re.error:
            pass
    ims, seen = [], set()
    for im in r.get("images") or []:
        p = pic(im)
        if p and p["page"] not in seen:
            seen.add(p["page"]); ims.append(p)
    if r.get("id") and stems and ims:
        out.append({"id": "scene:" + r["id"], "title": r.get("title"), "stems": stems, "scene": True, "images": ims,
                    **{k: r[k] for k in ("journeys", "bbox", "place", "nogroup") if r.get(k)}}); ns += 1; ni += len(ims)
# a term may be kept to a region (crawl/glossary-terms.json "bbox"): the verst post belongs to Russian roads,
# not to Karamzin's "versts" in Switzerland
cfg = f"{ROOT}/crawl/glossary-terms.json"
box = {t["id"]: t["bbox"] for t in (json.load(open(cfg, encoding="utf-8")) if os.path.exists(cfg) else []) if t.get("bbox")}
for t in out:
    if t["id"] in box:
        t["bbox"] = box[t["id"]]
print("scene themes", ns, "| pictures", ni)
os.makedirs(f"{ROOT}/proto/map/data", exist_ok=True)
json.dump(out, open(f"{ROOT}/proto/map/data/glossary.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
print("terms", len(out), "| without picture", noimg, "| thrown out", dropped)
