Архивы периодики 1789-90 для Карамзина: что работало

РАБОТАЕТ
1. Delpher (KB, Нидерланды), газеты 1789-90 с OCR, без ключа и логина.
   SRU: https://jsru.kb.nl/sru/sru?operation=searchRetrieve&version=1.2&x-collection=DDD_artikel&recordSchema=ddd&maximumRecords=10&query=<CQL>
   CQL: Mirabeau AND date within "01-06-1790 30-06-1790" (слова с ошибками OCR ловятся плохо; AND двух слов часто даёт 0, искать одним словом + диапазон дат).
   Запись: dc:identifier (...:ocr -> текст: http://resolver.kb.nl/resolve?urn=<urn>:ocr), dc:title, ddd:papertitle, ddd:page.
   Страница-просмотр: https://www.delpher.nl/nl/kranten/view?coll=ddd&identifier=<urn без :ocr> (ответ 200, это JS-приложение).
   Идентификаторы бывают ddd:... и MMKB23:...; у MMKB23 OCR часто в двойной кодировке (mojibake) - лечится encode(cp1252).decode(utf8).
   Охват: Gazette de Leyde («Nouvelles extraordinaires de divers endroits», французская, лучшая для Парижа), Leydse, Haerlemsche, Groninger, Rotterdamse, Utrechtse, Amsterdamse courant, Hof courant. Немецких, швейцарских и английских газет нет.
   Пауза 1,5 с; изредка WinError 10060 (таймаут) - повторять.
2. Internet Archive: «Gazette nationale, ou Le Moniteur universel» оригинальные тома (не репринт): gazettenationale8990panc (24.11.1789-июнь 1790), gazettenationale1790panc (июль-дек 1790), gazettenationale1789panc (май-дек 1789 - ретроспективный том 1796, как современный источник не брать).
   Текст: https://archive.org/download/<id>/<id>_djvu.txt (15 МБ, без разбивки на страницы).
   Номер листа: полнотекстовый поиск https://<d2-хост>/fulltext/inside.php?item_id=<id>&doc=<id>&path=<dir>&q=%22фраза%22&callback=cb (хост и dir из https://archive.org/metadata/<id>: d2, dir). Поле par[0].page = лист n для ссылки https://archive.org/details/<id>/page/n<N>/mode/1up. Искать в кавычках, с длинным s (f) как в OCR.
   Файлы *_hocr_searchtext.txt.gz + *_hocr_pageindex.json.gz дают индексы страниц, но они сдвинуты на 3-20 относительно листов IA - для ссылок не годятся.
   В выпуске каждого дня есть афиша SPECTACLES (Опера, Théâtre de la Nation) - удобно для театров.
3. Wikimedia Commons API (поиск File:, imageinfo extmetadata) - работает.

НЕ РАБОТАЕТ
- Gallica (gallica.bnf.fr SRU): Cloudflare 403 «Attention Required» - пропущено.
- e-newspaperarchives.ch: Cloudflare «Just a moment» - пропущено.
- ANNO (anno.onb.ac.at, Wiener Zeitung): страницы отдают проверку Cloudflare Turnstile («Sicherheitsüberprüfung») - пропущено.
- Не пробовал: Deutsches Zeitungsportal / ZEFYS, HathiTrust, Google Books, русские «Ведомости» (бесплатного скана не искал).
- Английских газет 1790 (Times/Public Advertiser) на archive.org по поиску не нашлось; найдены только журналы (Gentleman's Magazine, European Magazine) - не брал.

СЛАБЫЕ МЕСТА
- Нет пока: Кёнигсберг/Кант, Цюрих/Лафатер, Лион, Лозанна, Берн, Мара/Гендель в Лондоне - в голландских газетах и в Монитёре этого не нашлось.
- Скан-страницы глазами не открывались: цитаты взяты из OCR; ссылки проверены только на HTTP 200.
- Лист Монитёра в ссылке - из поиска IA inside.php; перед публикацией открыть и сверить.
