"""Place pages of the Odyssey and the cards of the islands passed on the way.
In:  kb/staging/homer-odyssey/places.hand.json (texts with facts), crawl/out/odyssey-geo.json (other identifications)
Out: crawl/out/place-pages/odyssey.jsonl, crawl/out/place-profiles/odyssey.jsonl, kb/staging/homer-odyssey/route/passes.jsonl
     then: tools/build_places.py, tools/build_proto_data.py --only homer-odyssey
Every quote from the book must stand in the text at its verse; a quote from Wikipedia is checked against saved pages with
  --check <dir of txt files: first line the address, second the title>
Usage: py -3 -X utf8 tools/odyssey_places.py [--check dir]   (no -I: imports tools/odyssey_stage.py)
"""
import glob, json, os, re, sys
from urllib.parse import quote as q_

import odyssey_stage as st

ROOT = st.ROOT
HAND = os.path.join(ROOT, "kb", "staging", "homer-odyssey", "places.hand.json")
norm = lambda t: re.sub(r"\s+", " ", t.replace("\u00a0", " ")).strip()


def main():
    H = json.load(open(HAND, encoding="utf-8"))
    ru = {json.loads(l)["seq"]: json.loads(l)["body"].split("\n\n")
          for l in open(os.path.join(ROOT, "texts", "homer-odyssey", "passages.ru.jsonl"), encoding="utf-8")}
    saved = {}
    if "--check" in sys.argv:
        for d in sys.argv[sys.argv.index("--check") + 1:]:
            for f in glob.glob(os.path.join(d, "*.txt")):
                a = open(f, encoding="utf-8").read().split("\n", 2)
                saved.setdefault((os.path.basename(f)[:2], a[1]), []).append(norm(a[2]))
    bad = []

    def source(src, quote):
        """(address, title) of a fact; its quote is checked"""
        lang, t = src.split(":", 1)
        if lang == "h":
            b, v = map(int, t.split("."))
            if norm(quote) not in norm(" ".join(x.strip() for x in ru[b][v - 1:v + 5])):
                bad.append((src, quote))
            return "texts/homer-odyssey/passages.ru.jsonl", f"«Одиссея», § {b}.{v}, перевод Жуковского"
        if saved and not any(norm(quote) in x for x in saved.get((lang, t), [])):
            bad.append((src, quote))
        return f"https://{lang}.wikipedia.org/wiki/{q_(t.replace(' ', '_'), safe='(),')}", f"Википедия ({lang}): {t}"

    RU = H["ru_wiki"]
    def reader(src):  # a link for the reader: the Russian article when there is one
        lang, t = src.split(":", 1)
        return f"https://ru.wikipedia.org/wiki/{q_(RU[t].replace(' ', '_'), safe='(),')}" if lang == "en" and t in RU else source(src, "")[0]

    geo = {s["key"]: s for s in json.load(open(os.path.join(ROOT, "crawl", "out", "odyssey-geo.json"), encoding="utf-8"))["stops"]}
    pages, faces = [], []
    for key, p in H["places"].items():
        n, facts = {}, []
        for i, (fid, text, src, quote) in enumerate(p["facts"], 1):
            url, title = source(src, quote)
            n[fid] = i
            facts.append({"n": i, "text_ru": text, "source_url": url, "source_title": title, "quote": quote})
        used = {x for s in p["sections"] for x in (s[2] if len(s) > 2 else [])} | {x for k in ("famous", "danger", "today") if p.get(k) for x in p[k][1]}
        for x in sorted(set(n) - used):
            bad.append((key, "fact not used: " + x))
        w = p["why_here"]
        b, v = map(int, w["para"][2:].split("."))
        source(f"h:{b}.{v}", w["quote"])
        g = geo.get(st.GEO_KEY.get(key, key) or "")
        vs, seen = [], set()
        for x in (g or {}).get("versions", []):
            if x["place_ru"].lower() not in seen and x.get("quote"):
                seen.add(x["place_ru"].lower())
                vs.append({"place": x["place_ru"], "who": st.WHO[x["who"]], "url": x["url"], "quote": x["quote"]})
        pages.append({"book": "homer-odyssey", "journey": "homer-odyssey", "key": key, "year": None, "myth": True, "lead": p["lead"],
                      "sections": [{"title": s[0], "text": s[1], "src": [n[x] for x in s[2]] if len(s) > 2 else [], **({} if len(s) > 2 else {"ours": True})} for s in p["sections"]],
                      "versions": vs, "numbers": [], "timeline": [], "facts": facts, "wiki_url": reader(p["wiki"]), "status": "proposal", "why": p.get("why", "")})
        faces.append({"journey": "homer-odyssey", "key": key, "year": None, "tagline": p["tagline"], "why_here": w, "facts": [],
                      **{k: {"text": p[k][0], "src": [n[x] for x in p[k][1]]} for k in ("famous", "danger", "today") if p.get(k)}})
    keys = [s["key"] for s in json.load(open(os.path.join(ROOT, "kb", "staging", "homer-odyssey", "stops.hand.json"), encoding="utf-8"))["stops"]]
    if set(keys) != set(H["places"]):
        bad.append(("keys", str(set(keys) ^ set(H["places"]))))
    passes = []
    for x in H["passes"]:
        r = {"journey_key": "homer-odyssey", "after": x["after"], "name": x["name"], "lat": x["lat"], "lon": x["lon"], "text": x["text"], "why": x["why"], "status": "proposal", **({"wp": x["wp"]} if "wp" in x else {})}
        if x["homer"]:
            b, v = map(int, x["homer"][0].split("."))
            source("h:" + x["homer"][0], x["homer"][1])
            r.update(para=f"§ {b}.{v}", line=x["homer"][1])
        if x["src"]:
            url, title = source(*x["src"])
            r["source"] = {"url": url, "title": title, "quote": x["src"][1]}
            r["wiki_url"] = reader(x.get("img") if x.get("img") and x["src"][0].startswith("en:Geography") else x["src"][0])
        im = H["images"].get(x["name"])
        if im:
            r["image"] = im
        passes.append(r)
    for path, rows in (("crawl/out/place-pages/odyssey.jsonl", pages), ("crawl/out/place-profiles/odyssey.jsonl", faces),
                       ("kb/staging/homer-odyssey/route/passes.jsonl", passes)):
        with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print("places", len(pages), "facts", sum(len(p["facts"]) for p in pages), "versions", sum(len(p["versions"]) for p in pages),
          "passes", len(passes), "in Homer", sum("para" in p for p in passes), "with a picture", sum("image" in p for p in passes))
    for x in bad:
        print("BAD", x)


main()
