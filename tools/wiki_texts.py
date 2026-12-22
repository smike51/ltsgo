"""Full plain texts of Wikipedia articles for the agents that write place pages: they quote from files, not from the net
(no 429, and tools/check_place_quotes.py compares every quote with the same text).

  py -3 -I -X utf8 tools/wiki_texts.py <titles.json> <folder>

titles.json: {"<key>": ["English title", "ru:Русский заголовок", ...]}. For an English title the Russian article is taken too.
The wikitext of 40 articles comes in one request and is turned into plain text here (templates, tables and notes are dropped).
Writes <folder>/<lang>-<Title>.txt (first line: the url) and <folder>/index.json {"<key>": [file, ...]}. Articles already there are kept.
"""
import html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "ltsgo-kb/0.1"}


def get(lang, params):
    data = urllib.parse.urlencode({**params, "format": "json", "formatversion": 2}).encode()
    for _ in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php", data=data, headers=UA), timeout=90) as r:
                time.sleep(3)
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(int(e.headers.get("retry-after") or 30) + 2)
        except Exception:
            time.sleep(5)
    sys.exit(f"{lang}.wikipedia.org does not answer")


def tpl(m):
    a = [x.strip() for x in m[1].split("|")]
    n = a[0].lower()
    if n in ("convert", "cvt") and len(a) > 2: return f"{a[1]} {a[2]}"
    if n in ("lang", "langx", "transl", "transliteration") and len(a) > 2: return a[-1]
    if n in ("circa", "c.") : return "c. " + (a[1] if len(a) > 1 else "")
    if n in ("reign", "r.") : return "r. " + "–".join(a[1:3])
    if n in ("nowrap", "nobr", "s", "blockquote", "quote", "цитата", "начало цитаты") and len(a) > 1: return a[1]
    return ""


def plain(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>|<(gallery|math|timeline)[^>]*>.*?</\1>", "", t, flags=re.S | re.I)
    for _ in range(12):
        n = re.sub(r"\{\{([^{}]*)\}\}", tpl, t)
        if n == t: break
        t = n
    for _ in range(4): t = re.sub(r"\{\|(?:(?!\{\|).)*?\|\}", "", t, flags=re.S)
    for _ in range(3): t = re.sub(r"\[\[(?:File|Image|Файл|Изображение|Category|Категория):(?:[^\[\]]|\[\[[^\[\]]*\]\]|\[[^\[\]]*\])*\]\]", "", t, flags=re.I)
    t = re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", t)
    t = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", t)
    t = re.sub(r"'{2,}", "", re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"\(\s*[;,]?\s*\)", "", html.unescape(t)).replace("\u0301", "").replace("\u00a0", " ")
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", re.sub(r" +([,.;)])", r"\1", t))).strip()


def main():
    want, out = json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    load = lambda n: json.load(open(os.path.join(out, n), encoding="utf-8")) if os.path.exists(os.path.join(out, n)) else {}
    idx, done = load("index.json"), load("titles.json")  # done: "lang:title asked" -> [file, Russian title]

    def take(lang, titles):
        titles = [t for t in dict.fromkeys(titles) if f"{lang}:{t}" not in done]
        for i in range(0, len(titles), 40):
            part, pages, moved, cont = titles[i:i + 40], {}, {}, {}
            while True:
                r = get(lang, {"action": "query", "titles": "|".join(part), "redirects": 1, "prop": "revisions|langlinks|pageprops", "rvprop": "content",
                               "rvslots": "main", "lllang": "ru", "lllimit": "max", "ppprop": "disambiguation", **cont})
                q = r.get("query", {})
                for x in q.get("normalized", []) + q.get("redirects", []): moved[x["from"]] = x["to"]
                for p in q.get("pages", []): pages.setdefault(p["title"], {}).update(p)
                if "continue" not in r: break
                cont = r["continue"]
            for t in part:
                e = t
                for _ in range(3): e = moved.get(e, e)
                p = pages.get(e, {})
                if not p.get("revisions") or "disambiguation" in p.get("pageprops", {}):
                    print("no article:" if not p.get("revisions") else "disambiguation:", lang, t, flush=True)
                    continue
                name = f"{lang}-" + re.sub(r'[\\/:*?"<>|\s]', "_", e) + ".txt"
                with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(e.replace(" ", "_"), safe="_(),'") + "\n\n" + plain(p["revisions"][0]["slots"]["main"]["content"]))
                done[f"{lang}:{t}"] = [name, (p.get("langlinks") or [{}])[0].get("title") if lang == "en" else None]

    en = [t for v in want.values() for t in v if not t.startswith("ru:")]
    take("en", en)
    take("ru", [t[3:] for v in want.values() for t in v if t.startswith("ru:")] + [done[f"en:{t}"][1] for t in en if done.get(f"en:{t}", [0, 0])[1]])
    for key, v in want.items():
        files = []
        for t in v:
            x = done.get(t if t.startswith("ru:") else "en:" + t)
            if x: files += [x[0]] + ([done["ru:" + x[1]][0]] if x[1] and "ru:" + x[1] in done else [])
        idx[key] = list(dict.fromkeys(files))
    for n, d in (("index.json", idx), ("titles.json", done)):
        with open(os.path.join(out, n), "w", encoding="utf-8", newline="\n") as fh: json.dump(d, fh, ensure_ascii=False, indent=1)
    print("keys", len(want), "articles", len(done), "keys without articles:", [k for k in want if not idx[k]] or "-")


main()
