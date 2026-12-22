# Post-step for proto/map/data/<journey>.json (run after tools/build_proto_data.py, or alone):
#   1. people at a stop get the sentence of the book where they are mentioned there (quote + "§ chapter.paragraph"),
#      from kb/staging/<book>/route/mention_anchors.jsonl; a person whose only "mention" is a derived word
#      (surface «адмиралтейство» for the admiral) is dropped from that stop;
#   2. stop.city - the card of the place in the year of the journey (crawl/out/city-cards/*.jsonl, agents' proposals,
#      crawl/TASK-city-card.md); a card is taken only if every fact has a source and a quote;
#   3. stop.media - research/media-<short>.jsonl plus crawl/out/city-media/*.jsonl (licence, author, source required).
# Usage: python -I -X utf8 tools/enrich_stops.py
import glob, json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOURNEYS = {"karamzin-1789": ("karamzin-letters", "karamzin"), "goncharov-1852": ("goncharov-pallada", "goncharov"),
            "polo-1271": ("marco-polo", "polo"), "nikitin-1468": ("nikitin-khozhenie", "nikitin"),
            "clavijo-1403": ("clavijo-samarkand", "clavijo"),
            "homer-odyssey": ("homer-odyssey", "homer")}
ONLY = [x for x in os.environ.get("LTSGO_ONLY", "").split(",") if x]
_mp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kb", "staging", "_shared", "modern-names.json")
MODERN = json.load(open(_mp, encoding="utf-8")) if os.path.exists(_mp) else {"places": {}, "odyssey": {}}  # LTSGO_ONLY=polo-1271: only these journeys
norm = lambda s: " ".join((s or "").split())


def rd(path):
    if not os.path.exists(path):
        return []
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def thumb(page_url, file_url):
    m = re.search(r"commons\.wikimedia\.org/wiki/(File(?::|%3A)[^?#]+)", page_url or "")
    if m:
        name = urllib.parse.unquote(m.group(1)).split(":", 1)[1]
        return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=640"
    return file_url


SPLIT = re.compile(r'(?<=[.!?…])["»)]*\s+(?=[-–—«"(]*\s*[A-ZА-ЯЁ])')


def context(body_raw, off_norm, min_len=110, max_len=420):
    """(quote, paragraph number): the sentence around a normalised offset, widened by neighbours while it is short."""
    pos = 0
    for n, p in enumerate(body_raw.split("\n\n"), 1):
        par = norm(p)
        if not par:
            continue
        if off_norm < pos + len(par) + 1:
            off = off_norm - pos
            parts, cuts, last = [], [], 0
            for m in SPLIT.finditer(par):
                # "П. А. Тихменев", "т. е.", "г. Посьет": a one- or two-letter word before the dot is not a sentence end
                if re.search(r"(?:^|[\s(«\"])\w{1,2}[.]$", par[last:m.start()].rstrip('"»)')):
                    continue
                cuts.append((last, m.start())); last = m.end()
            cuts.append((last, len(par)))
            i = next(k for k, (x, y) in enumerate(cuts) if off < y or k == len(cuts) - 1)
            lo = hi = i
            while cuts[hi][1] - cuts[lo][0] < min_len and (lo > 0 or hi < len(cuts) - 1):
                if lo > 0:
                    lo -= 1
                if cuts[hi][1] - cuts[lo][0] < min_len and hi < len(cuts) - 1:
                    hi += 1
            x, y = cuts[lo][0], cuts[hi][1]
            if y - x > max_len:  # a very long sentence: keep a window around the mention, cut at spaces
                x2 = max(x, off - max_len // 2)
                x2 = par.find(" ", x2) + 1 if x2 > x else x
                y2 = min(y, x2 + max_len)
                y2 = par.rfind(" ", x2, y2) if y2 < y else y
                return ("… " if x2 > x else "") + par[x2:y2] + (" …" if y2 < y else ""), n
            return par[x:y], n
        pos += len(par) + 1
    return None, None


def city_ok(c):
    f = c.get("facts") or []
    return bool(c.get("summary_ru")) and f and all(x.get("text_ru") and x.get("source_url") and x.get("quote") for x in f) \
        and (not c.get("wiki_url") or "wikipedia.org" in c["wiki_url"])


def enrich(root=ROOT, only=None):
    cards = {}
    for path in sorted(glob.glob(os.path.join(root, "crawl", "out", "city-cards", "*.jsonl"))):
        for c in rd(path):
            if city_ok(c):
                cards[(c["book"], c["key"])] = c
    extra = [r for path in sorted(glob.glob(os.path.join(root, "crawl", "out", "city-media", "*.jsonl"))) for r in rd(path)]
    for jkey, (book, short) in JOURNEYS.items():
        if only and jkey != only:
            continue
        path = os.path.join(root, "proto", "map", "data", jkey + ".json")
        if not os.path.exists(path) or (ONLY and jkey not in ONLY):
            continue
        D = json.load(open(path, encoding="utf-8"))
        raw = {json.loads(x)["seq"]: json.loads(x)["body"] for x in open(os.path.join(root, "texts", book, "passages.jsonl"), encoding="utf-8")}
        nb = {k: norm(v) for k, v in raw.items()}

        # 1. people: quote and context
        links = [L for L in rd(os.path.join(root, "kb", "staging", book, "route", "mention_anchors.jsonl")) if L["anchor"] == "stop"]
        # hand fixes (route/mention_fix.json): «Л*» is Lenz at Dorpat and Weimar, not at Riga
        fx_path = os.path.join(root, "kb", "staging", book, "route", "mention_fix.json")
        fx = {k: v for k, v in (json.load(open(fx_path, encoding="utf-8")) if os.path.exists(fx_path) else {}).items() if not k.startswith("_")}
        idx = {}
        for i, s in enumerate(D["stops"]):
            idx.setdefault(s["key"], i)
        added = {}
        for ek, f in fx.items():
            gone = {idx[k] for k in f.get("drop", []) if k in idx}
            links = [L for L in links if not (L["entity_key"] == ek and L["anchor_index"] in gone)]
            for s in D["stops"]:
                if idx.get(s["key"]) in gone:
                    s["people"] = [p for p in s["people"] if p["key"] != ek]
            for a in f.get("add", []):
                off = nb.get(a["passage_seq"], "").find(a["surface"])  # anchor offsets count in the normalized text
                if off < 0 or a["stop"] not in idx:
                    print("mention_fix: not found", ek, a); continue
                links.append({"entity_key": ek, "passage_seq": a["passage_seq"], "offset": off, "surface": a["surface"],
                              "anchor": "stop", "anchor_index": idx[a["stop"]]})
                added.setdefault(idx[a["stop"]], []).append(ek)
        if added:
            ents = {e["key"]: e for e in rd(os.path.join(root, "kb", "staging", "_shared", "entities.jsonl"))}
            for i, eks in added.items():
                for ek in eks:
                    if ek in ents and ek not in [p["key"] for p in D["stops"][i]["people"]]:
                        e = ents[ek]
                        D["stops"][i]["people"].insert(0, {"key": ek, "name": e["name"].get("ru") or e["name"].get("en"), "wikidata": e.get("wikidata")})
        surf = {}
        for L in links:
            surf.setdefault(L["entity_key"], set()).add(L["surface"].lower())
        derived = lambda k, s: any(s.lower().startswith(b) and len(s) - len(b) > 3 for b in surf[k] if b != s.lower())
        best = {}
        for L in sorted(links, key=lambda x: (x["passage_seq"], x["offset"])):
            if derived(L["entity_key"], L["surface"]):
                continue
            k = (L["anchor_index"], L["entity_key"])
            cap = L["surface"][:1].isupper()
            if k not in best or (cap and not best[k][0]):
                best[k] = (cap, L)
        nq = 0
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import parallel  # a book in its original language: the person's lines come with the translation
        par = parallel.load(book)
        for i, s in enumerate(D["stops"]):
            keep = []
            for p in s["people"]:
                hit = best.get((i, p["key"]))
                if not hit:
                    continue  # only derived-word "mentions" here
                L = hit[1]
                body = nb.get(L["passage_seq"], "")
                if body[L["offset"]:L["offset"] + len(L["surface"])] == L["surface"]:
                    q, n = context(raw[L["passage_seq"]], L["offset"])
                    if q:
                        p["quote"], p["para"], p["surface"] = q, f"§ {L['passage_seq']}.{n}", L["surface"]
                        nq += 1
                        if par:
                            x = par.around(L["passage_seq"], n, p["key"])
                            if not x["named"]:
                                print("  the translation does not name", p["key"], x["para"])
                            p["quote"], p["para"] = x["orig"], x["para"]
                            p.update({"quote_tr": x["tr"], "quote_by": x["by"], "quote_lang": x["lang"]}, **({"audio": x["audio"]} if "audio" in x else {}))
                keep.append(p)
            s["people"] = keep

        # 2. city card of the year, 3. media
        media = {}
        rej = os.path.join(root, "crawl", "media-rejected.json")
        rejected = {x["page_url"] for x in json.load(open(rej, encoding="utf-8"))} if os.path.exists(rej) else set()
        for r in rd(os.path.join(root, "research", f"media-{short}.jsonl")) + [x for x in extra if x.get("book") == book]:
            lic = (r.get("licence") or "").strip()
            pk = r.get("place_wikidata") or ("name:" + r["place"] if r.get("place") else None)  # a stop without a Wikidata key is matched by its name
            if r.get("page_url") in rejected:  # pictures a person turned down: crawl/media-rejected.json
                continue
            if not lic or lic.lower() == "unknown" or not pk or not r.get("page_url") or not r.get("author"):
                continue
            m = {"src": thumb(r.get("page_url"), r.get("file_url")), "page": r.get("page_url"), "title": r.get("title"),
                 "author": r.get("author"), "year": r.get("year"), "licence": lic, "era": r.get("era"), "kind": r.get("kind"),
                 "institution": r.get("institution"), "note": r.get("notes")}
            lst = media.setdefault(pk, [])
            if m["src"] and m["page"] not in [x["page"] for x in lst]:
                lst.append(m)
        nc = nm = 0
        for s in D["stops"]:
            c = cards.get((book, s["key"]))
            if c:
                s["city"] = {k: c.get(k) for k in ("year", "kind_then", "state_then", "ruler_then", "population_then", "summary_ru", "wiki_url")}
                s["city"]["facts"] = [{k: f.get(k) for k in ("text_ru", "source_url", "source_title", "quote")} for f in c["facts"]]
                nc += 1
            ml = media.get(s.get("wikidata") or "name:" + s["name"], [])
            # up to 6 pictures of the time, then up to 3 photos of today (crawl/out/city-media/now-*.jsonl, era "now")
            s["media"] = [m for m in ml if m.get("era") != "now"][:6] + [m for m in ml if m.get("era") == "now"][:3]
            # today: the name of the place now and its country (kb/staging/_shared/modern-names.json, tools/modern_names.py)
            mn = (MODERN.get("hand", {}).get(jkey, {}).get(s["key"]) or
                  (MODERN["places"].get(s.get("wikidata")) if s.get("wikidata") else MODERN["odyssey"].get(s["key"])))
            if mn and mn.get("country"):
                # the stop's own name is already today's Russian name (Wikidata labels can be a municipality); Wikidata gives the country
                tn = mn["name"] if mn.get("approx") or mn.get("hand") else re.sub(r"\s*\([^)]*\)", "", s["name"]).strip()
                s["modern"] = {"name": tn, "country": mn["country"], "approx": bool(mn.get("approx")), "wiki": mn.get("wiki")}
            else:
                s.pop("modern", None)
            nm += bool(s["media"])
        # 4. a stop with no quotes of its own got the first quotes of its chapter (the schooner "Vostok" at Amga):
        #    take instead the sentences of that chapter which name the place, nearest after its date line
        seen = {}
        for s in D["stops"]:
            for q in s.get("quotes") or []:
                seen[q] = seen.get(q, 0) + 1
        nfix = 0
        for s in D["stops"]:
            if s.get("passages"):
                continue
            qs = s.get("quotes") or []
            words = [w for n in (s.get("name"), s.get("name_then")) if n for w in re.findall(r"[А-Яа-яЁёA-Za-z'-]{3,}", n)
                     if w.lower() not in ("река", "остров", "острова", "станция", "слобода", "залив", "бухта", "мыс", "рейд", "порт", "гавань", "город", "замок")]
            if not words:
                continue
            pat = re.compile(r"\b(" + "|".join(re.escape(w.lower().replace("ё", "е")[:max(3, len(w) - 2)]) for w in words) + r")\w{0,4}\b")
            own = [q for q in qs if pat.search(q.lower().replace("ё", "е"))]
            if own or not qs or seen.get(qs[0], 0) < 2:
                continue
            body = raw.get(s.get("passage"), "")
            sents = [x.strip() for p in body.split("\n\n") for x in re.split(r"(?<=[.!?])\s+(?=[А-ЯA-Z\"«])", " ".join(p.split()))]
            start = 0
            if s.get("date_in_text"):
                k = " ".join(body.split()).find(" ".join(s["date_in_text"].split()))
                if k >= 0:
                    acc = 0
                    for start, x in enumerate(sents):
                        acc = " ".join(body.split()).find(x, acc)
                        if acc >= k:
                            break
            hits = [x for x in sents[start:] + sents[:start] if pat.search(x.lower().replace("ё", "е")) and 50 < len(x) < 600 and x.count(" -- ") < 3]
            # a stop of an old text (Nikitin: «Колязин», «Углеч») may not match today's name: keep the anchor sentence then
            s["quotes"] = hits[:2] or [q for q in qs if s.get("date_in_text") and " ".join(s["date_in_text"].split()) in " ".join(q.split())] or qs[:1]
            nfix += 1
        print(jkey, "stops given their own sentences instead of the chapter's first quotes:", nfix)
        # legs made of several transports (London -> Portsmouth by rail, then the frigate): kb/staging/<book>/route/leg_parts.json
        lp_path = f"{ROOT}/kb/staging/{book}/route/leg_parts.json"
        LP = json.load(open(lp_path, encoding="utf-8")) if os.path.exists(lp_path) else {}
        keys = {x["key"]: x for x in D["stops"]}
        for s in D["stops"]:
            s.pop("leg_parts", None)
            parts = [{"tr": p["tr"], "until": [keys[p["to"]]["lon"], keys[p["to"]]["lat"]]} for p in LP.get(s["key"], []) if p.get("to") in keys]
            if parts and s.get("leg"):
                s["leg_parts"] = parts
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import fix_legs  # roads in full detail, boats on rivers and lakes, the book's leg_fix.json
        fix_legs.apply(D, book)
        # 5. inns, hotels, coffee houses of the book at this stop and what became of them (crawl/out/inns/<book>.jsonl,
        #    tools/build_inns.py; proposals, the book's words checked); shown on the place page
        inns = rd(os.path.join(root, "crawl", "out", "inns", book + ".jsonl"))
        TODAY = ("fate", "then_address", "then_approx", "today_what", "today_address", "wiki", "note", "status", "unverified")
        for s in D["stops"]:
            s.pop("inns", None)
        first = {}
        for s in D["stops"]:
            first.setdefault(s["key"], s)
        ni = 0
        for r in inns:
            s = first.get(r.get("stop"))
            if not s:
                continue
            t = r.get("today") or {}
            s.setdefault("inns", []).append({
                "name": r.get("name_text") or None, "name_full": r.get("name"), "kind": r.get("kind"), "use": r.get("use"),
                "quote": r.get("quote"), "para": r.get("para"), "hint": r.get("hint"),
                "today": ({k: t[k] for k in TODAY if t.get(k) not in (None, "", [])} | {"sources": [{"url": x["url"], "quote": x["quote"]} for x in t.get("sources", [])]}) if t else None})
            ni += 1
        print("  inns:", ni, "at", sum(1 for s in D["stops"] if s.get("inns")), "stops")
        json.dump(D, open(path, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
        print(jkey, "stops", len(D["stops"]), "people quotes", nq, "city cards", nc, "with media", nm)


if __name__ == "__main__":
    import sys
    enrich(only=sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None)
