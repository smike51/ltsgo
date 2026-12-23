"""Check the proposals of place agents: every quote must stand word for word in the text it names.

  py -3 -I -X utf8 tools/check_place_quotes.py <folder of wiki_texts.py> <file.jsonl> [...]

Facts: Wikipedia - the file of that article in the folder; gutenberg.org/ebooks/10636 and 12410 - Yule-Cordier in texts/marco-polo/raw.
archive.org/details/b31354932 - Le Strange in texts/clavijo-samarkand/raw;
archive.org/details/indiainfifteenth00majo and 01003573423 - Major and Sreznevsky (Nikitin) in texts/nikitin-khozhenie/raw.
Book quotes (why_here.quote, quote): the paragraph `§ chapter.paragraph` of texts/<book>/passages.jsonl. Numbers in `src` must exist.
Prints one line per problem; exit code 1 if there are any.
"""
import glob, json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLD = str.maketrans({"“": '"', "”": '"', "«": '"', "»": '"', "„": '"', "’": "'", "‘": "'", "–": "-", "—": "-", "\u00a0": " ", "_": " ", "ё": "е"})
norm = lambda t: " ".join(re.sub(r"\[\d+\]", "", t or "").translate(FOLD).split()).lower()
lib, files = sys.argv[1], sys.argv[2:]
page = lambda u: urllib.parse.unquote(u.split("#")[0]).replace(" ", "_")
wiki = {}
for f in glob.glob(os.path.join(lib, "*.txt")):
    url, _, body = open(f, encoding="utf-8").read().partition("\n\n")
    wiki[page(url)] = norm(body)
yule = {n: norm(open(os.path.join(ROOT, "texts", "marco-polo", "raw", f"yule-{n}.txt"), encoding="utf-8", errors="replace").read()) for n in ("10636", "12410")}
_ls = os.path.join(ROOT, "texts", "clavijo-samarkand", "raw", "lestrange-1928-ocr.txt")  # Le Strange's Clavijo: archive.org/details/b31354932
strange = norm(open(_ls, encoding="utf-8", errors="replace").read()) if os.path.exists(_ls) else None
_nk = os.path.join(ROOT, "texts", "nikitin-khozhenie", "raw")  # Nikitin: Major 1857 (archive.org indiainfifteenth00majo), Sreznevsky 1857 (archive.org 01003573423)
ARCH = {i: norm(open(os.path.join(_nk, f), encoding="utf-8", errors="replace").read()) for i, f in
        (("indiainfifteenth00majo", "major-1857-ocr.txt"), ("01003573423", "sreznevsky-1857-ocr.txt")) if os.path.exists(os.path.join(_nk, f))}
books, bad = {}, 0


def book(b):
    if b not in books:
        books[b] = {d["seq"]: [norm(x) for x in d["body"].split("\n\n")] for d in map(json.loads, open(os.path.join(ROOT, "texts", b, "passages.jsonl"), encoding="utf-8"))}
    return books[b]


def inside(q, text):  # a quote may be shortened with an ellipsis: every part must be there, in order
    at = 0
    for part in [p.strip(' ".,;:') for p in re.split(r"\[?(?:…|\.\.\.)\]?", norm(q))]:
        if not part: continue
        k = text.find(part, at)
        if k < 0: return False
        at = k + len(part)
    return at > 0


def say(who, what):
    global bad
    bad += 1
    print(f"{who}: {what}")


for f in files:
    rows = json.load(open(f, encoding="utf-8")) if f.endswith(".json") else [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    if isinstance(rows, dict): rows = rows["places"]
    for x in rows:
        who, have = x["key"], {y["n"] for y in x.get("facts", [])}
        for y in x.get("facts", []):
            u = y.get("source_url", "")
            m = re.search(r"gutenberg\.org/ebooks/(\d+)", u)
            text = yule.get(m[1]) if m else strange if "b31354932" in u else next((v for k, v in ARCH.items() if k in u), None) or wiki.get(page(u))
            if text is None: say(who, f"fact {y['n']}: no local text for {u}")
            elif not inside(y.get("quote"), text): say(who, f"fact {y['n']}: quote not in {u}: {y.get('quote', '')[:70]}")
        blocks = [x.get(k) for k in ("famous", "danger", "interest", "today", "ident")] + x.get("sections", []) + x.get("numbers", []) + x.get("timeline", []) + ([{"src": x["src"]}] if x.get("src") else [])
        for b in filter(None, blocks):
            if not b.get("src") or not set(b["src"]) <= have: say(who, f"src {b.get('src')} not all in facts: {str(b.get('title') or b.get('text') or b.get('label'))[:50]}")
        for w in (x.get("why_here"), x if "rel" in x else None):
            if not w or not w.get("quote"): continue
            m = re.match(r"§ (\d+)\.(\d+)$", w.get("para") or "")
            ps = book(x["book"]).get(int(m[1]), []) if m else []
            if not m or not 0 < int(m[2]) <= len(ps) or not inside(w["quote"], ps[int(m[2]) - 1]):
                hit = [f"§ {s}.{n + 1}" for s, v in book(x["book"]).items() for n, t in enumerate(v) if inside(w["quote"], t)]
                say(who, f"book quote not at {w.get('para')}" + (f", it stands at {hit[0]}" if hit else ": not in the book") + f": {w['quote'][:60]}")
    print(os.path.basename(f), len(rows), "places")
print("problems:", bad or "-")
sys.exit(1 if bad else 0)
