"""Homer's Odyssey -> the staging files the map engine reads (the same shape as the Karamzin / Goncharov books).

Usage: py -3 -X utf8 tools/odyssey_stage.py
In:  kb/staging/homer-odyssey/stops.hand.json  stops in the order Odysseus went, § = book.verse of the Greek text
     kb/staging/homer-odyssey/passages.hand.json    passages read at each stop, translations of the short Greek anchors
     texts/homer-odyssey/passages.jsonl (Greek, one verse per block), passages.ru.jsonl (Zhukovsky, same numbering)
Out: kb/staging/homer-odyssey/merged/stops.jsonl, quotes.jsonl, mentions.jsonl; route/waypoints.jsonl;
     route/mention_fix.json (people of books 1-8: the engine ties a mention to the nearest preceding stop *in the text*,
     but the wanderings are told in books 9-12, so everything in books 1-8 would come before the "first" stop);
     route/leg_fix.json (an ancient ship, a raft, not a frigate);
     kb/staging/_shared/entities.jsonl - the places and people of the poem are appended once (key not yet there).
Every anchor and quote is checked against the text: a miss stops the script.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parallel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK, JKEY = "homer-odyssey", "homer-odyssey"
ST = os.path.join(ROOT, "kb", "staging", BOOK)
norm = lambda s: " ".join((s or "").split())

# people: Greek stems -> every inflected form found in the text is a "surface" (whole word)
PEOPLE = {
    "odysseus": ("Одиссей", "Odysseus", r"Ὀδυσ{1,2}[εῆ]\w*", "Q47231"),
    "penelope": ("Пенелопа", "Penelope", r"Πηνελόπει\w*", "Q165769"),
    "telemachus": ("Телемах", "Telemachus", r"Τηλέμαχ\w*", "Q192482"),
    "athena": ("Афина", "Athena", r"(?:Ἀθήν[ηῃη]\w*|Ἀθηναί\w*|Παλλὰς)", "Q37122"),
    "poseidon": ("Посейдон", "Poseidon", r"Ποσειδ\w+", "Q41127"),
    "polyphemus": ("Полифем", "Polyphemus", r"(?:Πολύφημ\w*|Κύκλωψ|Κύκλωπα|Κύκλωπος|Κύκλωπι|Κύκλωπ(?=ʼ))", "Q193567"),
    "circe": ("Цирцея (Кирка)", "Circe", r"Κίρκ\w*", "Q187602"),
    "calypso": ("Калипсо", "Calypso", r"Καλυψ\w*", "Q48961"),
    "nausicaa": ("Навсикая", "Nausicaa", r"Ναυσικά\w*", "Q135224"),
    "alcinous": ("Алкиной", "Alcinous", r"Ἀλκίνο\w*", "Q496595"),
    "eumaeus": ("Евмей", "Eumaeus", r"Εὔμαι\w*", "Q1333846"),
    "aeolus": ("Эол", "Aeolus", r"Αἴολ\w*", "Q4532166"),
    "tiresias": ("Тиресий", "Tiresias", r"Τειρεσί\w*", "Q656881"),
    "laertes": ("Лаэрт", "Laertes", r"Λαέρτ\w*", "Q748296"),
    "hermes": ("Гермес", "Hermes", r"(?:Ἑρμεί\w*|Ἑρμῆ\w*|Ἑρμέ\w*)", "Q41484"),
    "arete": ("Арета", "Arete", r"Ἀρήτ\w*", "Q3622209"),
}
# a person in books 1-8 is put at the stop where that part of the poem happens (Ithaca, Ogygia, Scheria);
# books 1-4 (Telemachus at Ithaca, Pylos, Sparta) are not on Odysseus' way: only Ithaca is a stop of his
BOOK_STOP = {1: "ithaca-palace", 2: "ithaca-palace", 4: "ithaca-palace", 5: "ogygia", 6: "scheria", 7: "scheria", 8: "scheria"}


def rd(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []


def wr(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# who proposed an identification: crawl/out/odyssey-geo.json has it in English
# the marker of the leg (img/markers, tools/build_markers.py) by what happens in the poem; every other sea leg - "greek"
MARK = {
    "lotophagi": "greek-storm",           # 9.67-83 the gale of Zeus tears the sails, nine days adrift
    "aeolia#2": "greek-storm",            # 10.47-55 the winds let out of the bag
    "scylla-charybdis#2": "wreck",        # 12.420-430 on the keel and the mast
    "ogygia": "wreck",                    # 12.447-448
    "scheria": "raft",                    # 5.252-261
    "ithaca-phorcys": "greek-sleep",      # 13.73-80 the Phaeacians row, he sleeps
}
MARK_STOP = {"sirens": "greek-sirens"}    # 12.169-179 tied to the mast, the sail furled

# the poem itself turns back here (checked verse by verse); shown to the reader, or the line looks like a mistake
BACK = {
    "aeolia#2": ("Итака была уже видна, но Одиссей заснул, а спутники развязали мех с ветрами. Буря унесла корабли обратно к Эолу.", "§ 10.28–55"),
    "aeaea#2": ("Из царства мёртвых корабль идёт обратно к Цирцее: похоронить оставленного там Эльпенора и узнать дальнейший путь.", "§ 12.1–27"),
    "scylla-charybdis#2": ("За съеденных быков Гелиоса Зевс разбил корабль молнией. Одиссея на обломках южный ветер Нот за ночь отнёс назад к Харибде.", "§ 12.415–430"),
}

WHO = {
    "unnamed authors of 'northern Atlantic' theory": "авторы «атлантической» теории", "Felice Vinci": "Феличе Винчи",
    "Wikipedia (identification of the lake near Ismarus)": "Википедия", "ru Wikipedia": "Википедия",
    "tradition cited on Djerba page": "традиция", "ru Wikipedia (ancient tradition)": "античная традиция", "Herodotus": "Геродот",
    "Tim Severin": "Тим Северин", "the Obregons, 'Odysseus Airborne'": "супруги Обрегон", "the Obregons": "супруги Обрегон",
    "Pseudo-Scylax": "Псевдо-Скилак", "ru Wikipedia ('по другим сведениям')": "«по другим сведениям»",
    "Thucydides and standard ancient identification": "Фукидид и античная традиция", "Victor Bérard": "Виктор Берар",
    "Ernle Bradford": "Эрнл Брэдфорд", "Samuel Butler": "Сэмюэл Батлер", "Callimachus, Virgil (Hesiodic Cyclopes)": "Каллимах, Вергилий",
    "Ovid (cited ru Wikipedia)": "Овидий", "Strabo (Lipara per Aeolia article)": "Страбон",
    "Strabo (reports a tradition); Victor Bérard": "Страбон, Виктор Берар", "Polybius (rationalising)": "Полибий", "Michel Gall": "Мишель Галль",
    "Pliny the Elder": "Плиний Старший", "Angelo Paratico (modern historian)": "историк Анджело Паратико",
    "geographers cited by ru Wikipedia": "географы", "Theopompus (cited ru Wikipedia)": "Феопомп", "Crates (cited ru Wikipedia)": "Кратет",
    "tradition cited on Aeaea page": "традиция", "ancient tradition cited by ru Wikipedia": "античная традиция", "Robert Graves": "Роберт Грейвс",
    "Fernando Jaume": "Фернандо Хауме", "Ioannis Kakridis; Aea of Colchis tradition": "Иоаннис Какридис", "Apollonius of Rhodes": "Аполлоний Родосский",
    "Henriette Mertz": "Генриетта Мерц", "Romans; Hyginus (Fabulae) for Odysseus": "римские авторы, Гигин", "Hyginus": "Гигин",
    "Pausanias; Sotirios Dakaris; Tim Severin": "Павсаний, Сотириос Дакарис, Тим Северин", "en Wikipedia Nekromanteion": "Википедия", "Strabo": "Страбон",
    "Charles-Joseph de Grave": "Шарль-Жозеф де Граве", "Enrico Mattievich": "Энрико Маттиевич", "Joseph Addison": "Джозеф Аддисон",
    "varying accounts": "разные авторы", "various authorities": "разные авторы", "Polybius": "Полибий", "Virgil, Aeneid III": "Вергилий, «Энеида», III",
    "ancient authors cited by ru Wikipedia": "античные авторы", "ru Wikipedia (association)": "Википедия", "Euhemerus, Callimachus": "Евгемер, Каллимах",
    "en Wikipedia Gavdos": "Википедия", "Strabo, Plutarch": "Страбон, Плутарх", "modern Greek tradition; old maps": "новогреческая традиция, старые карты",
    "Apollonius of Rhodes (ru Wikipedia)": "Аполлоний Родосский", "Plutarch, O'Flaherty (ru Wikipedia)": "Плутарх, О’Флаэрти",
    "local tradition (ru Wikipedia)": "местная традиция", "Thucydides": "Фукидид", "unnamed scholars (en Scheria)": "неназванные исследователи",
    "Robert Bittlestone (with Diggle and Underhill); earlier Volteras 1903": "Роберт Биттлстоун; раньше — Вольтерас, 1903",
    "Bittlestone, Diggle, Underhill (2003 onward)": "Биттлстоун, Диггл, Андерхилл", "Wilhelm Dörpfeld (1927)": "Вильгельм Дёрпфельд, 1927",
    "Strabo (ambiguous)": "Страбон, неоднозначно", "William Gell (1807)": "Уильям Гелл, 1807", "William Leake (1835)": "Уильям Лик, 1835",
    "Thanasis Papadopoulos and Litsa Kontorli-Papadopoulou (Ioannina)": "Танасис Пападопулос и Лица Конторли-Пападопулу",
    "Putman Cramer and Metaxas": "Путман Крамер и Метаксас", "C. H. Goekoop (1990)": "К. Х. Гукоп, 1990", "Athenagoras Eleutheriou": "Афинагор Элефтериу",
    "Theophile Cailleux (1878)": "Теофиль Кайё, 1878", "Manolis Koutlis": "Манолис Кутлис", "Eratosthenes (reported by Strabo)": "Эратосфен, по Страбону",
}
GEO_KEY = {"ithaca-phorcys": "ithaca", "eumaeus": None, "ithaca-palace": "ithaca", "ithaca-coast": None}


def versions(geo, key):
    """«Где ещё искали» for the note: other identifications with who proposed them (crawl/out/odyssey-geo.json,
    agent's proposals; every quote was checked against the Wikipedia page)."""
    g = geo.get(GEO_KEY.get(key, key)) if GEO_KEY.get(key, key) else None
    if not g:
        return ""
    seen, out = set(), []
    for v in g["versions"]:
        name = v["place_ru"].split(" (")[0]
        if name.lower() in seen or name.lower() in g["main"]["place_ru"].lower():
            continue
        seen.add(name.lower())
        out.append(f"{v['place_ru']} — {WHO[v['who']]}")
    return " Где ещё искали (Википедия): " + "; ".join(out[:8]) + "." if out else ""


def main():
    H = json.load(open(os.path.join(ST, "stops.hand.json"), encoding="utf-8"))
    HP = json.load(open(os.path.join(ST, "passages.hand.json"), encoding="utf-8"))
    par = parallel.load(BOOK)
    gp = os.path.join(ROOT, "crawl", "out", "odyssey-geo.json")
    geo = {x["key"]: x for x in json.load(open(gp, encoding="utf-8"))["stops"]} if os.path.exists(gp) else {}
    g = {p["seq"]: p["body"].split("\n\n") for p in rd(os.path.join(ROOT, "texts", BOOK, "passages.jsonl"))}
    bad = 0
    stops, quotes, ents, seen_v = [], [], {}, set()
    for n, s in enumerate(H["stops"], 1):
        v = g[s["seq"]][s["verse"] - 1]
        if s["anchor"] not in v:
            print("anchor not in verse", s["key"], s["seq"], s["verse"]); bad += 1
        if stops and any(x["place_key"] == s["key"] for x in stops):
            seen_v.add(s["key"])  # versions only at the first visit
        tr = s.get("transport")
        stops.append({"journey_key": JKEY, "seq_hint": n, "place_key": s["key"], "arrived": None, "departed": None,
                      "calendar": None, "date_precision": None, "date_in_text": s["anchor"], "date_in_text_tr": HP["anchors_ru"][str(n)],
                      "transport_in": ("корабль" if not tr or "корабль" in tr else tr),  # Troy: he leaves by ship
                      "passage_from": s["seq"], "passage_to": s["seq"], "kind": s["kind"], "status": "book_only",
                      "note": s["note"] + " Время: " + s["when"] + "." + (versions(geo, s["key"]) if s["key"] not in seen_v else ""), "verse": f"§ {s['seq']}.{s['verse']}"})
        # what is read at the stop: whole passages, Zhukovsky's verses with the Greek beside them and the place in the recording
        for b, a, z, title in HP["stops"][str(n)]:
            x = par.passage(b, a, z)
            quotes.append({"passage_seq": s["seq"], "text": x["tr"], "stop_ref": s["key"], "entity_keys": [s["key"]], "tags": ["ru", x["para"]],
                           "quote_ok": True, "lang": "ru", "stop_seq": n, "parallel": {"title": title, **x}})
        ents.setdefault(s["key"], {"key": s["key"], "kind": "place", "wikidata": None, "name": {"ru": s["ru"], "en": s["en"]},
                                   "names_then": [], "parent_key": None, "lat": s["lat"], "lon": s["lon"],
                                   "geo_precision": "approx" if s["approx"] else "site", "approx": s["approx"],
                                   "born": None, "died": None, "starts": None, "ends": None, "preservation": None,
                                   "status": "unverified" if s["approx"] else "verified_wiki", "meta": {"myth": s["approx"]},
                                   "created_by": "claude:odyssey-check"})
    wps = []
    for w, w_ru in zip(H["waypoints"], HP["waypoints_ru"]):
        if norm(w["quote"]) not in norm(" ".join(g[w["seq"]])):
            print("waypoint quote not found", w["quote"]); bad += 1
        wps.append({"journey_key": JKEY, "passage_seq": w["seq"], "quote": w["quote"], "quote_tr": w_ru, "lat": w["lat"], "lon": w["lon"],
                    "lat_only": False, "lon_only": False, "date": None, "date_precision": None, "calendar": None,
                    "kind": "place", "winds": [], "status": "book_only", "note": w["note"]})
    # people: every inflected form in the text
    mentions, forms = [], {}
    for k, (ru, en, pat, q) in PEOPLE.items():
        rx = re.compile(r"(?<!\w)" + pat)
        for seq, lines in g.items():
            for f in sorted({m.group(0) for m in rx.finditer(" ".join(lines))}):
                mentions.append({"passage_seq": seq, "entity_key": k, "surface": f})
                forms.setdefault(k, set()).add(f)
        ents.setdefault(k, {"key": k, "kind": "person", "wikidata": q, "name": {"ru": ru, "en": en}, "names_then": [],
                            "parent_key": None, "lat": None, "lon": None, "geo_precision": None, "born": None, "died": None,
                            "starts": None, "ends": None, "preservation": None, "status": "book_only", "meta": {"myth": True},
                            "created_by": "claude:odyssey-check"})
    # Athens the city (7.80 «εὐρυάγυιαν Ἀθήνην») is not Athena: drop that form there
    mentions = [m for m in mentions if not (m["entity_key"] == "athena" and m["passage_seq"] == 7 and m["surface"] == "Ἀθήνην")]
    # people of books 1-8 -> the stop of that part of the poem, at their first verse in the book
    fix = {"_note": "people of books 1-8 put at the stop of that part of the poem (the engine anchors by text order)"}
    keys = {s["key"] for s in H["stops"]}
    for m in mentions:
        st = BOOK_STOP.get(m["passage_seq"])
        if not st or st not in keys:
            continue
        add = fix.setdefault(m["entity_key"], {"add": []})["add"]
        if not any(a["passage_seq"] == m["passage_seq"] for a in add) and len(add) < 3:
            add.append({"passage_seq": m["passage_seq"], "surface": m["surface"], "stop": st})
    legs = {"journey": JKEY, "note": "An ancient ship (a black ship with a mast and oars), not a frigate; a raft from Ogygia.",
            "legs": {}}
    seen = {}
    for i, s in enumerate(H["stops"][1:], 1):
        tr = s.get("transport") or ""
        seen[s["key"]] = seen.get(s["key"], 0) + 1
        if "пешком" in tr:
            continue
        legs["legs"][s["key"] + (f"#{seen[s['key']]}" if seen[s["key"]] > 1 else "")] = {"vessel": "boat" if ("плот" in tr or "обломк" in tr) else "ship", "transport_text": tr,
                                  "note": "Odyssey: " + s["when"]}
    wr(os.path.join(ST, "merged", "stops.jsonl"), stops)
    wr(os.path.join(ST, "merged", "quotes.jsonl"), quotes)
    wr(os.path.join(ST, "merged", "mentions.jsonl"), mentions)
    wr(os.path.join(ST, "route", "waypoints.jsonl"), wps)
    json.dump(fix, open(os.path.join(ST, "route", "mention_fix.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    for k, x in legs["legs"].items():
        x["mark"] = MARK.get(k, "greek")
        if k in MARK_STOP:
            x["mark_stop"] = MARK_STOP[k]
    for k, (t, p) in BACK.items():
        legs["legs"][k]["back"] = {"text": t, "para": p}
    json.dump(legs, open(os.path.join(ST, "route", "leg_fix.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    # shared entities: append the ones not there yet
    ep = os.path.join(ROOT, "kb", "staging", "_shared", "entities.jsonl")
    have = {e["key"] for e in rd(ep)}
    new = [e for k, e in ents.items() if k not in have]
    with open(ep, "a", encoding="utf-8", newline="\n") as f:
        for e in new:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print("stops", len(stops), "waypoints", len(wps), "mentions", len(mentions), "new entities", len(new), "errors", bad)
    for k, f in forms.items():
        print(" ", k, len(f), "forms:", " ".join(sorted(f))[:120])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
