"""A book in its original language with a translation in parallel (the same § numbers in both texts).

texts/<book>/parallel.json names the file of the translation (one block per verse, like passages.jsonl), its author, the lines
where the numbering drifts and the names of people in it. Books without that file are not touched.
  P = load(book)                      None when the book has no parallel translation
  P.passage(9, 39, 61)                {"para", "orig", "tr", "by", "lang"} - whole verses, "…" where a sentence is cut
  P.around(9, 505, "laertes", form)   the same for the sentence(s) around a mention of a person
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
END_O = re.compile(r"[.;·!?][»”’\"]?$")
END_T = re.compile(r"[.!?;:…][»”\"]?$")
FULL_T = re.compile(r"[.!?…][»”\"]?$")


def rd(p):
    return {json.loads(l)["seq"]: json.loads(l)["body"].split("\n\n") for l in open(p, encoding="utf-8") if l.strip()}


class Parallel:
    def __init__(self, book):
        d = os.path.join(ROOT, "texts", book)
        self.c = json.load(open(os.path.join(d, "parallel.json"), encoding="utf-8"))
        self.o, self.t = rd(os.path.join(d, "passages.jsonl")), rd(os.path.join(d, self.c["file"]))
        self.by, self.lang = self.c["by"], self.c["lang"]
        self.times, self.rec = {}, {}
        rp = os.path.join(d, "audio", "recordings.json")  # a public-domain reading of the original (tools/audio/)
        if os.path.exists(rp):
            self.rec = json.load(open(rp, encoding="utf-8"))
            for b in self.rec["books"]:
                tp = os.path.join(d, "audio", "times", b + ".json")
                if os.path.exists(tp):
                    self.times[int(b)] = json.load(open(tp, encoding="utf-8"))

    def audio(self, b, a, z):
        """where verses a..z sound in the recording: {"src", "from", "to", "v": start of every verse, "page", "by", "source"}; None when the book is not aligned"""
        t = self.times.get(b)
        if not t:
            return None
        r = self.rec["books"][str(b)]
        end = t["starts"][z] if z < len(t["starts"]) else t["end"]
        return {"src": f"https://archive.org/download/{r['id']}/{r['file']}", "page": r["page"], "from": t["starts"][a - 1], "to": end,
                "v": t["starts"][a - 1:z], "by": self.rec["by_ru"], "source": self.rec["source"], "accent": self.rec.get("accent_ru")}

    def shift(self, b, v):
        s = 0
        for frm, k in self.c.get("shift", {}).get(str(b), []):
            if v >= frm:
                s = k
        return s

    @staticmethod
    def cut(lines, a, z, end):
        """verses a..z (from 1) as text; "…" where the sentence began earlier or goes on"""
        t = "\n".join(x.strip() for x in lines[a - 1:z])
        if a > 1 and not end.search(lines[a - 2].strip()):
            t = "…" + t
        if not end.search(lines[z - 1].strip()):
            t = t.rstrip(",") + "…"
        return t

    def passage(self, b, a, z, ta=None, tz=None):
        o, t = self.o[b], self.t[b]
        ta, tz = ta or max(1, a + self.shift(b, a)), tz or min(len(t), z + self.shift(b, z))
        r = {"para": f"§ {b}.{a}" + (f"–{z}" if z > a else ""), "orig": self.cut(o, a, z, END_O), "tr": self.cut(t, ta, tz, END_T),
             "by": self.by, "lang": self.lang}
        au = self.audio(b, a, z)
        return {**r, "audio": au} if au else r

    @staticmethod
    def grow(lines, a, z, end, up, down, least):
        k = 0
        while a > 1 and k < up and not end.search(lines[a - 2].strip()):
            a -= 1; k += 1
        k = 0
        while z < len(lines) and (k < down) and (not end.search(lines[z - 1].strip()) or z - a + 1 < least):
            z += 1; k += 1
        return a, z

    def around(self, b, v, key=None):
        o, t = self.o[b], self.t[b]
        c = min(len(t), max(1, v + self.shift(b, v)))
        nm = self.c.get("names", {}).get(key or "")
        named = True
        if nm:  # the translation may name the person a few lines away
            hit = [i for i in sorted(range(max(1, c - 5), min(len(t), c + 5) + 1), key=lambda i: abs(i - c)) if re.search(nm, t[i - 1])]
            named = bool(hit)
            h = hit[0] if hit else c
        else:
            h = c
        a, z = self.grow(t, min(c, h), max(c, h), FULL_T, 5, 5, 3)
        oa, oz = self.grow(o, v, v, END_O, 4, 5, 3)
        # the same span of verses in both, so that nothing is shown in one language only
        s = self.shift(b, v)
        oa, oz = min(oa, a - s), max(oz, z - s)
        oa, oz = max(1, oa), min(len(o), oz)
        a, z = max(1, min(a, oa + s)), min(len(t), max(z, oz + s))
        r = self.passage(b, oa, oz, a, z)
        r["named"] = named
        return r


def load(book):
    return Parallel(book) if os.path.exists(os.path.join(ROOT, "texts", book, "parallel.json")) else None
