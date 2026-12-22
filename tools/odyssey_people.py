"""Profiles of the main people of the Odyssey (crawl/out/profiles/<key>.json, book "homer-odyssey") — proposals.

Usage: py -3 -X utf8 tools/odyssey_people.py   then   py -3 -I -X utf8 tools/build_people.py
Each book quote is a passage of the Greek text ("text") with Zhukovsky's verses of the same numbers ("tr"): kb/staging/homer-odyssey/
passages.hand.json says which, tools/parallel.py reads both texts. Portraits: PORTRAIT in tools/odyssey_pictures.py.
Reader links: Wikipedia (ru; en where ru has only a disambiguation page or no article).
"""
import json, os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parallel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = "homer-odyssey"
ru = lambda t: "https://ru.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"))
en = lambda t: "https://en.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"))

# key: (name, wikidata, wiki, lead, role)
P = {
 "odysseus": ("Одиссей", "Q47231", ru("Одиссей"),
   "Царь Итаки, сын Лаэрта, герой Троянской войны; десять лет добирается домой и возвращается один, потеряв все корабли и спутников.",
   "Путешественник этой книги. О своих скитаниях от Трои до Огигии он сам рассказывает при дворе феаков (песни 9–12) — поэтому на карте порядок остановок не совпадает с порядком песен."),
 "penelope": ("Пенелопа", "Q165769", ru("Пенелопа"),
   "Жена Одиссея, двадцать лет ждущая его на Итаке и обманывающая женихов.",
   "Ждёт мужа во дворце на Итаке."),
 "telemachus": ("Телемах", "Q192482", ru("Телемах"),
   "Сын Одиссея и Пенелопы; в песнях 1–4 сам отправляется в Пилос и Спарту искать вести об отце.",
   "Его путешествие (Пилос, Спарта) — второй маршрут поэмы, на карту пока не нанесён."),
 "athena": ("Афина", "Q37122", ru("Афина"),
   "Богиня мудрости, покровительница Одиссея и Телемаха.",
   "Ведёт Одиссея к феакам и на Итаке. В 7.80 «Ἀθήνην» — город Афины, не богиня: эта форма там не считается упоминанием."),
 "poseidon": ("Посейдон", "Q41127", ru("Посейдон"),
   "Бог моря, отец Полифема; из-за ослеплённого сына гонит Одиссея по морям.",
   "Главный противник путешествия."),
 "polyphemus": ("Полифем", "Q193567", ru("Полифем"),
   "Циклоп, сын Посейдона, которого Одиссей ослепил, назвавшись «Никто».",
   "Пещера Полифема — стоянка «Земля циклопов»."),
 "circe": ("Цирцея (Кирка)", "Q187602", ru("Кирка (мифология)"),
   "Волшебница с острова Ээя, превратившая спутников Одиссея в свиней; Одиссей прожил у неё год.",
   "Отправляет Одиссея в Аид и рассказывает путь мимо сирен, Сциллы и Харибды."),
 "calypso": ("Калипсо", "Q48961", ru("Калипсо"),
   "Нимфа, дочь Атланта, семь лет державшая Одиссея на острове Огигия.",
   "Отпускает его на плоту по велению Зевса."),
 "nausicaa": ("Навсикая", "Q135224", ru("Навсикая"),
   "Царевна феаков, дочь Алкиноя; находит Одиссея на берегу после кораблекрушения.",
   "Встреча у реки на Схерии."),
 "alcinous": ("Алкиной", "Q496595", en("Alcinous"),
   "Царь феаков на Схерии, при дворе которого Одиссей рассказывает о своих скитаниях.",
   "Даёт корабль, который за одну ночь доставляет Одиссея на Итаку."),
 "eumaeus": ("Евмей", "Q1333846", ru("Евмей"),
   "Свинопас Одиссея, верный слуга; первым принимает вернувшегося хозяина, не узнав его.",
   "Его хижина у источника Аретусы — стоянка на Итаке."),
}


def main():
    os.makedirs(f"{ROOT}/crawl/out/profiles", exist_ok=True)
    par = parallel.load(B)
    read = json.load(open(f"{ROOT}/kb/staging/{B}/passages.hand.json", encoding="utf-8"))["people"]
    pp = f"{ROOT}/kb/staging/{B}/portraits.json"
    portraits = json.load(open(pp, encoding="utf-8")) if os.path.exists(pp) else {}
    for k, (name, q, wiki, lead, role) in P.items():
        bq = []
        for b, a, z, why in read[k]:
            x = par.passage(b, a, z)
            bq.append({"para": x["para"], "text": x["orig"], "tr": x["tr"], "by": x["by"], "lang": x["lang"], "why": why, **({"audio": x["audio"]} if "audio" in x else {})})
        p = {"key": k, "book": B, "wikidata": q, "name": name, "also": [], "born": None, "died": None, "portrait": portraits.get(k),
             "lead": lead, "role_title": "В «Одиссее»", "role_text": {"text": role}, "book_quotes": bq,
             "sources": [{"n": 1, "title": "Википедия", "url": wiki, "lang": wiki[8:10], "kind": "wikipedia"}],
             "wiki_best": wiki, "status": "proposal",
             "why": "Предложение редактору (21.12.2026, проверка «Одиссеи»): вводка и роль написаны по поэме и известной статье "
                    "Википедии, дословно со статьёй не сверены; стихи — из греческого текста (Murray 1919) и Жуковского по тем же номерам. "
                    "Мифологический персонаж: годы жизни не ставятся."}
        json.dump(p, open(f"{ROOT}/crawl/out/profiles/{k}.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print(len(P), "profiles")


if __name__ == "__main__":
    main()
