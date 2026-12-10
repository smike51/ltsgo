"""Candidates for pictures from open-access museum collections with free APIs and no key, all CC0:
Art Institute of Chicago, Cleveland Museum of Art, The Met; and Europeana (key EUROPEANA_API_KEY in the environment).

  py -3 -I -X utf8 tools/museum_find.py <queries.json> <out.jsonl> [per_query]

queries.json: {"<theme id>": ["english search words", ...], ...}
out.jsonl:    one line per candidate {"theme", "query", "source", "page", "file_url", "title", "author", "date", "license"}
Only public-domain / CC0 objects with an image are kept. The list is a proposal: the next step picks from it.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "text-archive/0.1", "AIC-User-Agent": "text-archive/0.1"}


def get(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            time.sleep(45 if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    return {}


def aic(q, n):
    d = get("https://api.artic.edu/api/v1/artworks/search?" + urllib.parse.urlencode({
        "q": q, "query[term][is_public_domain]": "true", "limit": n,
        "fields": "id,title,artist_display,date_display,image_id,is_public_domain"}))
    for a in d.get("data") or []:
        if a.get("image_id") and a.get("is_public_domain"):
            yield {"source": "Art Institute of Chicago", "page": f"https://www.artic.edu/artworks/{a['id']}",
                   "file_url": f"https://www.artic.edu/iiif/2/{a['image_id']}/full/843,/0/default.jpg",
                   "title": a.get("title"), "author": " ".join((a.get("artist_display") or "").split()), "date": a.get("date_display"),
                   "license": "CC0 (public domain)"}


def cma(q, n):
    d = get("https://openaccess-api.clevelandart.org/api/artworks/?" + urllib.parse.urlencode({"q": q, "cc0": 1, "has_image": 1, "limit": n}))
    for a in d.get("data") or []:
        img = ((a.get("images") or {}).get("web") or {}).get("url")
        if img and a.get("share_license_status") == "CC0":
            yield {"source": "Cleveland Museum of Art", "page": a.get("url"), "file_url": img, "title": a.get("title"),
                   "author": "; ".join(c.get("description", "") for c in a.get("creators") or []), "date": a.get("creation_date"),
                   "license": "CC0 (public domain)"}


def met(q, n):
    d = get("https://collectionapi.metmuseum.org/public/collection/v1/search?" + urllib.parse.urlencode({"q": q, "hasImages": "true"}))
    k = 0
    for oid in (d.get("objectIDs") or [])[:n * 3]:
        time.sleep(0.3)
        o = get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        if o.get("isPublicDomain") and o.get("primaryImageSmall"):
            yield {"source": "The Metropolitan Museum of Art", "page": o.get("objectURL"), "file_url": o.get("primaryImageSmall"),
                   "title": o.get("title"), "author": o.get("artistDisplayName") or "автор неизвестен", "date": o.get("objectDate"),
                   "license": "CC0 (public domain)"}
            k += 1
            if k >= n:
                return


def europeana(q, n):
    key = os.environ.get("EUROPEANA_API_KEY")  # from «Ключи» (ai-stack .env), passed in the environment, never written down
    if not key:
        return
    d = get("https://api.europeana.eu/record/v2/search.json?" + urllib.parse.urlencode(
        {"wskey": key, "query": q, "reusability": "open", "media": "true", "qf": "TYPE:IMAGE", "rows": n * 2, "profile": "rich"}))
    k = 0
    for a in d.get("items") or []:
        rights = (a.get("rights") or [""])[0]
        img = (a.get("edmIsShownBy") or [None])[0]
        if not img or not re.search(r"publicdomain|/by/|/by-sa/|/zero/", rights):
            continue
        lic = "Public domain" if "publicdomain" in rights or "/zero/" in rights else ("CC BY-SA" if "by-sa" in rights else "CC BY")
        yield {"source": "Europeana · " + ((a.get("dataProvider") or [""])[0]), "page": a.get("guid"), "file_url": img,
               "title": (a.get("title") or [""])[0], "author": (a.get("dcCreator") or ["автор неизвестен"])[0],
               "date": str((a.get("year") or [""])[0]), "license": lic, "rights_url": rights}
        k += 1
        if k >= n:
            return


def harvard(q, n):
    """Harvard Art Museums: images are not CC0 - taken for a non-commercial educational site with the museum's credit line,
    by the owner's decision (10.12.2026). Only objects with imagepermissionlevel 0 (free to show)."""
    key = os.environ.get("HARVARD_ART_API")  # onpoint/site .env, passed in the environment, never written down
    if not key:
        return
    d = get("https://api.harvardartmuseums.org/object?" + urllib.parse.urlencode(
        {"apikey": key, "keyword": q, "hasimage": 1, "size": n * 3,
         "fields": "title,people,dated,primaryimageurl,url,imagepermissionlevel,creditline,culture,classification"}))
    k = 0
    for a in d.get("records") or []:
        if a.get("imagepermissionlevel") != 0 or not a.get("primaryimageurl"):
            continue
        who = ", ".join(p.get("name", "") for p in (a.get("people") or [])[:2]) or "автор неизвестен"
        yield {"source": "Harvard Art Museums", "page": a.get("url"), "file_url": a["primaryimageurl"] + "?width=1200",
               "title": a.get("title") or "", "author": who, "date": a.get("dated") or "",
               "license": "Harvard Art Museums; " + (a.get("creditline") or "") + "; © President and Fellows of Harvard College; некоммерческое образовательное использование",
               "desc": " · ".join(x for x in (a.get("classification"), a.get("culture")) if x)}
        k += 1
        if k >= n:
            return


def main():
    qs = json.load(open(sys.argv[1], encoding="utf-8"))
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    seen = set()
    try:
        for l in open(sys.argv[2], encoding="utf-8"):
            r = json.loads(l); seen.add((r["theme"], r["query"], r.get("source_api")))
    except FileNotFoundError:
        pass
    out = open(sys.argv[2], "a", encoding="utf-8", newline="\n")
    for theme, queries in qs.items():
        for q in queries:
            srcs = [x for x in os.environ.get("MUSEUMS", "aic,cma,met,europeana").split(",")]
            for name, fn in [(k, v) for k, v in (("aic", aic), ("cma", cma), ("met", met), ("europeana", europeana), ("harvard", harvard)) if k in srcs]:
                if (theme, q, name) in seen:
                    continue
                got = 0
                for c in fn(q, per):
                    out.write(json.dumps({"theme": theme, "query": q, "source_api": name, **c}, ensure_ascii=False) + "\n"); got += 1
                if not got:
                    out.write(json.dumps({"theme": theme, "query": q, "source_api": name, "page": None}, ensure_ascii=False) + "\n")
                out.flush()
                time.sleep(1)


main()
