# Theme notes for the Pallada (11.12.2026): Dutch in Japan, Spanish Manila, the cigar factory and cheroots,
# cockfights, Manila churches. Each fact carries a verbatim quote; the script checks every quote in its source.
# Usage: py -3 -I -X utf8 themes_g5.py <repo root> <macmicking pg20189.txt> <wiki w.json> <wiki w2.json> <wiki full.json> <out.jsonl>
import sys, os, json
ROOT, MAC, W1, W2, W3, OUT = sys.argv[1:7]
def norm(s): return ' '.join(s.split())
book = {}
for l in open(os.path.join(ROOT, 'texts/goncharov-pallada/passages.jsonl'), encoding='utf-8'):
    p = json.loads(l)
    for k, par in enumerate(p['body'].split('\n\n'), 1): book[f"{p['seq']}.{k}"] = norm(par)
mac = norm(open(MAC, encoding='utf-8').read())
wiki = {}
for f in (W1, W2, W3):
    for k, v in json.load(open(f, encoding='utf-8')).items():
        if not v.get('missing'): wiki[k] = (v['url'], norm(v['text']))
MAC_URL = 'https://www.gutenberg.org/ebooks/20189'
MAC_SRC = 'Robert MacMicking, «Recollections of Manilla and the Philippines during 1848, 1849 and 1850» (London, 1851), общественное достояние, Project Gutenberg #20189'
errors = []
def B(par, q):
    if q not in book.get(par, ''): errors.append(('book', par, q[:60]))
    return {'para': '§' + par, 'quote': q}
def M(text_ru, q):
    if q not in mac: errors.append(('mac', q[:60]))
    return {'text_ru': text_ru, 'quote': q, 'source': MAC_SRC, 'url': MAC_URL, 'lang': 'en'}
def W(text_ru, key, q):
    url, t = wiki.get(key, ('', ''))
    if q not in t: errors.append(('wiki', key, q[:60]))
    return {'text_ru': text_ru, 'quote': q, 'source': 'Википедия: ' + key.split(':', 1)[1].replace(' (full)', ''), 'url': url, 'lang': key.split(':')[0]}
def IMG(f, title, author, date, lic, note):
    return {'url': 'https://commons.wikimedia.org/wiki/File:' + f.replace(' ', '_'), 'title': title, 'author': author, 'date': date, 'licence': lic, 'note': note}
NP = lambda paper, date: {'paper': paper, 'date': date}
T = []
T.append({'theme': 'dutch-in-japan', 'title_ru': 'Голландцы в Японии: почему только они и почему «в тюрьме»',
  'stop': 'nagasaki-port', 'stop_i': 25, 'event': 'sakoku',
  'book': [B('10.116', 'Жалкое положение -- сидеть в тюрьме, Бог знает из чего!'),
           B('10.116', 'Самого обер-гофта зовут Донкер Курциус.'),
           B('10.25', 'Они назначаются для сношений с голландской факторией.'),
           B('10.156', 'Вот, наконец, и голландская фактория. Несколько голландцев сидят на балконе.')],
  'facts': [W('Дэдзима — насыпной остров у Нагасаки; торговая станция португальцев (1570–1639), потом голландцев (1641–1858).', 'en:Dejima', 'served as a trading post for the Portuguese (1570–1639) and subsequently the Dutch (1641–1858)'),
            W('После восстания христиан-крестьян португальцев выгнали в 1639 году, христианство запретили; голландцев перевели на остров в 1641 году под строгий надзор.', 'en:Dejima', 'The Dutch were then relocated to the island in 1641, and were subject to strict control and regulations.'),
            W('Без надзора японцам с голландцами общаться не позволялось — отсюда переводчики «оппер-толки и ондер-толки» у Гончарова.', 'en:Dejima', 'no Japanese were allowed unsupervised contact with the Dutch'),
            W('Донкер Курциус — последний опперхофд (глава) фактории, 1852–1855.', 'en:Janus Henricus Donker Curtius', 'was the last Opperhoofd of the Dutch trading post in Japan (1852-1855)'),
            W('В наполеоновские войны Дэдзима была единственным местом на свете, где ещё развевался голландский флаг, — по приказу директора Хендрика Дуфа.', 'en:Hendrik Doeff', 'Dejima was the only place in the world where the Dutch flag still flew'),
            W('Пароход «Сумбинг», подарок короля Виллема III, стал «Канко-мару» — первым паровым военным кораблём Японии.', 'en:Kankō Maru', "Kankō Maru (観光丸; Vision) was Japan's first steam-powered warship.")],
  'background_ru': 'Голландцы остались единственными европейцами в Японии потому, что пришли торговать, а не крестить: после изгнания португальцев (1639) сёгунат держал Ост-Индскую компанию на крошечном насыпном острове Дэдзима, под надзором переводчиков и стражи, с ежегодной поездкой директора на поклон в Эдо. Гончаров застал последние годы этого порядка: директор Донкер Курциус боялся даже говорить с русскими по-французски при японцах. В 1852 году голландцы сами предупредили Японию о приходе Перри; в 1854–1855 годах добились тех же прав, что США и Россия, подарили сёгуну пароход и учили японских моряков в Нагасаки; с 1 декабря 1855 года им разрешили выходить с острова без провожатых.',
  'newspapers': [NP('Javasche courant', '1852-10-23'), NP('Algemeen Handelsblad', '1854-01-02'), NP('The Illustrated London News', '1855-01-13'),
                 NP('Nederlandsche staatscourant', '1855-01-25'), NP('Nederlandsche staatscourant', '1855-01-26'), NP('De constitutioneel', '1855-12-07'),
                 NP('Algemeen Handelsblad', '1856-02-19'), NP('Rotterdamsche courant', '1856-02-20'), NP('Nederlandsche staatscourant', '1856-03-15')],
  'images': [IMG('View of Dejima in Nagasaki Bay Folding Screen by Kawahara Keiga c1836.jpg', 'Вид Дэдзимы в Нагасакской бухте, ширма', 'Кавахара Кэйга', 'ок. 1836', 'CC BY-SA 4.0 (реставрация)', 'остров-веер, каким его видел Гончаров'),
             IMG('Picture of Dejima, Japan, 1852.jpg', 'Дэдзима, литография', 'неизвестный японский литограф', 'ок. 1850–1852', 'Public domain', 'ближе всего ко времени визита'),
             IMG('Plattegrond van Deshima.jpg', 'План голландской фактории на Дэдзиме', 'Исаак Титсинг (по японскому оригиналу)', '1824–1825', 'Public domain', 'план: склады, дома, ворота, мост'),
             IMG('Grote partij bij het opperhoofd van Dejima.jpg', 'Новогодний обед у директора Дэдзимы для японских переводчиков', 'Кавахара Кэйга', '1824–1827', 'Public domain', 'жизнь фактории изнутри'),
             IMG('Jaarlijkse hofreis van Dejima naar Edo.jpg', 'Ежегодная поездка голландцев ко двору сёгуна в Эдо', 'Кавахара Кэйга', '1826', 'Public domain', 'обязательный «поклон» директора'),
             IMG('Paddle steamer Soembing gift by King William III.jpg', 'Пароход «Сумбинг» — подарок короля сёгуну (1855)', 'неизвестный автор', 'ок. 1850', 'Public domain', 'будущая «Канко-мару»'),
             IMG('Desima by CW Mieling.jpg', 'Дэдзима, хромолитография по картине ван Лейндена', 'К. В. Милинг', 'после 1850', 'Public domain', 'остров после открытия; дату уточнить')],
  'wikipedia': ['https://ru.wikipedia.org/wiki/Дэдзима', 'https://en.wikipedia.org/wiki/Janus_Henricus_Donker_Curtius', 'https://en.wikipedia.org/wiki/Hendrik_Doeff', 'https://en.wikipedia.org/wiki/Japanese_barque_Kankō_Maru'],
  'people_new': [{'name_ru': 'Ян Хендрик Донкер Курциус', 'years': '1813–1879', 'role': 'последний директор голландской фактории в Нагасаки (1852–1855), упомянут в §10.116'}],
  'why': 'Факты — дословно из вводок Википедии (проверено скриптом); фон — наш пересказ, предложение. Помощник директора, приезжавший к Путятину в сентябре 1853 («молодой человек… уже девять лет здесь»), не опознан. Курциуса можно завести как человека книги.'})
T.append({'theme': 'manila-spanish', 'title_ru': 'Испанская Манила: крепость, предместья и «маркиз Новичелис»',
  'stop': 'manila', 'stop_i': 31, 'event': None,
  'book': [B('14.51', 'Проехали еще чрез ворота за внутреннюю, выбеленную кирпичную стену и очутились в длинной, узенькой, мрачной улице испанского города.'),
           B('14.140', 'Испанцев в церквах совсем нет; испанок немного больше. Всё метисы, тагалы да заезжие европейцы разных наций.'),
           B('14.144', 'От нового губернатора, маркиза Новичелиса, ждут много доброго. Он затевает разные реформы'),
           B('14.186', 'и старается походить на метиса, метис на испанца, испанец на англичанина.'),
           B('14.196', 'Он на Пассиге основал нынешний город')],
  'facts': [W('Легаспи основал первое испанское поселение в 1565 году (Себу), столицу перенёс в Манилу в 1571 году. У Гончарова (§14.195) ошибочно «в 1644 году» — поправить в примечании.', 'en:Miguel López de Legazpi', 'later transferred to Manila in 1571'),
            W('Висячий мост Пуэнте-Колганте через Пассиг достроен в 1852 году — первый в Азии висячий мост на тросах.', 'en:Puente Colgante (Manila)', 'completed in 1852, it was the first modern wire-cable suspension bridge in Asia'),
            M('Главная площадь крепости: с одной стороны дворец губернатора, с других — собор, кабильдо (ратуша) и частные дома; у Гончарова та же площадь в §14.53 и при луне в §14.115.', 'the other three being formed by the cathedral, the Cabildo, and some private houses')],
  'background_ru': 'Манила 1854 года — это крепость Интрамурос, где живут испанские чиновники и монахи, и предместья за Пассигом (Бинондо, Тондо), где торгуют китайцы и живут тагалы и метисы. В феврале 1854 года, при Гончарове, сменился генерал-губернатор: приехал Мануэль Павиа, маркиз Новаличес (у Гончарова — «Новичелис»). Европейские газеты весной 1854 года писали о Маниле в связи с русской эскадрой и большим пожаром деревянных кварталов.',
  'newspapers': [NP('The Illustrated London News', '1852-10-23'), NP('Leydse courant', '1854-06-02'), NP('Groninger courant', '1854-05-26')],
  'images': [IMG('Manila 1851.jpg', 'План Манилы 1851 года', 'Diccionario geográfico-estadístico-histórico de las islas Filipinas', '1851', 'Public domain', 'город за три года до визита'),
             IMG('A Scene In Town by José Honorato Lozano.jpg', 'Сцена в городе (акварель из серии «Tipos del País»)', 'Хосе Онорато Лосано', '1847', 'Public domain', 'улица и люди Манилы времени визита'),
             IMG('India de Manila by José Honorato Lozano.jpg', 'Тагалка из Манилы', 'Хосе Онорато Лосано', '1847', 'Public domain', 'наряд, описанный в §14.49–50'),
             IMG('Tagalog dress, early 1800s.jpg', 'Тагальские костюмы', 'Анри Валантен (гравюра из книги П. де ла Жиронье)', '1855', 'Public domain', ''),
             IMG('View of Manila, Capital of Luzon Island, Philippine Islands, 1826-1829.png', 'Вид Манилы', 'Ф. Г. фон Китлиц', '1826–1829', 'Public domain', 'вид с русской экспедиции Литке')],
  'wikipedia': ['https://ru.wikipedia.org/wiki/Интрамурос', 'https://en.wikipedia.org/wiki/Puente_Colgante_(Manila)', 'https://en.wikipedia.org/wiki/Manuel_Pavía_y_Lacy'],
  'why': 'Отождествление «Новичелис» = Новаличес (Мануэль Павиа-и-Ласи) — наше, по смыслу и году; в вводке Википедии о нём почти ничего нет, дату вступления в должность не сверяли. Ошибка Гончарова в годе Легаспи — по Википедии.'})
T.append({'theme': 'manila-cigars', 'title_ru': 'Табачная фабрика Манилы: шестьсот женщин с камнями, гаванская свёртка и черуты',
  'stop': 'manila', 'stop_i': 31, 'event': None,
  'book': [B('14.105', 'сидело рядами до шести- или семисот женщин, тагалок, от пятнадцатилетнего возраста до зрелых лет: у каждой было по круглому, гладкому камню в руках'),
           B('14.109', 'В других комнатах одни старухи скатывали сигары, другие обрезывали их, третьи взвешивали, считали и т.д.'),
           B('14.110', 'выписан из Гаваны, чтоб ввести гаванский способ свертывать сигары вместо ма-нильского'),
           B('14.111', '"Чирут? Plenty, о, plenty (много)! -- отвечал он'),
           B('14.173', '"Чируты!" -- сказал мне приказчик, то есть обрезанные с обеих сторон (которые, кажется, только и привозятся из Манилы к нам, в Петербург)'),
           B('14.166', 'Там запрещено работникам курить сигары')],
  'facts': [M('Сигары делали казённые фабрики — табак был государственной монополией; самая большая — в столице, ещё фабрики в Малабоне и Кавите.', 'There are several extensive manufactories of cigars carried on by the Government at and near Manilla'),
            M('Черуты катали только женщины, на манильской фабрике их обычно около 4000.', 'In making cheroots women only are employed, the number of those so engaged in the factory at Manilla being generally about 4000.'),
            M('Тот самый грохот, от которого гримасничали русские: лист отбивают камнями на деревянных столах.', 'As they use stones for beating out the leaf on the wooden tables, before which they are seated, the noise produced by them while making them up is deafening'),
            M('Сигары «гаванской формы» шли только для местных, вывозить их запрещали — за границу шли черуты; отсюда ответ Гончарову: готовых нет, есть «чируты».', 'All cigars for the use of the country-people are made in the Havana shape, and are prohibited being exported'),
            M('Покровка — лист из Кагаяна, начинка — из Гапана (Пампанга).', 'is generally used as the envelope to wrap round the inferior descriptions of tobacco employed in the manufacture of cheroots'),
            W('Черута — цилиндрическая сигара без фильтра, обрезанная с обоих концов при изготовлении.', 'en:Cheroot', 'The cheroot is a filterless cylindrical cigar with both ends clipped during manufacture.'),
            W('Слово — через португальское charuto из тамильского «суруттю» — «свёрток табака».', 'en:Cheroot', 'originally from Tamil curuttu/churuttu/shuruttu')],
  'background_ru': 'В испанских Филиппинах табак был казённой монополией: крестьяне Кагаяна и Пампанги обязаны были сдавать лист государству, а сигары делали казённые фабрики в Маниле, где работали тысячи женщин-сигарерас. Гончаров с Крюднером побывали на фабрике в Бинондо (§14.104–112), курили сигару гаванской и манильской свёртки, а потом не могли купить ничего, кроме черут: хорошие сигары расходились «официальным путём» по конторам (§14.175). Черута — прямая, обрезанная с обоих концов сигара, «которую все курят, начиная от Индии до Америки» (§14.111); в Петербург везли именно их.',
  'newspapers': [NP('Java-bode', '1853-12-03')],
  'images': [IMG('Corner of Manila cigar factory, 1899.jpg', 'Уголок манильской сигарной фабрики', 'Harper’s Pictorial History of the War with Spain', '1899', 'Public domain', 'на 45 лет позже визита — подпись «так выглядела фабрика в конце века»')],
  'wikipedia': ['https://en.wikipedia.org/wiki/Cheroot', 'https://en.wikipedia.org/wiki/Tobacco_production_in_the_Philippines'],
  'why': 'Все цифры — из книги Макмикинга (1851), он жил в Маниле в 1848–1850, цитаты проверены скриптом. Картинки фабрики 1850-х на Викискладе не нашлось (есть 1899 г.); можно искать гравюры у Жиронье (1855) и в «La Ilustración» — следующий шаг. Фабрика, где был Гончаров, по Макмикингу — в столице; название (Fábrica de Arroceros или в Бинондо) не уточняли: у Гончарова прямо не сказано.'})
T.append({'theme': 'manila-cockfight', 'title_ru': 'Петушиный бой в Тондо',
  'stop': 'manila', 'stop_i': 31, 'event': None,
  'book': [B('14.141', 'После обедни мы отправились в цирк смотреть петуший бой.'),
           B('14.145', 'Цирк -- это исполинская бамбуковая клетка, в какую сажают попугаев, вся сквозная'),
           B('14.145', 'Зрителей было человек до пятисот в самой клетке да человек тысяча около.'),
           B('14.149', 'Между тем хозяева петухов сняли с стальной шпоры, прикрепленной к одной ноге бойца, кожаные ножны.'),
           B('14.151', 'Какие лица, какие страсти на них! и все это по поводу петушьей драки!')],
  'facts': [M('Из всех забав тагалов главная — петушиный бой, к нему у них страсть.', 'Among the amusements of the Indians the greatest is cock-fighting, for which they have a passion'),
            M('Право держать арену правительство сдавало на откуп тому, кто больше даст, — это заметный доход казны; откупщик брал плату за вход (Гончаров заплатил «по реалу»).', 'The privilege of opening a cockpit is an important source of revenue to the Government, which farms it out to the highest bidder'),
            M('По воскресеньям и праздникам, когда работать нельзя, почти половина жителей идёт на петушиную арену — Гончаров пошёл именно «после обедни».', 'During Sundays and feast-days, when no work is allowed to be done, nearly the half of the native population'),
            M('Исход часто решает первый удар острой шпоры.', 'as an early blow with the sharp spur is quite sufficient to cripple the bird')],
  'background_ru': 'Петушиный бой (по-тагальски «сабонг») — главная страсть манильцев середины века, узаконенная и обложенная откупом. Гончаров описывает его как этнограф: бамбуковая арена-клетка в три яруса, только мужчины, у каждого второго петух под мышкой, стальная шпора в кожаных ножнах, рёв толпы на исходе боя. Барон Крюднер: «Нет, этого у нас не увидите».',
  'newspapers': [],
  'images': [IMG('Philippine cockfight, early 1800s.jpg', 'Петушиный бой (Combat de coqs)', 'Анри Валантен, гравюра из книги П. де ла Жиронье «Приключения бретонского дворянина на Филиппинах»', '1855', 'Public domain', 'та же эпоха; Жиронье жил на Лусоне в 1820–1839')],
  'wikipedia': ['https://ru.wikipedia.org/wiki/Петушиные_бои', 'https://en.wikipedia.org/wiki/Cockfighting'],
  'why': 'В газетах 1850–1858 (Delpher, ILN) о манильских петушиных боях ничего не нашлось; факты — из Макмикинга (1851), проверены скриптом. Картинка Валантена — из книги 1855 г., сцена 1820–1830-х.'})
T.append({'theme': 'manila-churches', 'title_ru': 'Церкви Манилы: собор, августинцы, трещины от землетрясения',
  'stop': 'manila', 'stop_i': 31, 'event': None,
  'book': [B('14.125', 'Церковь пострадала от землетрясения в прошедшем году, и ее теперь поправляют'),
           B('14.125', 'были поражены тонкостью и изяществом деревянной резьбы, которая покрывала все стены на хорах, кафедру, орган -- все.'),
           B('14.126', 'Вот иезуитская церковь лежит теперь вся в развалинах'),
           B('14.138', 'Заехали в три церкви, между прочим в манильский собор, старое здание, постройки XVI столетия.'),
           B('14.139', 'Одна церковь, впрочем, лучше других, побогаче, чище, светлее.'),
           B('14.196', 'из которых августинский монастырь древнейший, построенный по плану архитектора, строившего Эскуриал.')],
  'facts': [W('Церковь Сан-Агустин в Интрамуросе закончена в 1607 году — старейшая каменная церковь страны (ныне объект ЮНЕСКО). Это «августинский монастырь древнейший» у Гончарова.', 'en:San Agustin Church (Manila)', 'Completed in 1607, it is the oldest stone church in the country.'),
            W('Собор, который видел Гончаров, — пятое здание (1760–1852), а не «постройки XVI столетия»: оно было повреждено землетрясением 16 сентября 1852 года — тем самым, о котором говорит епископ (§14.125).', 'en:Manila Cathedral (full)', 'It was damaged by an earthquake on September 16, 1852.'),
            W('Торги на перестройку собора прошли в 1854 году — в год визита; шестое здание открыли 31 марта 1858 года.', 'en:Manila Cathedral (full)', 'Bidding for the cathedral reconstruction was conducted in 1854 and the sixth structure was opened on March 31, 1858.'),
            W('3 июня 1863 года сильнейшее землетрясение разрушило город; Сан-Агустин — единственное общественное здание, оставшееся невредимым.', 'en:San Agustin Church (Manila) (full)', 'San Agustin Church the only public building left undamaged.'),
            W('Церковь Бинондо: доминиканцы основали её в 1596 году для крещёных китайцев; новое гранитное здание закончено в 1852 году — за два года до визита. Возможно, это «одна церковь… побогаче, чище, светлее» (§14.139) — догадка.', 'en:Binondo Church', 'A new granite church was completed on the same site in 1852')],
  'background_ru': 'В воскресенье Гончаров объехал три церкви и собор, а накануне епископ и миссионеры водили его по монастырю с хорами в тагальской резьбе и показывали трещины от землетрясения «прошедшего года» — это землетрясение 16 сентября 1852 года, повредившее и собор (Гончаров ошибочно считает собор постройкой XVI века: здание было 1760-х годов, его как раз собирались перестраивать). В 1863 году новое землетрясение повредило отстроенный собор и дворец губернатора; Сан-Агустин осталась невредимой — поэтому сегодня её можно увидеть почти такой, какой видел Гончаров.',
  'newspapers': [],
  'images': [IMG('Manila Cathedral (1792) by Brambila.jpg', 'Манильский собор, рисунок экспедиции Маласпины', 'Фернандо Брамбила', '1792', 'Public domain', 'то самое здание, что видел Гончаров (до 1863)'),
             IMG('Church of Pandacan - Vicinity of Manila, early 1800s.jpg', 'Церковь в Пандакане, окрестности Манилы', 'Анри Валантен (книга Жиронье)', '1855', 'Public domain', 'приходская церковь предместья'),
             IMG('Colegio de San Juan de Letran and Santo Domingo Church (Intramuros) 1851.jpg', 'Церковь Санто-Доминго и коллегия Сан-Хуан-де-Летран на плане 1851 года', 'по плану Манилы 1851', '1851', 'Public domain', 'деталь плана'),
             IMG('San Agustin Church, Manila after the 1880 earthquake.jpg', 'Сан-Агустин после землетрясения 1880 года', 'неизвестный автор', 'после 1880', 'Public domain', 'дату снимка уточнить'),
             IMG('Kathedraal te Manila, KITLV D7250.tiff', 'Манильский собор', 'неизвестный автор', 'дата неизвестна', 'CC BY 4.0', 'собор после перестройки; дату уточнить')],
  'wikipedia': ['https://en.wikipedia.org/wiki/San_Agustin_Church_(Manila)', 'https://en.wikipedia.org/wiki/Manila_Cathedral', 'https://en.wikipedia.org/wiki/Binondo_Church'],
  'why': 'Какая «главная церковь» монастыря с резьбой (§14.125–126) — не установлено: Гончаров идёт к «португальскому епископу» и в монастырь; Сан-Агустин — вероятный кандидат, но не доказано. Даты землетрясений 1852 и 1863 гг. — по полным статьям Википедии (проверено скриптом). Газетных заметок о манильских церквях 1850-х не нашлось.'})
for t in T: t.update({'journey': 'goncharov-1852', 'status': 'proposal'})
if errors:
    for e in errors: print('NOT FOUND', e)
    sys.exit(1)
with open(OUT, 'w', encoding='utf-8') as f:
    for t in T: f.write(json.dumps({'journey': t.pop('journey'), **t}, ensure_ascii=False) + '\n')
print('themes', len(T), 'facts', sum(len(t['facts']) for t in T), 'book quotes', sum(len(t['book']) for t in T))
