"""Marco Polo's stops: kb/staging/marco-polo/route/stops-spec.json -> kb/staging/marco-polo/merged/{stops,quotes}.jsonl
and the places in kb/staging/_shared/entities.jsonl (added or left as they are; nothing else in the shared file changes).

Usage: py -3 -I -X utf8 tools/polo_staging.py
- every stop has two anchors: `ru_q` must stand in chapter `seq` of Minaev's Russian (texts/marco-polo/passages.jsonl,
  shown to the reader) and `f_q` in the same chapter of the original F (texts/marco-polo/original/passages-f.jsonl,
  the OCR of the 1824 edition, read for the facts) — a missing anchor stops the run;
- `wiki` (English Wikipedia title) -> Wikidata item, coordinates, ru/en Wikipedia links (one API call for all,
  cached in kb/staging/marco-polo/route/wikidata.json); `lat/lon` in the spec override the item's;
- dates are years (the book gives 1269, 1295 and durations), julian, approx; `ident` (how the place is identified,
  shown to the reader) goes to the stop's note. Why not merge_staging.py: it rewrites the other books' merged files.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK, JKEY = "marco-polo", "polo-1271"
ST = os.path.join(ROOT, "kb", "staging")
SPEC = os.path.join(ST, BOOK, "route", "stops-spec.json")
CACHE = os.path.join(ST, BOOK, "route", "wikidata.json")
UA = {"User-Agent": "ltsgo-kb/0.1 (literary travel guide research)"}
norm = lambda s: " ".join((s or "").split())


def rd(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()] if os.path.exists(p) else []


def wd_lookup(titles):
    cache = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    need = [t for t in titles if t not in cache]
    for i in range(0, len(need), 50):
        q = urllib.parse.urlencode({"action": "wbgetentities", "sites": "enwiki", "titles": "|".join(need[i:i + 50]),
                                    "props": "claims|sitelinks", "sitefilter": "enwiki|ruwiki", "format": "json", "redirects": "yes"})
        d = json.load(urllib.request.urlopen(urllib.request.Request("https://www.wikidata.org/w/api.php?" + q, headers=UA), timeout=60))
        for qid, e in d.get("entities", {}).items():
            if qid.startswith("-"):
                continue
            sl = e.get("sitelinks", {})
            en = sl.get("enwiki", {}).get("title")
            c = (e.get("claims", {}).get("P625") or [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value")
            rec = {"wikidata": qid, "enwiki": en, "ruwiki": sl.get("ruwiki", {}).get("title"),
                   "lat": c and round(c["latitude"], 4), "lon": c and round(c["longitude"], 4)}
            for t in need[i:i + 50]:
                if t == en or t.replace("_", " ") == en:
                    cache[t] = rec
        time.sleep(1.5)
    for t in need:
        cache.setdefault(t, None)
    json.dump(cache, open(CACHE, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    return cache


def wurl(lang, title):
    return f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")) if title else None


def sentence(body, q):
    """The sentence(s) of the paragraph around the anchor, at most ~400 chars."""
    for par in body.split("\n\n"):
        p = norm(par)
        k = p.find(norm(q))
        if k < 0:
            continue
        if len(p) <= 420:
            return p
        ss = re.split(r"(?<=[.!?;])\s+", p)
        acc, out = 0, []
        for s in ss:
            if acc <= k < acc + len(s) + 1 or (out and len(" ".join(out)) < 160):
                out.append(s)
            acc += len(s) + 1
            if out and len(" ".join(out)) >= 160 and acc > k:
                break
        return " ".join(out)
    return None


def main():
    spec = json.load(open(SPEC, encoding="utf-8"))["stops"]
    R = {r["seq"]: r["body"] for r in rd(os.path.join(ROOT, "texts", BOOK, "passages.jsonl"))}
    F = {r["seq"]: r["body"] for r in rd(os.path.join(ROOT, "texts", BOOK, "original", "passages-f.jsonl"))}
    bad = []
    for s in spec:
        if norm(s["ru_q"]) not in norm(R.get(s["seq"])):
            bad.append(f"ru § {s['seq']}: {s['ru_q']}")
        if norm(s["f_q"]) not in norm(F.get(s["seq"])):
            bad.append(f"F § {s['seq']}: {s['f_q']}")
    if bad:
        sys.exit("anchors not found:\n  " + "\n  ".join(bad))
    first = {}
    for s in spec:
        first.setdefault(s["key"], s)
    wd = wd_lookup(sorted({s["wiki"] for s in first.values() if s.get("wiki")}))

    # places -> shared entities: add new keys, keep existing rows untouched (same Wikidata item required)
    ep = os.path.join(ST, "_shared", "entities.jsonl")
    lines = open(ep, encoding="utf-8").read().splitlines()
    have = {json.loads(x)["key"]: json.loads(x) for x in lines if x.strip()}
    added = []
    for k, s in first.items():
        w = wd.get(s.get("wiki")) or {}
        ent = {"key": k, "kind": "place", "wikidata": w.get("wikidata"), "name": {"ru": s["ru"], "en": s["en"]},
               "names_then": [{"name": s["then"], "lang": "ru", "until": None, "source": "Минаев, пер. «Книги о разнообразии мира»"}],
               "parent_key": None, "lat": s.get("lat", w.get("lat")), "lon": s.get("lon", w.get("lon")),
               "geo_precision": "approx" if s.get("approx_place") or "lat" in s else "city",
               "born": None, "died": None, "starts": None, "ends": None, "preservation": None,
               "status": "verified_wiki" if w.get("wikidata") else "book_only",
               "meta": {"enwiki": wurl("en", w.get("enwiki")), "ruwiki": wurl("ru", w.get("ruwiki")), "book": BOOK},
               "created_by": "tools/polo_staging.py"}
        if k in have:
            if have[k].get("wikidata") and w.get("wikidata") and have[k]["wikidata"] != w["wikidata"]:
                sys.exit(f"key clash {k}: shared {have[k]['wikidata']} vs {w['wikidata']}")
            if (have[k].get("meta") or {}).get("book") == BOOK:
                have[k] = ent  # ours: refresh
            continue
        have[k] = ent
        added.append(k)
    rows = sorted(have.values(), key=lambda e: (e.get("kind", ""), e["key"]))
    with open(ep, "w", encoding="utf-8", newline="\n") as f:
        for e in rows:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    missing = [k for k, s in first.items() if have[k].get("lat") is None]
    if missing:
        sys.exit(f"no coordinates: {missing}")

    out = os.path.join(ST, BOOK, "merged")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "stops.jsonl"), "w", encoding="utf-8", newline="\n") as fs, \
            open(os.path.join(out, "quotes.jsonl"), "w", encoding="utf-8", newline="\n") as fq:
        for n, s in enumerate(spec, 1):
            fs.write(json.dumps({
                "journey_key": JKEY, "seq_hint": n, "place_key": s["key"], "arrived": s.get("arrived"), "departed": s.get("departed"),
                "calendar": "julian", "date_precision": "year", "date_approx": True, "date_in_text": s["ru_q"],
                "transport_in": s.get("transport"), "passage_from": s["seq"], "passage_to": s["seq"], "kind": s["kind"],
                "status": "book_only", "note": s.get("ident"), "approx_place": bool(s.get("approx_place")),
                "original": {"text": "F", "passage_seq": s["seq"], "quote": s["f_q"]}}, ensure_ascii=False) + "\n")
            q = sentence(R[s["seq"]], s["ru_q"])
            fq.write(json.dumps({"passage_seq": s["seq"], "text": q, "stop_ref": s["key"], "entity_keys": [s["key"]],
                                 "tags": ["route"], "quote_ok": True}, ensure_ascii=False) + "\n")
    for t in ("mentions", "facts", "entity_links", "sources"):
        p = os.path.join(out, t + ".jsonl")
        if not os.path.exists(p):
            open(p, "w").close()
    print("stops", len(spec), "places", len(first), "new in shared entities:", added)
    print("not in Wikidata:", [k for k, s in first.items() if not (wd.get(s.get("wiki")) or {}).get("wikidata")])


if __name__ == "__main__":
    main()
