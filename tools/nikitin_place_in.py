"""Inputs for the agents that write Nikitin's place pages: crawl/place-in/nikitin-stops-N.json (crawl/TASK-nikitin-places.md).

  py -3 -I -X utf8 tools/nikitin_place_in.py

One record per place (a place visited twice is one record with two visits): key, name, name_then, year, kind, lat/lon, ident,
visits, transport, book (the parts of the text where it stands, paragraphs with § part.paragraph), files (Wikipedia texts of the place
in crawl/nikitin/lib, from crawl/nikitin/lib/index.json, plus the general articles of its region).
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, "proto", "map", "data", "nikitin-1468.json"), encoding="utf-8"))
P = {json.loads(l)["seq"]: json.loads(l) for l in open(os.path.join(ROOT, "texts", "nikitin-khozhenie", "passages.jsonl"), encoding="utf-8")}
IDX = json.load(open(os.path.join(ROOT, "crawl", "nikitin", "lib", "index.json"), encoding="utf-8"))
REGION = [  # general articles by the part of the way (index of the stop in the journey)
    (range(0, 7), ["_rus", "_book"]), (range(7, 12), ["_horde", "_book"]), (range(12, 16), ["_caucasus", "_book"]),
    (range(16, 30), ["_persia", "_sea", "_book"]), (range(30, 45), ["_india", "_bahmani", "_sea", "_book"]),
    (range(45, 56), ["_persia", "_book"]), (range(56, 61), ["_sea", "_book"])]
recs, order = {}, []
for i, s in enumerate(J["stops"]):
    k = s["key"]
    if k not in recs:
        order.append(k)
        files = list(IDX.get(k, []))
        for rg, keys in REGION:
            if i in rg:
                for g in keys:
                    files += [f for f in IDX.get(g, []) if f not in files]
        recs[k] = {"key": k, "name": s["name"], "name_then": s.get("name_then"), "year": int(str(s.get("arrived") or s.get("departed") or 1468)[:4]),
                   "kind": s["kind"], "lat": s["lat"], "lon": s["lon"], "ident": s.get("note"), "visits": [], "transport": s.get("transport_text"),
                   "parts": set(), "files": files}
    r = recs[k]
    r["visits"].append({"n": i + 1, "year": s.get("arrived"), "anchor": s.get("date_in_text"), "part": s.get("passage")})
    if s["kind"] == "stay":
        r["kind"] = "stay"
    r["parts"].add(int(s["passage"]))
os.makedirs(os.path.join(ROOT, "crawl", "place-in"), exist_ok=True)
N = 9
for b in range(0, len(order), N):
    out = []
    for k in order[b:b + N]:
        r = dict(recs[k])
        r["book"] = [{"chapter": P[p]["heading"], "paras": {f"§ {p}.{n}": x for n, x in enumerate(P[p]["body"].split("\n\n"), 1)}}
                     for p in sorted(r.pop("parts"))]
        out.append(r)
    with open(os.path.join(ROOT, "crawl", "place-in", f"nikitin-stops-{b // N + 1}.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(b // N + 1, [x["key"] for x in out])
