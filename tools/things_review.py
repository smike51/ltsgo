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


C = cands("crawl/out/commons/things.jsonl")
M = cands("crawl/out/commons/things-museums.jsonl")
D = cands("crawl/out/commons/things2.jsonl")  # second Commons pass by category (incategory:), numbered d<n>
SETS = {"c": C, "m": M, "d": D}

if __name__ == "__main__":
    for theme in json.load(open("crawl/queries-things.json", encoding="utf-8")):
        print(f"\n## {theme}")
        for pre, L in SETS.items():
            for n, r in enumerate(L, 1):
                if r["theme"] != theme:
                    continue
                t = r.get("title") or r["page"].rsplit("/", 1)[-1]
                print(f"{pre}{n} | {t[:110]} | {(r.get('desc') or '')[:160]} | {(r.get('author') or '')[:50]} | {r.get('date') or ''} | {r.get('license') or ''} | {r.get('source') or 'commons'}")
