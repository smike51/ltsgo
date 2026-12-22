"""Corrections of the recognised Russian text of Clavijo, proposed chunk by chunk (crawl/TASK-clavijo-pass.md):
crawl/out/clavijo/fixes-*.json -> texts/clavijo-samarkand/fixes.ru.json, which tools/clavijo_text.py applies.

  py -3 -I -X utf8 tools/clavijo_fixes.py

Only repairs of recognition pass by themselves: the new words must stay close to the old ones (letters changed: at most a third, or three).
Everything else goes to crawl/out/clavijo/fixes-doubtful.json, to be read by eye; what is accepted there gets "ok": true and passes next time.
"""
import difflib, glob, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = os.path.join(ROOT, "crawl", "out", "clavijo")
let = lambda s: re.sub(r"[^а-яёa-z0-9]", "", s.lower())


def near(a, b):
    a, b = let(a), let(b)
    if a == b:
        return True
    n = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes() if op != "equal")
    return n <= max(3, len(a) // 3)


dp = os.path.join(O, "fixes-doubtful.json")
seen = {(d["p"], d["wrong"], d["right"]): d.get("ok") for d in json.load(open(dp, encoding="utf-8"))} if os.path.exists(dp) else {}
good, doubt = [], []
for f in sorted(glob.glob(os.path.join(O, "fixes-[0-9]*.json"))):
    for x in json.load(open(f, encoding="utf-8")):
        k = (x["p"], x["wrong"], x["right"])
        x = dict(zip(("p", "wrong", "right"), k))
        if near(x["wrong"], x["right"]) or seen.get(k):
            good.append(x)
        else:
            doubt.append({**x, "ok": seen.get(k)})
json.dump(good, open(os.path.join(ROOT, "texts", "clavijo-samarkand", "fixes.ru.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=0)
json.dump(doubt, open(dp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=0)
print("accepted", len(good), "doubtful", len(doubt), "of them not looked at", sum(d["ok"] is None for d in doubt))
