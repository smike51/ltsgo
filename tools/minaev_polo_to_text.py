"""Marco Polo in I. P. Minaev's Russian translation (ru.wikisource wikitext) -> texts/marco-polo/text.txt, passages.jsonl.

Usage: py -3 -I -X utf8 tools/minaev_polo_to_text.py [raw.wiki]
Input: texts/marco-polo/raw/minaev-wikisource.wiki (action=raw of «Книга о разнообразии мира (Поло; Минаев)»).
One passage per chapter: seq = chapter number (I = 1 … CCXXXII = 232), so § N.M = chapter N, paragraph M (from 1).
Kept: only Minaev's text (translator d. 1890, public domain). Dropped: the publisher's notes (the [N] markers and the
«Примечания» section of the 1955 edition — not public domain) and the «Заключение» (translated by K. I. Kunin, not PD).
part = «Пролог» / «Книга первая» / … as in the edition.
Known gap: the online copies (az.lib.ru, ru.wikisource) lost chapters CC-CCIX (Kaidu's daughter, Argon's war): chapter
CXCIX breaks off mid-sentence and goes on with the end of CCIX. Those chapters exist only in the original F.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "texts", "marco-polo")
ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
CYR = str.maketrans({"С": "C", "Х": "X", "П": "II", "І": "I", "У": "V", "Л": "L"})  # OCR: «ССХХП» = CCXXII


def roman(s):
    s = s.translate(CYR)
    n = 0
    for a, b in zip(s, s[1:] + " "):
        v = ROM[a]
        n += -v if b != " " and ROM.get(b, 0) > v else v
    return n


def clean(t):
    t = re.sub(r"\[\d+\]", "", t)                       # publisher's note markers
    t = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)                      # div, sup, br …
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    t = t.replace("'''", "").replace("''", "")
    t = re.sub(r"[ \t\u00a0]+", " ", t)
    return t.strip()


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DIR, "raw", "minaev-wikisource.wiki")
    lines = open(src, encoding="utf-8").read().split("\n")
    part, chapters, cur = "Пролог", [], None
    for ln in lines:
        m = re.match(r"^===\s*(.+?)\s*===\s*$", ln)
        if m:
            h = re.sub(r"\[\d+\]", "", m.group(1)).strip()
            if h.startswith("КНИГА"):
                part = h.capitalize()
                continue
            g = re.match(r"(?:ГЛАВА\s+)?([IVXLCСХПУЛ]+)$", h)
            if g:
                cur = {"seq": roman(g.group(1)), "roman": g.group(1).translate(CYR), "part": part, "heading": None, "paras": []}
                chapters.append(cur)
            else:
                cur = None  # title, ПРОЛОГ marker, ЗАКЛЮЧЕНИЕ, Примечания
            continue
        if cur is None or ln.startswith("[[Категория"):
            continue
        if cur["heading"] is None and 'text-align: center' in ln:
            cur["heading"] = clean(ln)
            continue
        t = clean(ln)
        if t:
            cur["paras"].append(t)
    seqs = [c["seq"] for c in chapters]
    assert seqs == sorted(set(seqs)), "chapter numbers out of order"
    gap = sorted(set(range(1, 233)) - set(seqs))  # CC-CCIX: lost in the online copies (az.lib.ru -> wikisource)
    with open(os.path.join(DIR, "passages.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for c in chapters:
            body = "\n\n".join(c["paras"])
            f.write(json.dumps({"seq": c["seq"], "part": c["part"], "heading": f"Глава {c['roman']}. {c['heading'] or ''}".strip(),
                                "date_in_text": None, "chars": len(body), "body": body}, ensure_ascii=False) + "\n")
    with open(os.path.join(DIR, "text.txt"), "w", encoding="utf-8", newline="\n") as f:
        for c in chapters:
            f.write(f"Глава {c['roman']}. {c['heading'] or ''}\n\n" + "\n\n".join(c["paras"]) + "\n\n")
    print("chapters", len(chapters), "missing", gap, "paragraphs", sum(len(c["paras"]) for c in chapters),
          "chars", sum(len(p) for c in chapters for p in c["paras"]))


if __name__ == "__main__":
    main()
