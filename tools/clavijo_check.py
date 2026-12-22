"""Checks of Clavijo's text: every quote of the reading (crawl/out/clavijo/pass-*.jsonl) stands in its Russian chapter, its Spanish twin in the paragraph of the same §.
  py -3 -I -X utf8 tools/clavijo_check.py"""
import glob, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "texts", "clavijo-samarkand")
n = lambda s: " ".join((s or "").split())
rd = lambda p: {x["seq"]: [n(t) for t in x["body"].split("\n\n")] for x in map(json.loads, open(p, encoding="utf-8"))}
R, E = rd(os.path.join(T, "passages.jsonl")), rd(os.path.join(T, "original", "passages.es.jsonl"))
tot = bad = shift = es_bad = 0
for f in sorted(glob.glob(os.path.join(ROOT, "crawl", "out", "clavijo", "pass-*.jsonl"))):
    for x in map(json.loads, filter(str.strip, open(f, encoding="utf-8"))):
        c = int(str(x["para"]).split(".")[0]); q, e = n(x.get("q")), n(x.get("q_es"))
        tot += 1
        at = [i for i, t in enumerate(R[c]) if q and q in t]
        if q and not at:
            bad += 1; print("ru not found", os.path.basename(f), x["para"], q[:90])
        elif e:
            es = [i for i, t in enumerate(E[c]) if e in t]
            if not es: es_bad += 1; print("es not found", x["para"], e[:80])
            elif not set(es) & set(at): shift += 1; print("es in another paragraph", x["para"], at, es, e[:60])
print("records", tot, "ru not found", bad, "es not found", es_bad, "es in another paragraph", shift)
print("empty Spanish paragraphs:", [f"{c}.{i + 1}" for c in E for i, t in enumerate(E[c]) if not t])
