# Scan both books for inns, hotels, taverns, coffee houses, post stations with a night's lodging.
# Output: crawl/out/inns/_candidates-<book>.jsonl — one line per sentence: para "§ chapter.paragraph" (both from 1),
# the stop the text stands at (nearest stop at or before the chapter), the matched words.
import json, re, sys
BOOKS = {"karamzin-letters": "karamzin-1789", "goncharov-pallada": "goncharov-1852"}
PAT = re.compile(r"(трактир\w*|гостиниц\w*|гостинн\w* двор\w*|отел[ьяюе]\w*|h[oô]tel\w*|постоял\w*|корчм\w*|харчевн\w*|"
                 r"кофейн\w*|кофейн\w* дом\w*|coffee|таверн\w*|tavern\w*|ресторац\w*|ресторан\w*|кабак\w*|ночлег\w*|ночева\w*|"
                 r"ночую|ночуем|ночевал\w*|заезж\w* дом\w*|пансион\w*|inn\b|auberge\w*|gasthof\w*|wirtshaus\w*|станци\w*|юрт\w*|"
                 r"квартир\w*|остановил\w*ся|остановились|стал\w* в \w+|обедал\w*|ужинал\w*|table d'h[oô]te|табльдот\w*)", re.I)
STRONG = re.compile(r"трактир|гостиниц|гостинн|отел|h[oô]tel|постоял|корчм|харчевн|кофейн|coffee|таверн|tavern|ресторац|ресторан|кабак|"
                    r"заезж|пансион|\binn\b|auberge|gasthof|wirtshaus|табльдот|table d", re.I)
for book, jk in BOOKS.items():
    P = [json.loads(l) for l in open(f"texts/{book}/passages.jsonl", encoding="utf-8")]
    stops = json.load(open(f"proto/map/data/{jk}.json", encoding="utf-8"))["stops"]
    bypass = []
    for i, s in enumerate(stops):
        try: bypass.append((int(s.get("passage") or 0), i, s["key"], s.get("name")))
        except: pass
    out = open(f"crawl/out/inns/_candidates-{book}.jsonl", "w", encoding="utf-8", newline="\n")
    n = ns = 0
    for p in P:
        q = p["seq"]
        here = [b for b in bypass if b[0] <= q]
        st = here[-1] if here else None
        for k, para in enumerate(p["body"].split("\n\n"), 1):
            for sent in re.split(r"(?<=[.!?…])\s+", " ".join(para.split())):
                m = PAT.findall(sent)
                if not m: continue
                strong = bool(STRONG.search(sent))
                n += 1; ns += strong
                out.write(json.dumps({"para": f"§ {q}.{k}", "heading": p.get("heading"), "stop_i": st[1] if st else None,
                    "stop": st[2] if st else None, "stop_name": st[3] if st else None, "strong": strong,
                    "words": m, "text": sent}, ensure_ascii=False) + "\n")
    print(book, "sentences", n, "strong", ns)
