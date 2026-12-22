# Post-step for proto/map/data/<journey>.json (run after tools/enrich_stops.py, or alone):
#   stop.on_way - what the book says about the leg that ends at this stop: paragraphs that stand in the text between
#   the previous stop and this one, picked by words of the road or the sea (storm, calm, wind, fog, horses, versts).
#   Every excerpt is a verbatim run of whole sentences with its "§ chapter.paragraph"; nothing is written by a model.
#   The place of a stop in the text is found by its own quotes, so a stop without a found quote gives no excerpts.
#   Agents' proposals in crawl/out/legs/<journey>.jsonl come on top: "add" (para + verbatim text, checked against the
#   paragraph, else thrown out) and "drop" (a program pick that is not about the way). Proposals go first, then what is left
#   of the program's picks, in book order, at most CAP per leg.
# Usage: python -I -X utf8 tools/enrich_legs.py
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOURNEYS = {"karamzin-1789": "karamzin-letters", "goncharov-1852": "goncharov-pallada", "polo-1271": "marco-polo", "nikitin-1468": "nikitin-khozhenie",
            "clavijo-1403": "clavijo-samarkand",
            "homer-odyssey": "homer-odyssey"}
ONLY = [x for x in os.environ.get("LTSGO_ONLY", "").split(",") if x]  # LTSGO_ONLY=polo-1271: only these journeys
norm = lambda s: " ".join((s or "").split())
SPLIT = re.compile(r'(?<=[.!?…"»)])\s+(?=[-–—«"(]*\s*[A-ZА-ЯЁ])')  # the closing quote stays with its sentence
STRONG = re.compile(r"шторм|бур[яюеи]\b|буря|ураган|шквал|тайфун|качк|качал|штил|туман|гроз[аыу]\b|крушени|мел[ьи]\b|риф|"
                    r"опрокин|сломал|разбойник|заблуди|метел|мороз", re.I)
SEA = re.compile(r"ветер|ветр|волн|зыб|пассат|экватор|парус|якор|океан|мор[ея]\b|морем|плавани|плыли|узл|риф[аы]? брать|"
                 r"снялись|широт|долгот|палуб|вахт|мачт", re.I)
LAND = re.compile(r"дорог|ехал|верст|станци|лошад|ямщик|коляск|почт|ночева|переправ|лодк|рек[аиуой]|гор[аыу]\b|лес|мил[ьи]\b|"
                  r"трактир|постоял|повозк|нарт|олен", re.I)
MAX_SPAN, MAX_LEN, TOP, TAIL, CAP = 700, 720, 4, 45, 5  # the way itself stands right before the arrival, the stay before it


def excerpt(par):
    if len(par) <= MAX_LEN:
        return par
    ss = SPLIT.split(par)
    sc = [3 * len(STRONG.findall(s)) + len(SEA.findall(s)) + len(LAND.findall(s)) for s in ss]
    k = max(range(len(ss)), key=lambda i: sc[i])
    a = b = k
    while True:  # widen by whole neighbouring sentences while it fits
        grew = False
        if b + 1 < len(ss) and len(" ".join(ss[a:b + 2])) <= MAX_LEN: b += 1; grew = True
        if a > 0 and len(" ".join(ss[a - 1:b + 1])) <= MAX_LEN: a -= 1; grew = True
        if not grew: break
    return " ".join(ss[a:b + 1])


def enrich(only=None):
    for jkey, book in JOURNEYS.items():
        if only and jkey != only:
            continue
        path = f"{ROOT}/proto/map/data/{jkey}.json"
        if not os.path.exists(path) or (ONLY and jkey not in ONLY):
            continue
        D = json.load(open(path, encoding="utf-8"))
        P = {}
        for line in open(f"{ROOT}/texts/{book}/passages.jsonl", encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                P[r["seq"]] = (r.get("heading") or "", [norm(p) for p in r["body"].split("\n\n")])
        seqs = sorted(P)

        def anchor(s):
            seq = s.get("passage")
            if seq not in P:
                return None
            qs = [norm(q) for q in (s.get("quotes") or [])] + [norm(x.get("quote")) for x in (s.get("people") or []) if x.get("quote")]
            if s.get("date_in_text"): qs.append(norm(s["date_in_text"]))
            hit = [n for n, par in enumerate(P[seq][1], 1) if par and any(q and q in par for q in qs)]
            return (seq, min(hit), max(hit)) if hit else None

        prop, bad = {}, 0
        pf = f"{ROOT}/crawl/out/legs/{jkey}.jsonl"
        for line in (open(pf, encoding="utf-8") if os.path.exists(pf) else []):
            if not line.strip(): continue
            r = json.loads(line); i = r.get("to_index")
            m = re.match(r"§ (\d+)\.(\d+)$", r.get("para") or "")
            if not (isinstance(i, int) and 0 < i < len(D["stops"]) and D["stops"][i]["key"] == r.get("to_key") and m):
                bad += 1; continue
            seq, n = int(m.group(1)), int(m.group(2))
            if r.get("action") == "add":
                t = norm(r.get("text"))
                if seq in P and 0 < n <= len(P[seq][1]) and t and t in P[seq][1][n - 1] and len(t) <= MAX_LEN + 80:
                    prop.setdefault(i, {"add": [], "drop": set()})["add"].append((seq, n, t, r.get("why")))
                else: bad += 1
            elif r.get("action") == "drop":
                prop.setdefault(i, {"add": [], "drop": set()})["drop"].add(r["para"])
        A = [anchor(s) for s in D["stops"]]
        n_legs = n_ex = 0
        if bad: print(jkey, "proposals thrown out (key, paragraph or text does not match):", bad)
        for i, s in enumerate(D["stops"]):
            s.pop("on_way", None)
            pr = prop.get(i)
            mine = [{"text": t, "para": f"§ {q}.{n}", "heading": P[q][0], "why": w, "by": "agent", "_o": (q, n)} for q, n, t, w in sorted(pr["add"])] if pr else []
            def done(ow):
                nonlocal n_legs, n_ex
                have = {e["para"] for e in mine}
                ow = mine + [e for e in ow if e["para"] not in have and not (pr and e["para"] in pr["drop"])][:max(0, CAP - len(mine))]
                ow.sort(key=lambda e: e["_o"])
                for e in ow: e.pop("_o")
                if ow:
                    s["on_way"] = ow; n_legs += 1; n_ex += len(ow)
            if i == 0 or not A[i - 1] or not A[i]:
                done([]); continue
            (s0, _, hi), (s1, lo, _) = A[i - 1], A[i]
            if (s0, hi) >= (s1, lo):
                done([]); continue
            cand = []
            for seq in seqs:
                if s0 <= seq <= s1:
                    for n, par in enumerate(P[seq][1], 1):
                        if (s0, hi) < (seq, n) < (s1, lo) and len(par) >= 140 and not (n <= 2 and par.count(' -- ') >= 4):  # not the chapter summary
                            cand.append((seq, n, par))
            if not cand or len(cand) > MAX_SPAN:
                done([]); continue
            cand = cand[-TAIL:]
            W = SEA if s.get("transport") == "water" else LAND
            scored = [(3 * len(STRONG.findall(p)) + min(4, len(W.findall(p))), k) for k, (_, _, p) in enumerate(cand)]
            best = sorted([x for x in scored if x[0] >= 3], key=lambda x: (-x[0], x[1]))[:TOP]
            pick = sorted(k for _, k in best)
            done([{"text": excerpt(cand[k][2]), "para": f"§ {cand[k][0]}.{cand[k][1]}", "heading": P[cand[k][0]][0], "_o": (cand[k][0], cand[k][1])} for k in pick])
        json.dump(D, open(path, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
        print(jkey, "stops with a place in the text", sum(bool(a) for a in A), "of", len(A), "| legs with excerpts", n_legs, "| excerpts", n_ex)


if __name__ == "__main__":
    import sys
    enrich(only=sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None)
