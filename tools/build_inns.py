# Inns, hotels, taverns, coffee houses and night stations of the books -> proposals for the editor.
# In:  crawl/inns-seed.json (one record per establishment: stop, § and the book's verbatim words, written by hand)
#      crawl/out/inns/_web/*.jsonl (what search agents found about the building today: {id, ...}, proposals)
# Out: crawl/out/inns/<book>.jsonl. A quote that does not stand in its paragraph is thrown out.
# A fact about today counts as checked only with a source url and a verbatim quote; otherwise status "unverified".
# The status of "today" is about its fate: "не установлено" stays "unverified" even when some facts (address then) have sources.
import json, glob, re, sys
seed = json.load(open("crawl/inns-seed.json", encoding="utf-8"))
web = {}
for f in sorted(glob.glob("crawl/out/inns/_web/*.jsonl")):
    for l in open(f, encoding="utf-8"):
        if l.strip(): r = json.loads(l); web[r["id"]] = r
P = {}
def para(book, ref):
    if book not in P: P[book] = {p["seq"]: p for p in map(json.loads, open(f"texts/{book}/passages.jsonl", encoding="utf-8"))}
    q, k = map(int, re.match(r"§ (\d+)\.(\d+)$", ref).groups())
    return P[book][q]["heading"], " ".join(P[book][q]["body"].split("\n\n")[k - 1].split())
J = {"karamzin-letters": "karamzin-1789", "goncharov-pallada": "goncharov-1852"}
keys = {b: {s["key"] for s in json.load(open(f"proto/map/data/{j}.json", encoding="utf-8"))["stops"]} for b, j in J.items()}
out = {b: [] for b in J}; bad = []
for s in seed:
    head, text = para(s["book"], s["para"])
    if " ".join(s["quote"].split()) not in text: bad.append((s["id"], "quote")); continue
    if s["stop"] not in keys[s["book"]]: bad.append((s["id"], "stop")); continue
    r = {k: v for k, v in s.items() if k != "research"}
    r["journey"] = J[s["book"]]; r["heading"] = head; r["status"] = "proposal"; r["by"] = "claude"
    w = web.get(s["id"])
    if w:
        srcs = [x for x in w.get("sources", []) if x.get("url") and x.get("quote")]
        r["today"] = {k: w.get(k) for k in ("then_address", "then_lat", "then_lon", "then_approx", "fate", "building_survives",
                                             "still_operating", "today_what", "today_address", "lat", "lon", "wiki", "note") if w.get(k) not in (None, "", [])}
        r["today"]["sources"] = srcs
        r["today"]["status"] = "unverified" if w.get("fate") in (None, "не установлено") else "verified_wiki" if srcs and any("wikipedia.org" in x["url"] for x in srcs) else ("verified_source" if srcs else "unverified")
        if w.get("unverified"): r["today"]["unverified"] = w["unverified"]
    elif s.get("research"):
        r["today"] = {"status": "unverified", "note": "не искали или ничего не нашли"}
    out[s["book"]].append(r)
for b, rows in out.items():
    with open(f"crawl/out/inns/{b}.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(b, len(rows))
print("thrown out:", bad)
