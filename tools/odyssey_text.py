"""Homer's Odyssey for LTSGO: the Greek original as the book text, Zhukovsky's Russian as a parallel text.

Usage: py -3 -I -X utf8 tools/odyssey_text.py
In:  texts/homer-odyssey/raw/tlg0012.tlg002.perseus-grc2.xml (Perseus canonical-greekLit, Murray 1919, CC BY-SA 4.0 encoding)
     texts/homer-odyssey/raw/zhukovsky/NN.wiki (ru.wikisource, «Одиссея (Гомер; Жуковский)/Песнь …», PD)
Out: texts/homer-odyssey/passages.jsonl   seq = book 1..24, body = one verse per block (body.split('\n\n')),
                                          so "§ 9.105" is book 9, verse 105 - the usual citation Od. 9.105.
                                          A verse missing in the edition is the block "[—]" (10.456, 16.101, 23.49).
     texts/homer-odyssey/passages.ru.jsonl the same for Zhukovsky by his own verse numbers ({{nr|N}} marks every 5th);
                                          his translation keeps the line count close, so § is the same within a few verses.
     texts/homer-odyssey/text.txt, text.ru.txt
Stress marks (U+0301) in Zhukovsky are removed, so quotes match plain spelling.
"""
import json, os, re
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "texts", "homer-odyssey")
T = "{http://www.tei-c.org/ns/1.0}"
NUM = ["первая", "вторая", "третья", "четвёртая", "пятая", "шестая", "седьмая", "восьмая", "девятая", "десятая",
       "одиннадцатая", "двенадцатая", "тринадцатая", "четырнадцатая", "пятнадцатая", "шестнадцатая", "семнадцатая",
       "восемнадцатая", "девятнадцатая", "двадцатая", "двадцать первая", "двадцать вторая", "двадцать третья", "двадцать четвёртая"]


def greek():
    root = ET.parse(os.path.join(D, "raw", "tlg0012.tlg002.perseus-grc2.xml")).getroot()
    out = []
    for b in root.iter(T + "div"):
        if b.get("subtype") != "book":
            continue
        n, lines = int(b.get("n")), {}
        for l in b.iter(T + "l"):
            for note in l.findall(T + "note"):
                note.text, note.tail = "", note.tail  # editor's notes are not Homer
                for c in list(note):
                    note.remove(c)
            m = re.match(r"\d+", l.get("n") or "")
            if m:
                lines[int(m.group())] = " ".join("".join(l.itertext()).split())
        mx = max(lines)
        out.append({"seq": n, "heading": f"Песнь {NUM[n - 1]} (Ῥαψῳδία {n})", "lang": "grc",
                    "body": "\n\n".join(lines.get(i, "[—]") for i in range(1, mx + 1))})
    return out


def russian():
    out = []
    for n in range(1, 25):
        w = open(os.path.join(D, "raw", "zhukovsky", f"{n:02d}.wiki"), encoding="utf-8").read()
        poem = w[w.index("<poem"):w.index("</poem>")]
        poem = poem[poem.index(">") + 1:]
        lines = []
        for x in poem.split("\n"):
            x = re.sub(r"\{\{nr\|\d+\}\}", "", x)
            x = re.sub(r"\{\{разрядка\|([^}]*)\}\}", r"\1", x)
            x = re.sub(r"<[^>]+>", "", x).replace("\u0301", "")
            x = " ".join(x.split())
            if x:
                lines.append(x)
        out.append({"seq": n, "heading": f"Песнь {NUM[n - 1]}", "lang": "ru", "translator": "В. А. Жуковский",
                    "body": "\n\n".join(lines)})
    return out


def write(rows, name, txt):
    with open(os.path.join(D, name), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(D, txt), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(r["heading"] + "\n\n" + r["body"].replace("\n\n", "\n") + "\n\n")


if __name__ == "__main__":
    g, r = greek(), russian()
    write(g, "passages.jsonl", "text.txt")
    write(r, "passages.ru.jsonl", "text.ru.txt")
    for a, b in zip(g, r):
        print(a["seq"], "grc", a["body"].count("\n\n") + 1, "ru", b["body"].count("\n\n") + 1)
