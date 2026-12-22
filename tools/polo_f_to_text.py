"""Marco Polo, the original: Franco-Italian manuscript F (BnF fr. 1116), Société de Géographie edition, Paris 1824
(Recueil de voyages et de mémoires, t. I; Internet Archive «recueildevoyages01soci», OCR djvu.txt) ->
texts/marco-polo/original/passages-f.jsonl, text-f.txt.

Usage: py -3 -I -X utf8 tools/polo_f_to_text.py [djvu.txt]
Chapters I … CCXXXII have the same numbers as in Minaev's Russian (texts/marco-polo/passages.jsonl), so § N is the same
chapter in both: the original is read for facts (routes, dates, names), the Russian is shown to the reader.
OCR is raw (1824 print, not proof-read): line-end hyphens joined, page numbers «( 12 )» dropped; the editor's margin glosses («* Prison.») stay in
the lines where the OCR put them.
Chapter markers are counted in order (OCR spoils the roman numbers); the count is checked against 232.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "texts", "marco-polo")
RV = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman(tok):
    t = tok.strip(" .,;:»'\"•").upper().replace("Y", "V").replace("U", "II").replace("H", "II").replace("M", "VI" if len(tok) < 3 else "III")
    t = re.sub(r"[^IVXLC]", "I", t)
    n = 0
    for a, b in zip(t, t[1:] + " "):
        v = RV[a]
        n += -v if b != " " and RV.get(b, 0) > v else v
    return n


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DIR, "raw", "F-1824-djvu.txt")
    lines = open(src, encoding="utf-8").read().split("\n")
    start = next(i for i, l in enumerate(lines) if re.match(r"^CHAPITRE\s+I\W", l.strip()))
    end = next(i for i, l in enumerate(lines) if "TABLE" in l and "CHAPITRES" in l and i > start)
    # chapter markers: «CHAPITRE N» with OCR damage in both words («CIIAPITPxE XL», «CHAPITRE ex.»); numbers are
    # unreliable («XCXYII»), the order is not: they are counted in sequence and the total must be 232
    marks = [(0, i) for i in range(start, end) if re.match(r"^[•\s]*C[A-Za-z]{5,9}\s+[A-Za-z]{1,9}[.,;»'\"]*\s*$", lines[i])]
    marks = [(n, i) for n, (_, i) in enumerate(marks, 1)]
    got = [n for n, _ in marks]
    lost = sorted(set(range(1, 233)) - set(got))
    chapters = []
    for k, (n, i) in enumerate(marks):
        j = marks[k + 1][1] if k + 1 < len(marks) else end
        block = [l for l in lines[i + 1:j]]
        paras, cur = [], []
        for l in block:
            s = l.strip()
            if re.fullmatch(r"\(?\s*[\dIlo]{1,3}\s*\)?|[\W_]{6,}|VOYAGE|MARC\s+POL\.?", s):  # page number, rule, running head
                continue
            if not s:
                if cur:
                    paras.append(cur)
                    cur = []
                continue
            cur.append(s)
        if cur:
            paras.append(cur)
        text = []
        for p in paras:
            t = ""
            for s in p:
                s = re.sub(r"\s+", " ", s)
                t = t[:-1] + s if t.endswith("-") else (t + " " + s if t else s)
            text.append(t.strip())
        heading = text[0] if text else ""
        chapters.append({"seq": n, "heading": f"Chapitre {n}. {heading}", "body": "\n\n".join(text[1:])})
    os.makedirs(os.path.join(DIR, "original"), exist_ok=True)
    with open(os.path.join(DIR, "original", "passages-f.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for c in chapters:
            f.write(json.dumps({**c, "chars": len(c["body"]), "lang": "fro-it", "ocr": True}, ensure_ascii=False) + "\n")
    with open(os.path.join(DIR, "original", "text-f.txt"), "w", encoding="utf-8", newline="\n") as f:
        for c in chapters:
            f.write(c["heading"] + "\n\n" + c["body"] + "\n\n")
    assert len(chapters) == 232, (len(chapters), lost)
    print("chapters", len(chapters))


if __name__ == "__main__":
    main()
