"""Pictures of the Odyssey from old masters: the hand-made choice (every one was looked at) -> the records the map reads.

  py -3 -I -X utf8 tools/odyssey_pictures.py [--offline]

PICK / HEROES below: Commons file, title in Russian, painter, year, why it stands here. Licence, uploader and file address come
from the Commons API (two requests, kept in crawl/out/commons/odyssey-picked.json; --offline reads that file).
Output: crawl/out/city-media/odyssey-paintings.jsonl (stops), kb/staging/homer-odyssey/portraits.json (hero pages).
"""
import html, json, os, re, sys, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "crawl/out/commons/odyssey-picked.json")
ALL = "Alessandro allori, storie di ulisse, 1574-76, loggetta "
TH = " De werken van Odysseus (serietitel), RP-P-OB-66.%d.jpg"
VT = "Теодор ван Тюльден по Франческо Приматиччо"
VTN = " Гравюра повторяет фреску галереи Улисса в Фонтенбло; сама галерея не сохранилась."
AL = "Алессандро Аллори"

PICK = {
 "Троя (Илион)": [
  ("Giovanni Domenico Tiepolo - The Procession of the Trojan Horse in Troy - WGA22382.jpg", "Троянского коня ввозят в город", "Джованни Доменико Тьеполо", "ок. 1760", "Хитрость Одиссея, которой кончилась война: отсюда начинается путь домой."),
  ("GD Tiepolo Construction du cheval de Troie.jpg", "Постройка Троянского коня", "Джованни Доменико Тьеполо", "ок. 1760", "Коня строят под стенами Трои."),
  ("J G Trautmann Das brennende Troja.jpg", "Горящая Троя", "Иоганн Георг Траутман", "XVIII в.", "Город, из которого уходят корабли Одиссея."),
  ("De Grieken gaan aan boord na de val van Troje" + TH % 732, "Греки садятся на корабли после падения Трои", VT, "1632–1633", "Самое начало пути." + VTN)],
 "Исмар, город киконов": [
  ("Odysseus vecht met de Kikonen" + TH % 735, "Одиссей сражается с киконами", VT, "1632–1633", "Первая стоянка и первый бой." + VTN)],
 "Земля лотофагов": [
  ("Robert Duncanson - Land of the Lotos Eaters.JPG", "Земля лотофагов", "Роберт Скотт Дункансон", "1861", "Страна, где забывают о возвращении."),
  ("The Lotus Eaters, by Thomas Moran, 1895, oil on canvas - Portland Museum of Art - Portland, Maine - DSC04269.jpg", "Лотофаги", "Томас Моран", "1895", "Берег лотофагов, каким его вообразил пейзажист."),
  ("Odysseus in het land van de lotuseters" + TH % 736, "Одиссей в стране лотофагов", VT, "1632–1633", "Спутников уводят обратно к кораблям." + VTN)],
 "Земля циклопов, пещера Полифема": [
  ("Arnold Böcklin - Odysseus und Polyphemus (1896).jpg", "Одиссей и Полифем", "Арнольд Бёклин", "1896", "Ослеплённый циклоп бросает скалу вслед кораблю."),
  ("Turner - Ulysses deriding Polyphemus 1829.jpg", "Улисс насмехается над Полифемом", "Уильям Тёрнер", "1829", "Одиссей с корабля называет циклопу своё имя."),
  ("Constantin Hansen - Ulysses i kyklopen Polyphems hule - 1835.png", "Улисс в пещере циклопа Полифема", "Константин Хансен", "1835", "Полифему подносят вино."),
  ("Eckersberg, Christoffer Wilhelm, Ulysses Fleeing the Cave of Polyphemus, 1812.jpg", "Улисс бежит из пещеры Полифема", "Кристоффер Вильгельм Эккерсберг", "1812", "Последним из пещеры выходит сам Одиссей."),
  ("Jacob jordaens, ulisse nella grotta di polifemo, 1630-35 (mosca, museo pushkin).jpg", "Одиссей в пещере Полифема", "Якоб Йорданс", "1630–1635", "Спутники прячутся под овцами. Картина — в Пушкинском музее в Москве.")],
 "Эолия, остров Эола": [
  ("Isaac Moillon - Éole donnant les vents à Ulysse.jpg", "Эол отдаёт ветры Улиссу", "Исаак Муайон", "XVII в.", "Царь ветров дарит Одиссею мех со всеми ветрами."),
  (ALL + "est 05 ulisse riceve da eolo l'otre che contiene i venti (l. 10) 3.jpg", "Одиссей получает от Эола мех с ветрами", AL, "1574–1576", "Фреска цикла об Одиссее, Флоренция."),
  ("Jan van der Straet Odysseus in the Cave of the Winds.jpg", "Одиссей в пещере ветров", "Ян ван дер Страт (Страданус)", "1590-е", "Мех с ветрами грузят на корабль.")],
 "У берегов Итаки": [
  ("Odysseus metgezellen openen de zak met winden" + TH % 747, "Спутники Одиссея развязывают мех с ветрами", VT, "1632–1633", "Итака уже видна, но Одиссей заснул, и ветры вырвались на волю." + VTN)],
 "Телепил, город лестригонов": [
  ("Römischer Meister um 125 v. Chr. 001.jpg", "Лестригоны нападают на корабли", "Неизвестный римский мастер", "ок. 60–40 до н. э.", "Античная фреска из дома на Виа Грациоза в Риме: ближе к Гомеру живопись почти не сохранилась."),
  ("Laestrygonians Hurling Rocks at the Fleet of Odysseus.jpg", "Лестригоны забрасывают флот Одиссея скалами", "Неизвестный римский мастер", "конец I в. до н. э.", "Другая часть того же римского цикла."),
  ("Odysseus in het land van de Laistrygonen" + TH % 748, "Одиссей в стране лестригонов", VT, "1632–1633", "Гибель одиннадцати кораблей." + VTN)],
 "Ээя, остров Цирцеи": [
  ("Circe Offering the Cup to Odysseus.jpg", "Цирцея подаёт чашу Одиссею", "Джон Уильям Уотерхаус", "1891", "В зеркале за спиной Цирцеи отражается сам Одиссей."),
  ("Circe by Wright Barker (1889).jpg", "Цирцея", "Райт Баркер", "1889", "Львы и волки у порога её дома — как в поэме."),
  ("Circe and her swine by Briton Rivière (1896).jpg", "Цирцея и её свиньи", "Бритон Ривьер", "1896", "Спутники Одиссея, превращённые в свиней."),
  ("Wilhelm Schubert van Ehrenberg, animals by Carl Borromäus Andreas Ruthart - Ulysses at the Palace of Circe - 71.PA.20 - J. Paul Getty Museum.jpg", "Улисс во дворце Цирцеи", "Вильгельм Шуберт ван Эренберг, звери — Карл Рутхарт", "1667", "Дворец в лесу и зачарованные звери.")],
 "Край киммерийцев, вход в Аид": [
  ("Johann Heinrich Füssli 063.jpg", "Тиресий является Одиссею во время жертвоприношения", "Иоганн Генрих Фюссли", "1780–1785", "Ради слов этого прорицателя Одиссей и приплыл к краю мира."),
  ("Nicolai Abildgaard - Odysseus Takes Counsel with Teiresias. From Homer´s Odyssey - KMS1837 - Statens Museum for Kunst.jpg", "Одиссей спрашивает совета у Тиресия", "Николай Абильгор", "до 1809", "Разговор с тенью прорицателя."),
  (ALL + "est 07 ulisse incontra tiresia agli inferi (l. 11) 1.jpg", "Одиссей встречает Тиресия в подземном мире", AL, "1574–1576", "Фреска цикла об Одиссее, Флоренция.")],
 "Остров сирен": [
  ("John William Waterhouse - Ulysses and the Sirens - Google Art Project.jpg", "Улисс и сирены", "Джон Уильям Уотерхаус", "1891", "Сирены — птицы с женскими лицами, как на античных вазах."),
  ("Ulysses and the Sirens by H.J. Draper.jpg", "Улисс и сирены", "Герберт Джеймс Дрейпер", "ок. 1909", "Одиссей привязан к мачте, гребцы с залепленными ушами."),
  ("Ulysses And The Sirens by Léon Belly.jpg", "Улисс и сирены", "Леон Белли", "1867", "Одиссей рвётся из верёвок."),
  ("The Sirens and Ulysses by William Etty, 1837.jpg", "Сирены и Улисс", "Уильям Этти", "1837", "У ног сирен — кости тех, кто заслушался.")],
 "Сцилла и Харибда": [
  ("Johann Heinrich Füssli 054.jpg", "Одиссей перед Сциллой и Харибдой", "Иоганн Генрих Фюссли", "1794–1796", "Пролив между двумя чудовищами. Картина из цикла к «Потерянному раю» Мильтона, где этот путь помянут."),
  ("Renan, Ary Ernest - Charybde et Scylla - CSR P 17 - Musée de la Vie romantique.jpg", "Харибда и Сцилла", "Ари Ренан", "1894", "Два чудовища в волнах."),
  (ALL + "est 09 passaggio dello stretto di messina tra scilla e cariddi (l. 12) 2.jpg", "Проход между Сциллой и Харибдой", AL, "1574–1576", "Сцилла хватает гребцов. Фреска цикла об Одиссее, Флоренция."),
  ("Adolf Hiremy-Hirschl - Zwischen Skylla und Charybdis.jpg", "Между Сциллой и Харибдой", "Адольф Хиреми-Хиршль", "ок. 1910", "Корабль в тесноте между скалами.")],
 "Тринакия, остров Гелиоса": [
  ("Pellegrino Tibaldi 001.jpg", "Спутники Одиссея убивают быков Гелиоса", "Пеллегрино Тибальди", "1554–1556", "Запретные быки бога солнца. Фреска в палаццо Поджи, Болонья."),
  ("Preller-Odysseus-Zyklus DSC8868.jpg", "Быки Гелиоса, из цикла об Одиссее", "Фридрих Преллер Старший", "1834–1836", "Настенный цикл по «Одиссее»."),
  ("Ulysses and the Cattle of Helios.jpg", "Одиссей и быки Гелиоса", "Ян ван дер Страт (Страданус)", "1600–1605", "Пока Одиссей спит, спутники режут быков.")],
 "Огигия, остров Калипсо": [
  ("Arnold Böcklin 008.jpg", "Одиссей и Калипсо", "Арнольд Бёклин", "1882", "Одиссей смотрит в море, как в пятой песни."),
  ("Jan Brueghel the Elder - Odysseus and Calypso, 1616.jpg", "Одиссей и Калипсо", "Ян Брейгель Старший", "1616", "Грот нимфы в цветах и виноградных лозах."),
  ("Mercurius gelast Calypso om Odysseus te laten vertrekken, SK-A-212.jpg", "Меркурий велит Калипсо отпустить Одиссея", "Герард де Лересс", "ок. 1680", "Воля богов: пора домой."),
  ("Odysseus sehnt sich nach Ithaka (Tischbein).jpg", "Одиссей тоскует по Итаке", "Иоганн Генрих Вильгельм Тишбейн", "XVIII–XIX вв.", "Семь лет у Калипсо, и каждый день на берегу."),
  ("Odysseus and Ino by Alessandro Allori.jpg", "Одиссей и Ино", AL, "1580", "Буря после Огигии: морская богиня Ино даёт Одиссею спасительное покрывало."),
  ("'Leucothea Rescuing Ulysses' by Edward Mitchell Bannister, 1891.jpg", "Левкотея спасает Улисса", "Эдвард Митчелл Баннистер", "1891", "Та же буря; Левкотея — другое имя Ино.")],
 "Схерия, земля феаков": [
  ("Валентин Александрович Серов - Одиссей и Навсикая.jpg", "Одиссей и Навсикая", "Валентин Серов", "1910", "Царевна едет с берега, Одиссей идёт следом."),
  ("Odysseus and Nausicaa.jpg", "Одиссей и Навсикая", "Питер Ластман", "1619", "Одиссей просит о помощи, служанки в испуге."),
  ("Hayez - Ulisse alla corte di Alcinoo, 1814-15 ca., 0064.jpg", "Одиссей при дворе Алкиноя", "Франческо Айец", "1814–1815", "Певец поёт о Трое, и Одиссей не может сдержать слёз."),
  ("The Meeting of Odysseus and Nausicaa - Jacob Jordaens (I).jpg", "Встреча Одиссея и Навсикаи", "Якоб Йорданс", "1630-е", "Царевна с повозкой и служанками."),
  ("Pierre Henri de Valenciennes - Ulysses imploring the assistance of Nausicaa, 1790.jpg", "Одиссей просит помощи у Навсикаи", "Пьер-Анри де Валансьенн", "1790", "Схерия как классический пейзаж."),
  ("Departure of Ulysses from the Land of the Pheacians.jpg", "Отплытие Улисса из земли феаков", "Клод Лоррен", "1646", "Последнее плавание — домой.")],
 "Итака, гавань Форкия": [
  ("Athena appearing to Odysseus to reveal the Island of Ithaca by Giuseppe Bottani.jpg", "Афина открывает Одиссею, что перед ним Итака", "Джузеппе Боттани", "XVIII в.", "Одиссей не узнал родной остров, пока богиня не рассеяла туман."),
  ("Giuseppe Bottani - Ulysses transformed by Athena into beggar, 1775.jpg", "Афина превращает Улисса в нищего", "Джузеппе Боттани", "1775", "В таком виде он пойдёт к Евмею и во дворец."),
  ("Faiaken brengen de slapende Odysseus naar Ithaca" + TH % 761, "Феаки привозят спящего Одиссея на Итаку", VT, "1632–1633", "Он проспал собственное возвращение." + VTN)],
 "Хижина свинопаса Евмея у источника Аретусы": [
  ("Jan Styka - Eumajos, naczelny pasterz.jpg", "Евмей, главный пастух", "Ян Стыка", "до 1925", "Первый, кто принял Одиссея на Итаке."),
  ("Buland Reconnaissance Ulysse Télémaque.jpg", "Одиссей и Телемах узнают друг друга", "Жан-Эжен Бюлан", "1880", "Встреча отца и сына происходит в хижине Евмея."),
  ("Odysseus en Telemachus in de hut van Eumaeus" + TH % 764, "Одиссей и Телемах в хижине Евмея", VT, "1632–1633", "Отец и сын в хижине свинопаса." + VTN)],
 "Дворец Одиссея": [
  ("JohnWilliamWaterhouse-PenelopeandtheSuitors(1912).jpg", "Пенелопа и женихи", "Джон Уильям Уотерхаус", "1912", "Пенелопа ткёт, женихи ждут."),
  ("Joseph Wright of Derby. Penelope Unravelling Her Web by Lamp Light. exhibited 1785.jpg", "Пенелопа ночью распускает своё тканьё", "Джозеф Райт из Дерби", "1785", "Три года обмана при свете лампы."),
  ("Gustave Boulanger Ulysse et Euryclée.JPG", "Эвриклея узнаёт Улисса", "Гюстав Буланже", "1849", "Старая няня узнала его по шраму."),
  ("Christoffer Wilhelm Eckersberg - Ulysses' revenge on Penelope's suitors - Google Art Project.jpg", "Месть Улисса женихам Пенелопы", "Кристоффер Вильгельм Эккерсберг", "1814", "Расправа в большом зале."),
  ("Бронников Федор Андреевич - Возвращение Улисса в свой дом.jpg", "Возвращение Улисса в свой дом", "Фёдор Бронников", "XIX в.", "Одиссей наконец дома."),
  ("Francesco Primaticcio - Ulysses and Penelope - WGA18409.jpg", "Улисс и Пенелопа", "Франческо Приматиччо", "ок. 1545", "Ночь рассказов: он говорит ей обо всём пути.")],
}
HEROES = {
 "odysseus": "Odysseus sehnt sich nach Ithaka (Tischbein).jpg", "penelope": "Dante Gabriel Rossetti - Penelope.jpg", "athena": "Klimt - Pallas Athene.jpeg",
 "polyphemus": "Guido Reni - Polyphemus - Google Art Project.jpg", "circe": "Circe Offering the Cup to Odysseus.jpg",
 "telemachus": "The Sorrow of Telemachus MET DP169392.jpg", "poseidon": "Jacob Jordaens - Neptune Creating the Horse (1645).jpg",
 "eumaeus": "Jan Styka - Eumajos, naczelny pasterz.jpg", "calypso": "Arnold Böcklin 008.jpg", "nausicaa": "Odysseus and Nausicaa.jpg",
 "alcinous": "Hayez - Ulisse alla corte di Alcinoo, 1814-15 ca., 0064.jpg"}
MORE = {"penelope": ("Данте Габриэль Россетти", "1869"), "athena": ("Густав Климт", "1898"), "polyphemus": ("Гвидо Рени", "1639–1640"),
        "telemachus": ("Ангелика Кауфман", "1783"), "poseidon": ("Якоб Йорданс", "1645")}


def fetch(titles):
    out = {}
    for i in range(0, len(titles), 40):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "titles": "|".join("File:" + t for t in titles[i:i + 40]), "prop": "imageinfo",
                                    "iiprop": "extmetadata|url|size", "iiextmetadatafilter": "LicenseShortName|Artist"})
        d = json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers={"User-Agent": "text-archive/0.1"}), timeout=30))
        for p in d["query"]["pages"].values():
            if "imageinfo" not in p:
                continue
            x = p["imageinfo"][0]
            g = lambda k: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", html.unescape(x["extmetadata"].get(k, {}).get("value", "")))).strip()
            out[p["title"][5:]] = {"page": x["descriptionurl"], "file": x["url"], "licence": g("LicenseShortName"), "artist": g("Artist"), "w": x["width"]}
    return out


if __name__ == "__main__":
    titles = sorted({x[0] for v in PICK.values() for x in v} | set(HEROES.values()))
    if "--offline" in sys.argv:
        D = json.load(open(RAW, encoding="utf-8"))
    else:
        D = fetch(titles)
        json.dump(D, open(RAW, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    miss = [t for t in titles if t not in D]
    for t in miss:
        print("not on Commons:", t)
    n = 0
    with open(os.path.join(ROOT, "crawl/out/city-media/odyssey-paintings.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for place, rows in PICK.items():
            for t, title, author, year, why in rows:
                if t not in D:
                    continue
                r = D[t]
                if r["licence"].startswith("CC BY"):  # the photographer of a fresco is named too
                    who = r["artist"] if r["artist"] and "irschl" not in r["artist"] else ""
                    author += f"; фото: {who}" if who else ""
                f.write(json.dumps({"book": "homer-odyssey", "place": place, "place_wikidata": None, "kind": "engraving" if "гравюра" in why.lower() else "painting", "era": "then",
                                    "title": title, "author": author, "year": year, "institution": "Wikimedia Commons", "page_url": r["page"],
                                    "file_url": r["file"], "licence": r["licence"], "notes": why}, ensure_ascii=False) + "\n")
                n += 1
    who = {x[0]: (x[2], x[3]) for v in PICK.values() for x in v}
    P = {k: {"url": D[t]["page"], "author": ", ".join(MORE.get(k) or who[t]), "license": D[t]["licence"], "source": "Wikimedia Commons"}
         for k, t in HEROES.items() if t in D}
    json.dump(P, open(os.path.join(ROOT, "kb/staging/homer-odyssey/portraits.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("pictures", n, "at", len(PICK), "places; hero portraits", len(P), "; missing", len(miss))
    print("licences", sorted({r["licence"] for r in D.values()}))
