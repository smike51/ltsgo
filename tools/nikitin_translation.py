"""Our modern Russian translation of «Хожение за три моря» -> texts/nikitin-khozhenie/passages.ru.jsonl + parallel.json.

  py -3 -I -X utf8 tools/nikitin_translation.py

In: crawl/out/nikitin-translate/part-<seq>.json ({seq, paras, notes}; agents by crawl/TASK-nikitin-translate.md - a proposal, not checked
by an editor or a turkologist). The number of paragraphs must equal the original's, so § is the same in both texts.
The translation is the main text for the reader (parallel.json "reader": "tr"); the Old Russian is shown under «Оригинал».
Notes of the translators (doubtful words, Turkic phrases) -> texts/nikitin-khozhenie/translation-notes.json.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "texts", "nikitin-khozhenie")
BY = "наш перевод (LTSGO, 2026; не проверен редактором)"
orig = [json.loads(l) for l in open(os.path.join(D, "passages.jsonl"), encoding="utf-8")]
notes, bad = [], []
with open(os.path.join(D, "passages.ru.jsonl"), "w", encoding="utf-8", newline="\n") as f:
    for p in orig:
        t = json.load(open(os.path.join(ROOT, "crawl", "out", "nikitin-translate", f"part-{p['seq']}.json"), encoding="utf-8"))
        n = len(p["body"].split("\n\n"))
        if len(t["paras"]) != n:
            bad.append((p["seq"], n, len(t["paras"])))
        paras = [" ".join(x.split()) for x in t["paras"]]
        f.write(json.dumps({"seq": p["seq"], "heading": p["heading"], "lang": "ru", "translator": BY, "body": "\n\n".join(paras)}, ensure_ascii=False) + "\n")
        notes += [{"para": f"§ {p['seq']}.{x['para']}", "text": x["text"]} for x in t.get("notes", [])]
if bad:
    sys.exit(f"paragraph counts differ (part, original, translation): {bad}")
json.dump({"_note": "Our translation in parallel with the Old Russian text (tools/parallel.py, tools/nikitin_translation.py): the same § in both.",
           "file": "passages.ru.jsonl", "lang": "orv", "lang_ru": "древнерусский", "lang_tr": "ru", "by": BY, "reader": "tr", "shift": {}, "names": {}},
          open(os.path.join(D, "parallel.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(notes, open(os.path.join(D, "translation-notes.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("parts", len(orig), "notes", len(notes))
