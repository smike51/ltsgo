"""Prices in the books: every sentence with an amount of money -> crawl/out/prices/<book>.jsonl (proposals, not checked by a human).

  py -3 -I -X utf8 tools/prices_scan.py

Each line: para "§ chapter.paragraph" (both from 1), the stop the text stands at (nearest stop at or before the chapter),
the sentence verbatim, and the amounts found in it: phrase (verbatim piece of the sentence), number, unit (a coin id of crawl/coins.json).
Hand corrections (what was bought, sums that are not prices, a unit the regex reads wrongly) are in crawl/prices-fix.json:
  {"<book>": {"§ 21.3": {"what": "...", "kind": "daily|big|skip", "drop": ["phrase", ...]}}}
The amount in the traveller's rubles and today's roubles is computed by tools/build_money.py, not here.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = {"karamzin-letters": "karamzin-1789", "goncharov-pallada": "goncharov-1852"}

ONES = {"один": 1, "одна": 1, "одну": 1, "одного": 1, "одной": 1, "два": 2, "две": 2, "двух": 2, "двумя": 2, "три": 3, "трех": 3, "трёх": 3, "тремя": 3,
        "четыре": 4, "четырех": 4, "пять": 5, "пяти": 5, "шесть": 6, "шести": 6, "шестью": 6, "семь": 7, "семи": 7, "восемь": 8, "восьми": 8,
        "девять": 9, "девяти": 9, "десять": 10, "десяти": 10, "одиннадцать": 11, "двенадцать": 12, "двенадцати": 12, "тринадцать": 13,
        "тринадцати": 13, "четырнадцать": 14, "пятнадцать": 15, "пятнадцати": 15, "шестнадцать": 16, "семнадцать": 17, "восемнадцать": 18,
        "двадцать": 20, "двадцати": 20, "тридцать": 30, "тридцати": 30, "сорок": 40, "сорока": 40, "пятьдесят": 50, "пятидесяти": 50,
        "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "восьмидесяти": 80, "девяносто": 90, "сто": 100, "ста": 100, "сту": 100,
        "двести": 200, "двухсот": 200, "триста": 300, "трехсот": 300, "четыреста": 400, "пятьсот": 500, "шестьсот": 600, "семьсот": 700,
        "восемьсот": 800, "полтора": 1.5, "полтора": 1.5, "пол": 0.5, "полу": 0.5}
BIG = {"тысяча": 1000, "тысячи": 1000, "тысяч": 1000, "тысячу": 1000, "миллион": 1e6, "миллиона": 1e6, "миллионов": 1e6, "миллионы": 1e6}
NUMW = "|".join(sorted(list(ONES) + list(BIG), key=len, reverse=True))

# coin ids per book: (regex of the unit word, id). Order matters: longer names first.
UNITS = {
    "karamzin-1789": [
        (r"французск\w+ талер\w*", "ecu"), (r"голландск\w+ червон\w+", "chervonets"), (r"фунт\w* стерлинг\w*", "pound-1789"),
        (r"червон\w+", "chervonets"), (r"талер\w*", "thaler"), (r"грош\w*", "groschen"), (r"гульден\w*", "gulden"),
        (r"луидор\w*", "louis"), (r"\bэкю\b", "ecu"), (r"ливр(?!е)\w*", "livre"), (r"\bсу\b", "sou"), (r"франк(?!ф)\w*", "livre"),
        (r"(?<![а-яё])гине(й|и|ю|я|ями|ях|ею)\b", "guinea"), (r"полгинею", "guinea"), (r"шиллинг\w*", "shilling-1789"),
        (r"пенс(?!и|ер)\w*|пенни", "penny-1789"), (r"рубл[ьяеию]\w*|руб\.", "ruble-1789"), (r"копе[ейк]\w*|коп\.", "kopeck-1789"),
        (r"гривен\w*", "grivna-1789"), (r"полтин\w*", "poltina-1789")],
    "goncharov-1852": [
        (r"испанск\w+ талер\w*", "dollar"), (r"испанск\w+ пиастр\w*", "dollar"), (r"фунт\w* стерлинг\w*|фунт, ст\.", "pound-1852"),
        (r"доллар\w*|пиастр\w*|талер\w*", "dollar"), (r"\bреал\w*|полуреал\w*", "real"), (r"шиллинг\w*|шильник\w*", "shilling-1852"),
        (r"пенс(?!и|ер)\w*|форпенс", "penny-1852"), (r"цент(ов|а|ы)?\b", "cent"), (r"рубл[ьяеию]\w*|руб\.|\bр\.", "ruble-1852"),
        (r"копе[ейк]\w*|коп\.|\bк\.", "kopeck-1852"), (r"гривенник\w*", "grivennik"), (r"двугривенн\w*", "dvugrivenny"),
        (r"пятиалтынн\w*", "pyatialtynny")],
}
NUM = rf"(?:\d[\d ]*(?:[.,]\d+)?(?: \d/\d)?|\d+/\d|(?:(?:{NUMW})[ -]?)+)"
VAGUE = r"(?:несколько|нескольку|несколько сот|сколько-то)"
SPLIT = re.compile(r"(?<=[.!?…])\s+")


def words_to_num(s):
    s = s.strip().lower().replace("-", " ")
    if re.fullmatch(r"\d+/\d", s):
        a, b = s.split("/"); return int(a) / int(b)
    m = re.fullmatch(r"(\d[\d ]*)(?:[.,](\d+))?(?: (\d)/(\d))?", s)
    if m:
        v = float(m.group(1).replace(" ", "") + ("." + m.group(2) if m.group(2) else ""))
        return v + (int(m.group(3)) / int(m.group(4)) if m.group(3) else 0)
    total = cur = 0
    for w in s.split():
        if w in ONES:
            cur += ONES[w]
        elif w in BIG:
            total += (cur or 1) * BIG[w]; cur = 0
        else:
            return None
    return total + cur


def amounts(sent, units):
    out, taken = [], []
    for urx, uid in units:
        # "<number> <unit>", "<unit> по <number>" (копеек по двадцати), "за <unit>" (one coin), "полрубля", "<number> с половиной"
        pat = re.compile(rf"(?P<n>{NUM}|{VAGUE})?\s*(?P<u>{urx})(?:\s+(?:по|с)\s+(?P<n2>{NUM}))?", re.I)
        for m in pat.finditer(sent):
            a, b = m.span("u")
            if any(a < y and b > x for x, y in taken):
                continue
            n = (m.group("n") or "").strip()
            n2 = (m.group("n2") or "").strip()
            val = None
            if n and re.fullmatch(VAGUE, n, re.I):
                val = "vague"
            elif n:
                val = words_to_num(n)
            elif n2:
                val = words_to_num(n2)
            if val is None:
                pre = sent[max(0, a - 12):a].lower()
                if re.search(r"(за|по|дал\w*|отда\w*|плат\w*|стоит|взял\w*)\s*$", pre) or re.match(r"пол(?!тин)", m.group("u"), re.I):
                    val = 0.5 if re.match(r"пол(?!тин)", m.group("u"), re.I) else 1
            if val is None:
                continue
            span = (m.start("n") if m.group("n") else a, m.end("n2") if m.group("n2") else b)
            taken.append((a, b))
            out.append({"phrase": sent[span[0]:span[1]].strip(), "n": val, "unit": uid})
    return out


def main():
    os.makedirs(f"{ROOT}/crawl/out/prices", exist_ok=True)
    for book, jk in BOOKS.items():
        P = [json.loads(l) for l in open(f"{ROOT}/texts/{book}/passages.jsonl", encoding="utf-8")]
        stops = json.load(open(f"{ROOT}/proto/map/data/{jk}.json", encoding="utf-8"))["stops"]
        by = []
        for i, s in enumerate(stops):
            try:
                by.append((int(s.get("passage") or 0), i, s["key"], s.get("name_then") or s.get("name")))
            except (TypeError, ValueError):
                pass
        out = open(f"{ROOT}/crawl/out/prices/{book}.jsonl", "w", encoding="utf-8", newline="\n")
        n = 0
        for p in P:
            here = [b for b in by if b[0] <= p["seq"]]
            st = here[-1] if here else None
            for k, para in enumerate(p["body"].split("\n\n"), 1):
                for sent in SPLIT.split(" ".join(para.split())):
                    am = amounts(sent, UNITS[jk])
                    if not am:
                        continue
                    n += 1
                    out.write(json.dumps({"book": book, "journey": jk, "para": f"§ {p['seq']}.{k}", "heading": p.get("heading"),
                                          "stop_i": st[1] if st else None, "stop": st[2] if st else None, "stop_name": st[3] if st else None,
                                          "text": sent, "amounts": am}, ensure_ascii=False) + "\n")
        print(book, "sentences with money", n)


main()
