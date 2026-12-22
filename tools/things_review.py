"""Numbered review list of the candidates for the 'things' themes (storm photos, cabins, guns, muskets, uniforms).

  py -3 -I -X utf8 tools/things_review.py > crawl/out/commons/things-review.txt

Numbers: Commons candidates c<n>, museum candidates m<n> (1-based, in file order, duplicates of a page skipped).
tools/pick_things.py reads the same numbering.
"""
import json


def cands(path):
    seen, out = set(), []
    for l in open(path, encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        if r.get("page") and r["page"] not in seen:
            seen.add(r["page"]); out.append(r)
    return out


import os
# THINGS_SET=life: the second set (desks, rooms, writing things, luggage, clothes of every book): crawl/queries-life*.json
NAME = os.environ.get("THINGS_SET", "things")
if NAME == "things":
    C = cands("crawl/out/commons/things.jsonl")
    M = cands("crawl/out/commons/things-museums.jsonl")
    D = cands("crawl/out/commons/things2.jsonl")  # second Commons pass by category (incategory:), numbered d<n>
    QUERIES = "crawl/queries-things.json"
else:
    C = cands(f"crawl/out/commons/{NAME}.jsonl")
    M = cands(f"crawl/out/commons/{NAME}-museums.jsonl")
    D = []
    QUERIES = f"crawl/queries-{NAME}.json"
SETS = {"c": C, "m": M, "d": D}

if __name__ == "__main__":
    for theme in json.load(open(QUERIES, encoding="utf-8")):
        print(f"\n## {theme}")
        for pre, L in SETS.items():
            for n, r in enumerate(L, 1):
                if r["theme"] != theme:
                    continue
                t = r.get("title") or r["page"].rsplit("/", 1)[-1]
                print(f"{pre}{n} | {t[:110]} | {(r.get('desc') or '')[:160]} | {(r.get('author') or '')[:50]} | {r.get('date') or ''} | {r.get('license') or ''} | {r.get('source') or 'commons'}")
