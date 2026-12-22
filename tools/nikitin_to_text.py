"""Afanasy Nikitin, «Хожение за три моря» (Troitsky copy, Old Russian) from Wikisource -> texts/nikitin-khozhenie/.

Usage: py -3 -I -X utf8 tools/nikitin_to_text.py
In:  texts/nikitin-khozhenie/raw/khozhenie-wikisource.wiki (action=raw of ru.wikisource «Хождение за три моря Афанасия Никитина»)
Out: text.txt, passages.jsonl - the text has no chapters; it is cut here into 8 parts by the way (our division, said in SOURCE.md),
     § = part.paragraph, paragraphs as on Wikisource. The editors' notes (<ref>, Lurie 1986, under copyright) are dropped.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "texts", "nikitin-khozhenie")
PARTS = [  # (first paragraph of the Wikisource text, heading)
    (1, "Летописное предисловие и начало хожения"),
    (5, "Вниз по Волге и через Хвалынское море"),
    (14, "Через Персию к Ормузу"),
    (17, "Индия: Чаул и Джуннар"),
    (27, "Бидар"),
    (50, "Пристанища Индийского моря"),
    (65, "Четыре Пасхи на чужбине; войско султана"),
    (86, "Обратный путь: Дабул, Персия, Трапезунд, Кафа"),
]

s = open(os.path.join(D, "raw", "khozhenie-wikisource.wiki"), encoding="utf-8").read()
body = s[s.index('<div class="text">') + len('<div class="text">'):s.index("</div>")]
body = re.sub(r"<ref[^>]*/>", "", body)
body = re.sub(r"<ref[^>]*>.*?</ref>", "", body, flags=re.S)
body = body.replace("''", "").replace("&nbsp;", "")
P = [" ".join(p.split()) for p in re.split(r"\n\s*\n", body) if p.strip()]
assert len(P) == 100, len(P)
starts = [a for a, _ in PARTS] + [len(P) + 1]
with open(os.path.join(D, "passages.jsonl"), "w", encoding="utf-8", newline="\n") as f, \
        open(os.path.join(D, "text.txt"), "w", encoding="utf-8", newline="\n") as t:
    for n, (a, h) in enumerate(PARTS, 1):
        ps = P[a - 1:starts[n] - 1]
        b = "\n\n".join(ps)
        f.write(json.dumps({"seq": n, "part": None, "heading": f"{n}. {h}", "date_in_text": None, "chars": len(b), "body": b,
                            "src_paras": [a, starts[n] - 1]}, ensure_ascii=False) + "\n")
        t.write(f"## {n}. {h}\n\n{b}\n\n")
print("paragraphs", len(P), "parts", len(PARTS))
