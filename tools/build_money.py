"""Coins and prices of the books -> proto/map/data/money.json (page 'Сколько это стоило', the prices at each stop, the hint
'≈ N ₽ сегодня' on the amounts in the text) and crawl/out/coins-glossary.jsonl (the coins as glossary terms, read by build_glossary.py).

  py -3 -I -X utf8 tools/prices_scan.py      (amounts in the text -> crawl/out/prices/<book>.jsonl)
  py -3 -I -X utf8 tools/build_money.py
  py -3 -I -X utf8 tools/build_glossary.py

Inputs: crawl/coins.json (coins, their metal and the rate in the traveller's roubles, with sources and quotes),
crawl/prices-fix.json (what was paid for, kind of sum, hand-corrected amounts, stop), METHOD below (today's prices with sources).
Method (research/prices.md): one rouble of the traveller is one figure in today's roubles — what a year's basket of plain food cost in his
  years against the same basket today (BASKET). Its silver at the Bank of Russia price and the day's pay at the minimum wage are only a check.
Everything is an estimate and a proposal: the page says so.
"""
import json, os, re, urllib.parse
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = {"karamzin-letters": "karamzin-1789", "goncharov-pallada": "goncharov-1852"}

TODAY = {
    "silver_rub_g": 115.74, "gold_rub_g": 9822.56, "metal_date": "19.12.2026",
    "metal_src": {"title": "Банк России: учётные цены на аффинированные драгоценные металлы", "url": "https://www.cbr.ru/hd_base/metall/metall_base_new/",
                  "quote": "| 19.12.2026 | 9 822,56 | 115,74 | 3 552,62 | 2 472,51 |"},
    "mrot": 27093, "work_days": 21, "day_wage": round(27093 / 21),
    "mrot_src": {"title": "МРОТ с 1 января 2026 года (Федеральный закон от 28.11.2025 № 429-ФЗ)", "url": "https://buh.ru/news/s-1-yanvarya-2026-goda-mrot-sostavit-27-093-rublya.html",
                 "quote": "С 1 января 2026 года МРОТ составит 27 093 рубля"},
}
RUBLE = {
    "karamzin-1789": {
        "label": "рубль Карамзина — бумажный рубль (ассигнация) 1789–1790 годов",
        "silver_g": [round(18 * 100 / 115, 2), round(18 * 100 / 109, 2)],
        "silver_how": "серебряный рубль — 18 г чистого серебра; за него давали 109 копеек ассигнациями в 1789 году и 115 — в 1790-м, "
                      "значит бумажный рубль — от 15,65 до 16,51 г серебра",
        "wage_kop": [12, 14],
        "wage_how": "подённый заработок чернорабочего в Москве: в среднем 14 копеек в день в 1780-е и 12 копеек в 1790-е",
        "wage_src": {"title": "Е. С. Корчмина. Подённые заработки чернорабочих и цены в Москве и Тобольске в XVIII в. (НИУ ВШЭ), табл. 3",
                     "url": "https://publications.hse.ru/pubs/share/direct/380312141.pdf",
                     "quote": "НОМИНАЛЬНЫЕ СРЕДНИЕ ПОДЕННЫЕ ЗАРАБОТКИ В РУБЛЯХ В МОСКВЕ И ТОБОЛЬСКЕ ВО ВТОРОЙ ПОЛОВИНЕ XVIII В."},
        "silver_src": [{"title": "Википедия: Рубль", "url": "https://ru.wikipedia.org/wiki/Рубль",
                        "quote": "первоначально в 28 граммов при содержании чистого серебра около 25—26 граммов, с 1764 года — 18 граммов"},
                       {"title": "Википедия: Ассигнационный рубль, таблица среднегодового курса (1789 — 109, 1790 — 115)",
                        "url": "https://ru.wikipedia.org/wiki/Ассигнационный_рубль", "quote": "Курс, коп. асс. за сер.рубль"}],
        "abroad": "Цены за границей Карамзин чаще всего сам переводит «на наши деньги»; где не переводит, мы пересчитываем по его же курсам "
                  "(грош — 5 копеек, талер — 120, экю — 2 рубля, луидор — около 7½ рубля). Его рубль сравнивается с московскими ценами, "
                  "поэтому оценка показывает, сколько эта трата значила для русского путешественника, а не для немца или француза.",
    },
    "goncharov-1852": {
        "label": "рубль серебром 1850-х годов",
        "silver_g": [18, 18],
        "silver_how": "в рубле серебром — 18 г чистого серебра",
        "wage_kop": [49.6, 49.6],
        "wage_how": "подённая плата чернорабочего на стройках Петербурга в 1853–1857 годах — в среднем 49,6 копейки серебром",
        "wage_src": {"title": "Л. И. Бородкин. Неравенство доходов в период индустриальной революции (по А. Рыкачеву и С. Г. Струмилину), МГУ",
                     "url": "https://www.hist.msu.ru/Labour/Article/borodkin.htm",
                     "quote": "1853-1857 гг. 24 - 49,6 коп., 1858-1862 гг. - 60,8 коп., 1863-1867 гг. - 67,8 коп."},
        "silver_src": [{"title": "Википедия: Рубль", "url": "https://ru.wikipedia.org/wiki/Рубль",
                        "quote": "первоначально в 28 граммов при содержании чистого серебра около 25—26 граммов, с 1764 года — 18 граммов"}],
        "abroad": "Иностранные цены Гончаров часто переводит сам (доллар — 1 р. 33 к., реал — около 14 коп., тысяча сигар — «около 19 р. сер.»); "
                  "где не переводит, считаем по его курсу доллара и по металлу монет.",
    },
}

# A year's food for one man by Strumilin's norms (poods). then: his Moscow prices of 1776-1782 (roubles for the whole norm), carried to
# 1789-1791 by the growth of rye (grain) or beef (fats) in Korchmina's Moscow series; now: Rosstat, week of 7.12.2026 (roubles for kg, oil for litre).
POOD = 16.38
RYE = {1786: 0.0243, 1791: 0.0212}  # roubles for kg, read off fig. 5; the famine year 1787 (0.0427) is left out
BEEF = 0.0742                        # roubles for kg in 1789-1792, read off fig. 6
BASKET = [  # name, poods a year, roubles in 1776-1782, grows with, price today
    ("мука ржаная", 10, 2.23, "rye", 57.76), ("хлеб ржаной", 2, 0.37, "rye", 109.92), ("мука пшеничная", 6, 2.40, "rye", 57.76),
    ("крупа гречневая", 2, 0.55, "rye", 96.04), ("говядина", 2.5, 2.03, "beef", 766.35), ("масло коровье", 0.3, 0.97, "beef", 1120.14),
    ("масло растительное", 0.4, 0.80, "beef", 160.69 / 0.92), ("соль", 0.5, 0.30, None, 24.63)]
BASKET_SRC = [
    {"title": "С. Г. Струмилин. Оплата труда в России, табл. 2 «Дороговизна жизни в XVII–XX вв.»: нормы и московские цены 1776–1782", "url": "https://istmat.org/node/43351",
     "quote": "Цены, использованные здесь, по преимуществу московские"},
    {"title": "Е. С. Корчмина. Подённые заработки чернорабочих и цены в Москве и Тобольске в XVIII в., рис. 5 и 6: рожь и говядина по годам",
     "url": "https://publications.hse.ru/pubs/share/direct/380312141.pdf", "quote": "данные на графиках — это номинальные годовые цены за кг товара"},
    {"title": "Средние цены Росстата на 7 декабря 2026 года (сводка на Хабре)", "url": "https://habr.com/ru/articles/1120178/",
     "quote": "Говядина Мясо и рыба кг 426,13 766,35 +79,8%"}]


# Goncharov: the same norms at Strumilin's prices of 1837-1839 (silver roubles), carried to 1853-1855 by his price index (1913 = 100)
B1838 = {"мука ржаная": 3.62, "хлеб ржаной": 0.64, "мука пшеничная": 4.36, "крупа гречневая": 0.97, "говядина": 3.34, "масло коровье": 1.63,
         "масло растительное": 0.87, "соль": 0.29}
INDEX_1838, INDEX = 35.0, {1853: 43.0, 1854: 39.0, 1855: 40.0}


def basket(jk):
    """The rouble by food: the basket today / the basket then; lo, hi — with the dearest and the cheapest year known."""
    now = sum(p * POOD * c for _, p, _, _, c in BASKET)
    if jk == "karamzin-1789":
        def then(rye):
            g = {"rye": rye * POOD / 0.223, "beef": BEEF / (2.03 / (2.5 * POOD)), None: 1}
            return sum(r * g[k] for _, _, r, k, _ in BASKET)
        ys, src = list(RYE.values()), BASKET_SRC
        bread, beef = sum(ys) / len(ys), BEEF
        text = {"place": "в Москве", "years": "около 1789–1791 годов", "vary": "С более дорогой или более дешёвой рожью тех лет",
                "how": "Цены ржи и говядины взяты за эти годы; остальное — цены 1776–1782 годов, поднятые вслед за рожью и говядиной.",
                "check": "Они дают слишком низкую и слишком высокую цену, наша лежит между ними. Серебро тогда было много дороже, чем сейчас, "
                         "поэтому счёт по металлу занижает цену; труд чернорабочего был много дешевле, поэтому счёт по заработку её завышает."}
    else:
        def then(ix):
            return sum(B1838.values()) * ix / INDEX_1838
        ys = list(INDEX.values())
        k = sum(ys) / len(ys) / INDEX_1838
        bread, beef = B1838["мука ржаная"] / (10 * POOD) * k, B1838["говядина"] / (2.5 * POOD) * k
        src = [{"title": "С. Г. Струмилин. Оплата труда в России, табл. 2 (нормы и цены 1837–1839) и табл. 4 (индекс цен 1853–1855)",
                "url": BASKET_SRC[0]["url"], "quote": BASKET_SRC[0]["quote"]}, BASKET_SRC[2]]
        text = {"place": "в России", "years": "1853–1855 годов", "vary": "По самому дорогому и самому дешёвому из этих трёх лет",
                "how": "Цены продуктов известны за 1837–1839 годы, в основном московские; до 1853–1855 годов они подняты на 16 % по индексу цен Струмилина "
                       "(за эти годы он построен по ценам на хлеб).",
                "check": "Оба дают меньше. Серебро тогда было много дороже, чем сейчас, поэтому счёт по металлу занижает цену; а подёнщик в Петербурге "
                         "мог купить на дневной заработок больше еды, чем сегодня на дневную часть МРОТ."}
    mid = sum(ys) / len(ys)
    return {"now": round(now), "then": round(then(mid), 2), "value": round(now / then(mid), -2),
            "lo": round(now / then(max(ys)), -2), "hi": round(now / then(min(ys)), -2),
            "bread": round(57.76 / bread, -2), "beef": round(766.35 / beef, -2), "goods": [b[0] for b in BASKET], "src": src, **text}


ABBR = re.compile(r"(?:^|\s)(р|к|коп|руб|сер|асс|стерл|ст|ф|г|т|п|св|гг|см|ср)\.$", re.I)


def sentences(t):
    """Sentences of a paragraph; a full stop after an abbreviation (р., коп., стерл., асс.) does not end one."""
    out = []
    for piece in re.split(r"(?<=[.!?…])\s+", t):
        if out and ABBR.search(out[-1]):
            out[-1] += " " + piece
        else:
            out.append(piece)
    return out


def norm(t):
    return " ".join(str(t).split())


def commons_src(page, w=640):
    m = re.search(r"/wiki/(File:.+)$", page)
    name = urllib.parse.unquote(m.group(1)).split(":", 1)[1]
    return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + f"?width={w}"


def wiki_url(u):
    """Readable Wikipedia links in the config ('/wiki/Рубль') are percent-encoded for the page."""
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(urllib.parse.unquote(p.path)), p.query, p.fragment))


def compare(texts, prices):
    """Like expenses of the two books side by side (crawl/prices-compare.json); every amount comes from the prices, every quote is checked."""
    cfg = json.load(open(f"{ROOT}/crawl/prices-compare.json", encoding="utf-8"))
    book_of = {j: b for b, j in BOOKS.items()}
    bad = 0
    for row in cfg["rows"]:
        if (row.get("today") or {}).get("src") == "mrot":
            row["today"].update(TODAY["mrot_src"]); del row["today"]["src"]
        for jk, cells in row["cells"].items():
            val, good = RUBLE[jk]["basket"]["value"], []
            for c in cells:
                if c.pop("wage", None):
                    span = [k / 100 for k in RUBLE[jk]["wage_kop"]]
                    c["src"] = RUBLE[jk]["wage_src"]
                else:
                    p = next((p for p in prices[jk] if p["para"] == c["para"]), None)
                    am = {a["phrase"]: a["rub"] for a in p["amounts"]} if p else {}
                    if norm(c["q"]) not in texts[(book_of[jk], c["para"])][0] or any(f not in am for f in c["phrases"]):
                        print("!! compare: quote or amount not found", jk, c["para"]); bad += 1; continue
                    span = c.pop("span", None) or [sum(am[f] for f in c["phrases"])] * 2
                    c["stop_i"], c["phrase"] = p["stop_i"], c.pop("phrases")[0]
                c["rub"] = [round(x, 4) for x in span]
                c["lo"], c["hi"] = (round(x * val) for x in span)
                good.append(c)
            row["cells"][jk] = good
    return {"rows": cfg["rows"], "notes": cfg["notes"]}, bad


def main():
    cfg = json.load(open(f"{ROOT}/crawl/coins.json", encoding="utf-8"))["coins"]
    fixes = json.load(open(f"{ROOT}/crawl/prices-fix.json", encoding="utf-8"))
    # the traveller's rouble in today's roubles: low by silver, high by a day's pay
    for jk, r in RUBLE.items():
        sv = [round(g * TODAY["silver_rub_g"]) for g in r["silver_g"]]
        wg = [round(100 / k * TODAY["day_wage"]) for k in r["wage_kop"]]
        r["by_silver"], r["by_wage"] = sorted(sv), sorted(wg)
        r["days"] = sorted(round(100 / k, 2) for k in r["wage_kop"])
        r["basket"] = basket(jk)
        r["lo"] = r["hi"] = r["basket"]["value"]
    units = {jk: {} for jk in RUBLE}
    coins, gl = [], []
    for c in cfg:
        for jk in c["journeys"]:
            units[jk].update(c.get("units") or {})
        ims = [{"src": commons_src(m["page"]), "page": m["page"], "title": m["title"], "author": m["author"], "year": m.get("year"),
                "licence": m["license"]} for m in c.get("images") or []]
        jk = c["journeys"][0]
        rub = c.get("rub")
        today = None
        if rub:
            today = [round(rub * RUBLE[jk]["lo"]), round(rub * RUBLE[jk]["hi"])]
        metal_today = round(c["metal_g"] * TODAY[f"{c['metal']}_rub_g"]) if c.get("metal") in ("silver", "gold") and c.get("metal_g") else None
        src = [{"title": c["source_title"], "url": wiki_url(c["source_url"]), "quote": c["quote"]}] + \
              [{**s, "url": wiki_url(s["url"])} for s in c.get("sources") or []]
        coins.append({k: v for k, v in {
            "id": c["id"], "title": c["title"], "journeys": c["journeys"], "text": c["text_ru"], "metal": c.get("metal"), "metal_g": c.get("metal_g"),
            "rub": rub, "how": c.get("how"), "para": c.get("para"), "book_quote": c.get("book_quote"), "today": today,
            "metal_today": metal_today, "sources": src, "images": ims}.items() if v not in (None, [], "")})
        # the same coin as a glossary term (an event of the way or a quote with the word shows it)
        g = {"id": c["id"], "title": c["title"], "stems": c["stems"], "journeys": c["journeys"], "text_ru": c["text_ru"],
             "source_url": wiki_url(c["source_url"]), "source_title": c["source_title"], "quote": c["quote"], "coin": True}
        if c.get("origin"):
            o = dict(c["origin"]); o.setdefault("source_url", wiki_url(c["source_url"])); o.setdefault("source_title", c["source_title"])
            o.setdefault("quote", c["quote"]); o["source_url"] = wiki_url(o["source_url"]); g["origin"] = o
        if ims:
            m = c["images"][0]
            g["image"] = {"page": m["page"], "title": m["title"], "author": m["author"], "year": m.get("year"), "license": m["license"]}
        gl.append(g)
    # the books' own rates must stand in the text
    texts = {}
    for book, jk in BOOKS.items():
        for l in open(f"{ROOT}/texts/{book}/passages.jsonl", encoding="utf-8"):
            p = json.loads(l)
            for k, para in enumerate(p["body"].split("\n\n"), 1):
                texts[(book, f"§ {p['seq']}.{k}")] = (norm(para), p.get("heading"))
    for c in coins:
        if c.get("book_quote"):
            book = [b for b, j in BOOKS.items() if j == c["journeys"][0]][0]
            t = texts.get((book, c["para"]), ("", None))[0]
            if norm(c["book_quote"]) not in t:
                print("!! rate quote not in the text:", c["id"], c["para"]); c.pop("book_quote"); c.pop("para")

    prices = {}
    bad = 0
    for book, jk in BOOKS.items():
        stops = json.load(open(f"{ROOT}/proto/map/data/{jk}.json", encoding="utf-8"))["stops"]
        fx = fixes.get(book, {})
        chap, paras = fx.get("chapters", {}), fx.get("paras", {})

        def stop_of(key, seq):
            best = None
            for i, s in enumerate(stops):
                if s["key"] == key:
                    if best is None or int(s.get("passage") or 0) <= seq:
                        best = i
            return best

        scanned = OrderedDict()
        for l in open(f"{ROOT}/crawl/out/prices/{book}.jsonl", encoding="utf-8"):
            r = json.loads(l)
            scanned.setdefault(r["para"], []).append(r)
        order = list(scanned) + [p for p in paras if p not in scanned and paras[p].get("amounts")]
        out = []
        for para in order:
            f = paras.get(para, {})
            if f.get("kind") == "skip":
                continue
            ptext, heading = texts.get((book, para), ("", None))
            if f.get("amounts"):
                am = [{"phrase": a[0], "n": a[1], "unit": a[2]} for a in f["amounts"]]
            else:
                am = [a for r in scanned.get(para, []) for a in r["amounts"]]
            am = [a for a in am if a["n"] != "vague" and a["phrase"] not in f.get("drop", [])]
            ok = []
            for a in am:
                if norm(a["phrase"]) not in ptext:
                    print("!! phrase not in the text:", book, para, a["phrase"]); bad += 1; continue
                rate = units[jk].get(a["unit"])
                if rate is None:
                    print("!! no rate for", a["unit"], book, para); bad += 1; continue
                rub = a["n"] * rate
                ok.append({"phrase": norm(a["phrase"]), "n": a["n"], "unit": a["unit"], "rub": round(rub, 4),
                           "lo": round(rub * RUBLE[jk]["lo"]), "hi": round(rub * RUBLE[jk]["hi"])})
            if not ok:
                continue
            # the sentences that hold the amounts, verbatim
            sents = [s for s in sentences(ptext) if any(a["phrase"] in s for a in ok)]
            seq = int(para.split()[1].split(".")[0])
            key = f.get("stop") or chap.get(str(seq)) or (scanned.get(para) or [{}])[0].get("stop")
            si = stop_of(key, seq) if key and f.get("kind") != "aside" else None
            if key and si is None and f.get("kind") != "aside":
                print("!! no stop", key, book, para)
            kind = f.get("kind") or ("big" if max(a["rub"] for a in ok) >= 1000 else "daily")
            out.append({"para": para, "heading": heading, "stop_i": si, "stop": key if si is not None else None,
                        "what": f.get("what"), "kind": kind, "text": " ".join(sents), "amounts": ok})
        prices[jk] = out
        print(book, "prices", len(out), "| daily", sum(p["kind"] == "daily" for p in out), "| at a stop", sum(p["stop_i"] is not None for p in out))
    cmp, n = compare(texts, prices)
    bad += n
    os.makedirs(f"{ROOT}/proto/map/data", exist_ok=True)
    json.dump({"today": TODAY, "ruble": RUBLE, "units": units, "coins": coins, "prices": prices, "compare": cmp, "status": "proposal"},
              open(f"{ROOT}/proto/map/data/money.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    with open(f"{ROOT}/crawl/out/coins-glossary.jsonl", "w", encoding="utf-8", newline="\n") as o:
        for g in gl:
            o.write(json.dumps(g, ensure_ascii=False) + "\n")
    for jk, r in RUBLE.items():
        print(jk, "rouble today", {k: r["basket"][k] for k in ("then", "now", "value", "lo", "hi", "bread", "beef")}, "| silver", r["by_silver"], "| wage", r["by_wage"])
    print("coins", len(coins), "| problems", bad)


main()
