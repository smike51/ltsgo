"""Clavijo's diary (1403-1406): scans -> numbered text in Russian and Spanish, the same § in both.

In  texts/clavijo-samarkand/raw/
      srezn-1881-ocr.txt     Sreznevsky's edition (Russian on top of the page, the Spanish of 1782 below): Google OCR of the
                             Commons scan through ocr.wmcloud.org, "=== <book page>" before every page
      srezn-1881-lines.json  line geometry of the archive.org scan: the red lines (paragraphs) are read from it
      1782-tesseract.txt, 1782-abbyy.txt   two scans of the Madrid edition of 1782 (archive.org)
    chapters.json            headings of the 152 chapters (Sreznevsky's own list, pp. 447-452)
    fixes.ru.json            OCR errors mended by hand or by agents: [{"p": "12.3", "wrong", "right"}]
Out passages.jsonl (Russian, spelling of today), passages.es.jsonl (Spanish), text.txt, text.es.txt

Spanish: every word is voted by three independent readings (1881, two of 1782); without a majority the 1782 tesseract word stays.
Usage: py -3 -I -X utf8 tools/clavijo_text.py
"""
import glob, difflib, json, os, re, statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "texts", "clavijo-samarkand")
RAW = os.path.join(D, "raw")
rd = lambda p: open(p, encoding="utf-8").read()
CYR, LAT = re.compile("[А-Яа-яЁёѢѣІіѲѳѴѵ]"), re.compile("[A-Za-zÀ-ÿ]")
MIX = str.maketrans("ABCEHKMOPTXaceopxyu", "АВСЕНКМОРТХасеорхуи")
VAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman(n):
    out = ""
    for v, s in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += s; n -= v
    return out


# ---------- spelling of today ----------
WORDS = {"ея": "ее", "нея": "нее", "онѣ": "они", "однѣ": "одни", "однѣхъ": "одних", "однѣмъ": "одним", "однѣми": "одними", "сей": "сей",
         "чтобъ": "чтоб", "итти": "идти", "прійдти": "прийти", "придти": "прийти", "нѣтъ": "нет", "ихъ": "их", "самаго": "самого", "однаго": "одного"}
NIYA = r"(древн|послѣдн|верхн|нижн|средн|сосѣдн|передн|задн|внутренн|крайн|лѣтн|зимн|домашн|здѣшн|тамошн|вечерн|утренн|син|давн|прежн|внѣшн|всякаго рода)ія$"


def modern_word(w):
    low = w.lower()
    if low in WORDS:
        r = WORDS[low]
        return r.capitalize() if w[:1].isupper() else r
    x = re.sub(NIYA, r"\1ие", w, flags=re.I)
    x = re.sub(r"([кгхшщчж])ія$", r"\1ие", x)
    x = re.sub(r"([кгхшщчж])ія(ся)$", r"\1ие\2", x)
    x = re.sub(r"ыя(ся)?$", r"ые\1", x)
    x = re.sub(r"([шщчжц])аго(ся)?$", r"\1его\2", x) if not re.search(r"(больш|чуж)аго$", x) else re.sub(r"аго$", "ого", x)
    x = re.sub(r"(?<=[бвгдзклмнпрстфх])аго(ся)?$", r"ого\1", x) if x.lower() not in ("благо", "много") else x
    x = re.sub(r"(?<=[нщш])яго(ся)?$", r"его\1", x)
    x = re.sub(r"[Ъъ]$", "", x)
    x = x.translate(str.maketrans("ѣѢіІѳѲѵѴѢ", "еЕиИфФиИЕ"))
    x = re.sub(r"^([Рр]а|[Вв]о|[Ии]|[Рр]о|[Нн]и)з(?=[кпстфхцчшщ])", r"\1с", x) if x.lower() not in ("изстари", "изтари") else "исстари"
    x = re.sub(r"^([Бб]е|[Чч]ере|[Чч]ре)з(?=[кпстфхцчшщ])", r"\1с", x)
    x = re.sub(r"(?<=[бвгджзклмнпрстфхцчшщ])ъ(?=[аоуиыэ])", "", x)
    return x


def modern(t):
    t = re.sub(r"[A-Za-zА-Яа-яЁёѢѣІіѲѳѴѵ]+", lambda m: modern_word(m[0].translate(MIX) if CYR.search(m[0]) else m[0]), t)
    return re.sub(r"\s+([,.;:!?])", r"\1", t)


# ---------- pages: Russian lines, Spanish lines, paragraph starts ----------
def pages():
    out, cur = {}, None
    for l in rd(os.path.join(RAW, "srezn-1881-ocr.txt")).split("\n"):
        m = re.match(r"=== (\d+)$", l)
        if m:
            cur = out.setdefault(int(m[1]), [])
        elif cur is not None and l.strip():
            cur.append(l.strip())
    return out


def second(a, b):
    """Google's line a and tesseract's line b of the same print: a final hard sign read by tesseract wins over Google's soft one."""
    x, y = a.split(), b.replace("'", "").split()
    k = lambda w: re.sub(r"[ьъ]$", "", re.sub(r"[^а-яѣі]", "", w.lower()).replace("ѣ", "").replace("ф", ""))
    sm = difflib.SequenceMatcher(None, [k(w) for w in x], [k(w) for w in y], False)
    for bl in sm.get_matching_blocks():
        for q in range(bl.size):
            u, v = x[bl.a + q], y[bl.b + q]
            if re.search(r"ь\W*$", u) and re.search(r"ъ\W*$", v):
                x[bl.a + q] = re.sub(r"ь(\W*)$", r"ъ\1", u)
    return " ".join(x)


def split_page(p, lines, geo):
    """-> [(is new paragraph, line)] for Russian and for Spanish; the running head is dropped"""
    g = [x for x in geo if x[2] - x[0] > 120]
    top = min((x[1] for x in g), default=0)
    head = [x for x in g if x[1] < top + 130 and (x[0] > 700 or re.search(r"\d", x[3]))]
    g = [x for x in g if x not in head]
    med = statistics.median(x[0] for x in g)
    ind = [100 < x[0] - med < 330 for x in g]
    ru, es, state = [], [], 0
    low = lambda z: re.sub(r"[^а-я]", "", z.lower().replace("ѣ", "е").replace("і", "и"))
    hd = low(" ".join(x[3] for x in head))
    for i, l in enumerate(lines):
        if len(l) < 60 and len(low(l)) > 3 and hd and difflib.SequenceMatcher(None, low(l), hd, False).ratio() > .6:
            continue  # the running head, wherever the OCR has put it
        c, a = len(CYR.findall(l)), len(LAT.findall(l))
        if i < 3 and (re.fullmatch(r"[\W\dIVX]*", l) or (l.upper() == l and c + a > 3) or (c + a and sum(ch.isupper() for ch in l) > .6 * (c + a))):
            continue
        if re.match(r"\W*[СC]?борник\w*\s+(П|II|11|И)", l) or re.fullmatch(r"[\W\d*]{1,6}", l):
            continue
        if state == 0 and a > 2 * c and a > 12:
            state = 1
        (es if state else ru).append(l)
    # the scan's lines and the OCR's lines are the same lines: align by likeness (Russian) or by order from the bottom (Spanish)
    n = len(g)
    fold = lambda s: re.sub(r"[^а-я]", "", s.lower().replace("ѣ", "е").replace("і", "и"))
    gi = [fold(x[3]) for x in g]
    starts, fixed, k = [], [], 0
    for l in ru:
        f = fold(l)
        best = max(range(k, min(n, k + 4)), key=lambda j: difflib.SequenceMatcher(None, f, gi[j], False).ratio(), default=None)
        ok = best is not None and difflib.SequenceMatcher(None, f, gi[best], False).ratio() > .45
        starts.append(ok and ind[best])
        fixed.append(second(l, g[best][3]) if ok else l)
        k = best + 1 if ok else k + 1
    m = n - len(es)
    est = [0 <= m + j < n and ind[m + j] and bool(re.match(r"\W*(E|É|Y|Á|A|O|[IVXLC]+\b|[A-ZÁÉ])", l)) for j, l in enumerate(es)]
    ru = fixed
    starts, est = [x or bool(NUM.match(l)) for x, l in zip(starts, ru)], [x or bool(NUM.match(l)) for x, l in zip(est, es)]
    return list(zip(starts, ru)), list(zip(est, es))


def glue(rows):
    """lines -> paragraphs (hyphenated words are joined)"""
    out = []
    for new, l, page in rows:
        if new or not out:
            out.append([page, l])
        elif re.search(r"[A-Za-zÀ-ÿА-Яа-яѢѣІіѲѳ][-¬]$", out[-1][1]):
            out[-1][1] = out[-1][1][:-1] + l
        else:
            out[-1][1] += " " + l
    return out


NUM = re.compile(r"^\W*((?:[IVXLCІХѴУШПЛСМНЬГТ1l|хОOДИЫсc0]|\.(?=[^\s])){1,11})\s*[.,]{1,2}\s+(?=1?[А-ЯA-ZÁÉІѢ«\[]|1 [a-z])")
TO_LAT = [("O", "C"), ("О", "C"), ("ШІ", "VIII"), ("Ш", "III"), ("П", "II"), ("Л", "L"), ("Ь", "L"), ("Г", "L"), ("Х", "X"), ("С", "C"), ("І", "I"), ("У", "V"), ("Ѵ", "V"), ("Т", "L"), ("М", "XI"), ("Н", "II"), ("1", "I"), ("l", "I"), ("|", "I")]


def num_of(s):
    for a, b in TO_LAT:
        s = s.replace(a, b)
    return s


# numbers the scan spoils beyond recognition: chapter -> page and the first words as read
BY_HAND = {50: (95, ("1.. Посланники", "1. E los dichos")), 51: (95, ("1. На другой день", "1.1. E otro dia")), 127: (314, ("CXXVIL",)), 150: (370, ("011. E desque",))}


def chapters_of(paras, heads):
    """Cut the paragraphs into chapters at the printed Roman numbers; the numbers go up one by one and stand on the page of the list."""
    out, cur, log, total = {1: []}, 1, [], len(heads)
    for page, p in paras:
        m = NUM.match(p)
        hand = [k for k, (pg, st) in BY_HAND.items() if pg == page and p.startswith(st) and k == cur + 1]
        if hand:
            cur = hand[0]
            out[cur] = [p[m.end():] if m else re.sub(r"^\S+\s+", "", p)]
            continue
        if m:
            t = num_of(m[1].upper().replace(".", ""))
            near = [k for k in range(cur + 1, total + 1) if abs(heads[k - 1]["page"] - page) <= 2]
            cand = [(difflib.SequenceMatcher(None, t, roman(k)).ratio() + (.35 if heads[k - 1]["page"] == page else 0) + (.12 if k == cur + 1 else -.05 * (k - cur - 1)), k) for k in near]
            if cand and (max(cand)[0] > .62 or (cur < total and heads[cur]["page"] == page and max(cand)[1] == cur + 1)):
                k = max(cand)[1]
                if k != cur + 1:
                    log.append(f"p. {page}: {roman(cur + 1)} missing before {m[1]} = {roman(k)}: {p[:60]}")
                cur = k
                out[cur] = [p[m.end():]]
                continue
            log.append(f"p. {page}: number? after {roman(cur)}: {p[:60]}")
        out[cur].append(p)
    return out, log


# ---------- Spanish: vote ----------
def clean1782(t):
    keep = []
    for l in t.split("\n"):
        l = " ".join(l.split())
        if re.search(r"tamorlan|tamorlán|TAMORL|Taiíor|Tam[oó]r", l, re.I) and len(l) < 48 and (re.search(r"\d", l) or l.upper() == l or re.search(r"vida|gran|del", l, re.I)) and not re.search(r"[,;]\s", l):
            continue
        l = re.sub(r"^[\dSsIlO]{1,2}\s?[\d5]?\s+(?=[a-záéíóúñA-Z¿(])", "", l) if re.match(r"^(\d|[SIl]\d|\d [05])", l) else l
        if len(l) < 4 or re.fullmatch(r"[\W\dA-Za-z]{1,6}", l):
            continue
        keep.append(l)
    s = "\n".join(keep)
    s = re.sub(r"[-¬*]\n", "", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", " ".join(s.split()))
    k, e = re.search(r"muerto al Emperador", s), re.search(r"Alcal. de Henares", s)  # the diary between the lives of Timur printed around it
    return s[k.start():e.end()] + "."


def spanish(paras):
    """paras of the 1881 page -> the same paragraphs with every word voted by three readings"""
    marks, words = [], []
    for i, p in enumerate(paras):
        p = re.sub(r"^\W*\d{2,3}\s*\.\s*", "", p)
        p = re.sub(r"\s*\[[^\]]{0,40}\]", "", p)
        p = re.sub(r"(?<=\s)\d{2,3}\s*\.\s+(?=[a-zñáéíóú])", "", p)
        marks.append(len(words))
        words += p.replace("|", " ").replace("[", "").replace("]", "").split()
    key = lambda w: re.sub(r"[^a-zñ]", "", w.lower().translate(str.maketrans("áéíóúàèìòùâêîôûäëïöü", "aeiouaeiouaeiouaeiou")))
    T, A = clean1782(rd(os.path.join(RAW, "1782-tesseract.txt"))).split(), clean1782(rd(os.path.join(RAW, "1782-abbyy.txt"))).split()

    def align(x, y):
        """index of x -> index of y for equal words; windows, so that 100 000 words take seconds"""
        kx, ky, res, j, i = [key(w) for w in x], [key(w) for w in y], {}, 0, 0
        while i < len(kx):
            a, b = kx[i:i + 1500], ky[max(0, j - 150):j + 2200]
            sm = difflib.SequenceMatcher(None, a, b, False)
            last = None
            for bl in sm.get_matching_blocks():
                if bl.size >= 2:
                    for q in range(bl.size):
                        if bl.a + q < 1200 or i + 1500 >= len(kx):
                            res[i + bl.a + q] = max(0, j - 150) + bl.b + q; last = (bl.a + q, bl.b + q)
            i += 1200
            j = max(0, j - 150) + (last[1] if last else 1200)
        return res
    ta, tg = align(T, A), align(T, words)
    gt = {v: k for k, v in tg.items()}
    out, stat = list(T), [0, 0, 0]
    # between two words that all three read alike the gap is voted when its length is the same
    pa = pg = pt = None
    for t in range(len(T) + 1):
        if t in ta and t in tg:
            if pt is not None and t - pt > 1 and ta[t] - pa == t - pt and tg[t] - pg == t - pt:
                for q in range(1, t - pt):
                    w = (T[pt + q], A[pa + q], words[pg + q]); k = [key(x) for x in w]
                    stat[0] += 1
                    if k[1] == k[2] != k[0]:
                        out[pt + q] = w[2]; stat[1] += 1
                    elif len(set(k)) == 3:
                        stat[2] += 1
            pt, pa, pg = t, ta[t], tg[t]
    cut = []
    for i, m in enumerate(marks):
        k = next((gt[m + d] - d for d in range(0, 40) if m + d in gt), None)
        cut.append(k)
    res = []
    known = [(i, c) for i, c in enumerate(cut) if c is not None]
    for n, (i, c) in enumerate(known):
        e = known[n + 1][1] if n + 1 < len(known) else len(T)
        res.append((i, " ".join(out[max(0, c):max(c, e)])))
    got = {i: x for i, x in res}
    print("Spanish: words", len(T), "doubtful", stat[0], "mended by the vote", stat[1], "three different", stat[2], "paragraph starts lost", sum(c is None for c in cut))
    return [got.get(i, "") for i in range(len(paras))]


def anchors():
    """{chapter: [(Russian words, the same words in Spanish)]} from the reading of the text (crawl/out/clavijo/pass-*.jsonl)"""
    A = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "crawl", "out", "clavijo", "pass-*.jsonl"))):
        for x in map(json.loads, filter(str.strip, open(f, encoding="utf-8"))):
            if x.get("q") and x.get("q_es"):
                A.setdefault(int(str(x["para"]).split(".")[0]), []).append((x["q"], x["q_es"]))
    return A


def pair(ru, es, marks=()):
    """Spanish text of a chapter cut so that each Russian paragraph has its Spanish one: by length, but never against the marks
    (words known to say the same in both languages)"""
    es = [x for x in es if x.strip()]
    flat = lambda t: " ".join(t.split())
    at_ru = [next((n for n, r in enumerate(ru) if flat(a) in flat(r)), None) for a, _ in marks]
    if len(ru) == len(es) and all(n is None or flat(b) in flat(es[n]) or not any(flat(b) in flat(x) for x in es) for n, (_, b) in zip(at_ru, marks)):
        return es, True
    text = flat(" ".join(es))
    known = [(n, text.find(flat(b))) for n, (_, b) in zip(at_ru, marks) if n is not None and text.count(flat(b)) == 1]
    sents = re.split(r"(?<=[.:;?,])\s+(?=[A-ZÉÁYEÉeéy])", text)
    lr = sum(map(len, ru)) or 1
    ends, pos = [], 0
    for x in sents:
        pos += len(x) + 1; ends.append(pos)
    pstart = set(); pos = 0
    for x in es:
        pos += len(flat(x)) + 1; pstart.add(pos)
    if len(sents) < len(ru):
        return [text] + [""] * (len(ru) - 1), False
    cuts, k, acc = [], 0, 0
    for n, r in enumerate(ru[:-1]):
        acc += len(r)
        g = acc / lr * len(text)
        lo = max([p for m, p in known if m <= n] or [-1])
        hi = min([p for m, p in known if m > n] or [len(text) + 1])
        ok = [q for q in range(k, len(sents) - (len(ru) - n - 1)) if lo < ends[q] <= hi] or list(range(k, len(sents) - (len(ru) - n - 1)))
        cost = lambda q: abs(ends[q] - g) - (400 if ends[q] in pstart else 0) + (0 if text[ends[q] - 2] in ".?" else 120 if text[ends[q] - 2] in ":;" else 300)
        best = min(ok, key=cost)
        cuts.append(best + 1); k = best + 1
    cuts = [0] + cuts + [len(sents)]
    return [" ".join(sents[a:b]) for a, b in zip(cuts, cuts[1:])], False


def main():
    heads = json.load(open(os.path.join(D, "chapters.json"), encoding="utf-8"))
    P, G = pages(), json.load(open(os.path.join(RAW, "srezn-1881-lines.json"), encoding="utf-8"))
    ru, es, where = [], [], []
    for p in range(2, 388):
        if p not in P:
            print("no page", p); continue
        r, e = split_page(p, P[p], G[str(p)])
        ru += [(*x, p) for x in r]; es += [(*x, p) for x in e]
    RU, log1 = chapters_of(glue(ru), heads)
    ES, log2 = chapters_of(glue(es), heads)
    for l in log1: print("ru:", l)
    for l in log2: print("es:", l)
    flat = [(k, n) for k in sorted(ES) for n in range(len(ES[k]))]
    voted = spanish([ES[k][n] for k, n in flat])
    EV = {}
    for (k, n), t in zip(flat, voted):
        t = re.sub(r"^\W*[IVXLC]{1,9}\s*\.\s+", "", t)
        EV.setdefault(k, []).append(re.sub(r"\bIl(?=[a-z])", "ll", t))
    fp = os.path.join(D, "fixes.ru.json")
    fixes = {}
    for f in json.load(open(fp, encoding="utf-8")) if os.path.exists(fp) else []:
        fixes.setdefault(f["p"], []).append(f)
    lost, uneven, R, E = [], [], [], []
    MARKS = anchors()
    for k in range(1, len(heads) + 1):
        if k not in RU:
            print("no chapter", roman(k)); continue
        seq = k  # § = the printed Roman number; the introduction is I
        body = [modern(x) for x in RU[k]]
        for n, t in enumerate(body, 1):
            for f in fixes.get(f"{seq}.{n}", []):
                if f["wrong"] in t:
                    t = t.replace(f["wrong"], f["right"])
                else:
                    lost.append(f"{seq}.{n}: {f['wrong']}")
            body[n - 1] = " ".join(t.split())
        e, same = pair(body, EV.get(k, []), MARKS.get(k, []))
        if not same:
            uneven.append(f"{seq} ({len(body)} ru / {len([x for x in EV.get(k, []) if x.strip()])} es)")
        h = heads[k - 1]
        R.append({"seq": seq, "part": None, "heading": f"{roman(k)}. " + h["title"], "date_in_text": None, "body": "\n\n".join(body)})
        E.append({"seq": seq, "part": None, "heading": roman(k), "date_in_text": None, "body": "\n\n".join(e)})
    for name, rows in (("passages.jsonl", R), (os.path.join("original", "passages.es.jsonl"), E)):
        with open(os.path.join(D, name), "w", encoding="utf-8", newline="\n") as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for name, rows in (("text.txt", R), (os.path.join("original", "text.es.txt"), E)):
        with open(os.path.join(D, name), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n\n\n".join(f"{x['heading']}\n\n{x['body']}" for x in rows) + "\n")
    print("chapters", len(R), "paragraphs", sum(x["body"].count("\n\n") + 1 for x in R), "ru", sum(len(x["body"]) for x in R), "es", sum(len(x["body"]) for x in E))
    print("paragraphs paired by length:", len(uneven), uneven)
    print("fixes not applied:", lost or "-")


if __name__ == "__main__":
    main()
