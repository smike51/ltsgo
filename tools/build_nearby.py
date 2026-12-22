"""Places the way passes by and places the book only tells about -> proto/map/data/nearby/<journey>.json (shown by proto/map/nearby.js).

  py -3 -I -X utf8 tools/build_nearby.py [journey]

kb/staging/<book>/nearby.json: {"book", "journey", "places": [{"key", "name", "name_then", "kind", "lat", "lon", "leg", "rel": "passed|told", "image"?, ...}]}
  leg: key of the stop the leg arrives at, the second visit is key#2 (counted from the second stop on, as in leg_fix.json).
The text of a card (tagline, text, src, ident, quote, para, today, facts, wiki_url) stands there too or comes from the proposals of
agents, crawl/out/nearby/*.jsonl (same journey and key). A card without sourced text is dropped; the book quote must stand at its §.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
only = sys.argv[1] if len(sys.argv) > 1 else None
norm = lambda t: " ".join(t.split())
texts = {}
for f in sorted(glob.glob(os.path.join(ROOT, "crawl", "out", "nearby", "*.jsonl"))):
    for l in open(f, encoding="utf-8"):
        if l.strip():
            x = json.loads(l); texts[(x["journey"], x["key"])] = x
os.makedirs(os.path.join(ROOT, "proto", "map", "data", "nearby"), exist_ok=True)
for f in sorted(glob.glob(os.path.join(ROOT, "kb", "staging", "*", "nearby.json"))):
    B = json.load(open(f, encoding="utf-8")); jk = B["journey"]
    if only and jk != only: continue
    stops = json.load(open(os.path.join(ROOT, "proto", "map", "data", jk + ".json"), encoding="utf-8"))["stops"]
    legs, seen = {}, {}
    for k, s in enumerate(stops[1:], 1):
        seen[s["key"]] = seen.get(s["key"], 0) + 1
        legs[s["key"] + (f"#{seen[s['key']]}" if seen[s["key"]] > 1 else "")] = k
    body = {d["seq"]: d["body"].split("\n\n") for d in map(json.loads, open(os.path.join(ROOT, "texts", B["book"], "passages.jsonl"), encoding="utf-8"))}
    out, bad = [], []
    for p in B["places"]:
        x = {**{a: b for a, b in texts.get((jk, p["key"]), {}).items() if a not in ("why", "book", "journey", "status") and b is not None}, **p}
        if p["leg"] not in legs: bad.append(f"{p['key']}: no leg {p['leg']}"); continue
        x["k"] = legs[p["leg"]]
        x["facts"] = [y for y in x.get("facts", []) if y.get("quote") and str(y.get("source_url", "")).startswith("http")]
        ns = {y["n"] for y in x["facts"]}
        ok = lambda b: bool(b and b.get("text") and b.get("src") and set(b["src"]) <= ns)
        if not ok(x): bad.append(f"{p['key']}: no sourced text"); continue
        for b in ("ident", "today"):
            if b in x and not ok(x[b]): bad.append(f"{p['key']}: {b} without sources"); del x[b]
        if x.get("quote"):
            m = re.match(r"§ (\d+)\.(\d+)$", x.get("para", "")); ps = body.get(int(m[1]), []) if m else []
            if not m or int(m[2]) > len(ps) or any(norm(q).strip(" .") not in norm(ps[int(m[2]) - 1]) for q in re.split(r"\[?…\]?", x["quote"]) if q.strip()):
                bad.append(f"{p['key']}: quote not at {x.get('para')}"); del x["quote"]; x.pop("para", None)
        out.append(x)
    out.sort(key=lambda x: x["k"])  # the order inside a leg is the order of the file
    with open(os.path.join(ROOT, "proto", "map", "data", "nearby", jk + ".json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"journey": jk, "places": out}, fh, ensure_ascii=False, indent=1)
    print(jk, len(out), "places,", sum(p["rel"] == "passed" for p in out), "passed,", sum("image" in p for p in out), "with a picture | problems:", bad or "-")
