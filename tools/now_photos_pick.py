"""Photos of the stops today: review lists for the pick, and the picks -> stop media.

  py -3 -I -X utf8 tools/now_photos_pick.py review [parts]   crawl/out/commons/now-photos.jsonl -> now-review-<k>.txt
  py -3 -I -X utf8 tools/now_photos_pick.py build            crawl/out/commons/now-picks-*.json -> crawl/out/city-media/now-photos.jsonl

Candidates come from tools/now_photos_find.py; a candidate is numbered within its Wikidata key (1-based, file order).
Picks (made by agents reading the descriptions; a proposal): {"<wikidata>": [[n, "caption in Russian", "why: what it shows"], ...]}.
Output lines carry era "now", kind "photo": enrich_stops.py puts up to 3 of them after the pictures of the time.
"""
import glob, html, json, re, sys
from collections import OrderedDict

BOOK = {"goncharov-1852": "goncharov-pallada", "karamzin-1789": "karamzin-letters"}
TAG = re.compile(r"<[^>]+>")


def load():
    by = OrderedDict()
    for l in open("crawl/out/commons/now-photos.jsonl", encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            by.setdefault(r["wikidata"], []).append(r)
    return by


def review(parts):
    by = load()
    keys = list(by)
    size = -(-len(keys) // parts)
    for k in range(parts):
        with open(f"crawl/out/commons/now-review-{k + 1}.txt", "w", encoding="utf-8") as f:
            for q in keys[k * size:(k + 1) * size]:
                L = by[q]
                f.write(f"\n## {q} | {L[0]['name']} | {L[0]['journey']} | stop key {L[0]['key']}\n")
                for n, r in enumerate(L, 1):
                    t = r["page"].rsplit("File:", 1)[-1]
                    f.write(f"{n} | {r['src']} | {t[:100]} | {r['desc'][:170]} | {r['date'][:20]} | {r['w']}x{r['h']} | {', '.join(r['cats'][:4])[:140]}\n")
        print(f"now-review-{k + 1}.txt", len(keys[k * size:(k + 1) * size]), "places")


def who(a):  # the author line of the file page without markup, user-page notes and e-mail addresses
    a = re.sub(r"\[[^\]]*\]|\((talk|обсуждение)\)|\S+@\S+|\S+ at gmail\.com", "", html.unescape(TAG.sub("", a)))
    return " ".join(a.split()).strip(" ,;:") or "автор не указан"


def year(d):
    m = re.search(r"(19|20)\d\d", d or "")
    return int(m.group(0)) if m else None


def build():
    by, out, bad = load(), [], 0
    js = {}  # the finder looks a key up once; here every journey with a stop of that key gets the photo
    for j in BOOK:
        for s in json.load(open(f"proto/map/data/{j}.json", encoding="utf-8"))["stops"]:
            if s.get("wikidata"):
                js.setdefault(s["wikidata"], set()).add(j)
    for p in sorted(glob.glob("crawl/out/commons/now-picks-*.json")):
        for q, lst in json.load(open(p, encoding="utf-8")).items():
            for n, cap, why in lst[:3]:
                L = by.get(q, [])
                if not 1 <= int(n) <= len(L):
                    bad += 1; continue
                r = L[int(n) - 1]
                for j in sorted(js.get(q, {r["journey"]})):
                    out.append({"book": BOOK[j], "place": r["name"], "place_wikidata": q, "kind": "photo", "era": "now",
                                "title": cap, "author": who(r["author"]), "year": year(r["date"]),
                                "institution": "Wikimedia Commons", "page_url": r["page"], "file_url": r["file_url"],
                                "licence": r["license"], "notes": why})
    # a place both travellers saw (London) gets the photo for each book: the stop list of each journey is separate
    seen = set()
    with open("crawl/out/city-media/now-photos.jsonl", "w", encoding="utf-8") as f:
        for x in out:
            k = (x["book"], x["page_url"])
            if k not in seen:
                seen.add(k); f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print("photos:", len(seen), "bad picks:", bad)


if __name__ == "__main__":
    review(int(sys.argv[2]) if len(sys.argv) > 2 else 3) if sys.argv[1] == "review" else build()
