"""Pictures of the places of Clavijo's book, picked by eye on contact sheets.

  py -3 -I -X utf8 tools/clavijo_pictures.py

crawl/out/commons/clavijo-picks.json (place = stop key, "~key" = a place of nearby.json; caption, author, year, licence, Commons page)
  -> crawl/out/city-media/clavijo-pictures.jsonl (stops, read by enrich_stops.py: up to 6 "then" and 3 "now" per stop)
  -> "image" of the places in kb/staging/clavijo-samarkand/nearby.json (one each, the oldest picture first).
Run after build_proto_data.py --only clavijo-1403 (names and Wikidata keys of the stops), then enrich_stops.py again.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
picks = json.load(open(P("crawl", "out", "commons", "clavijo-picks.json"), encoding="utf-8"))
stops = {}
for s in json.load(open(P("proto", "map", "data", "clavijo-1403.json"), encoding="utf-8"))["stops"]:
    stops.setdefault(s["key"], s)
near_path = P("kb", "staging", "clavijo-samarkand", "nearby.json")
near = json.load(open(near_path, encoding="utf-8"))
nk = {x["key"]: x for x in near["places"]}
rows, seen = [], set()
for x in picks:
    k = x["place"]
    if k.startswith("~"):
        if k not in seen:
            nk[k[1:]]["image"] = {"url": x["page_url"], "title": x["title"], "author": x["author"], "year": x["year"], "licence": x["licence"]}
        seen.add(k)
        continue
    s = stops[k]
    rows.append({"book": "clavijo-samarkand", "place": s["name"], "place_wikidata": s.get("wikidata"), "kind": x["kind"], "era": x["era"],
                 "title": x["title"], "author": x["author"], "year": x["year"], "institution": "Wikimedia Commons", "page_url": x["page_url"],
                 "file_url": x["file_url"], "licence": x["licence"], "notes": None})
with open(P("crawl", "out", "city-media", "clavijo-pictures.jsonl"), "w", encoding="utf-8", newline="\n") as f:
    f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
with open(near_path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(near, f, ensure_ascii=False, indent=1)
print("stop pictures", len(rows), "| places on the way with a picture", sum("image" in x for x in near["places"]), "of", len(near["places"]))
