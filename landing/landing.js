/* Landing: language switch, hero route, Verne day scrubber, two small journey maps.
   Verne stops and facts below are a DRAFT from the novel's timeline; landing/research/*.json
   (quotes, images, sources) replace them when ready. */
const T = {
  ru: {
    nav_how: 'Как это работает', nav_example: 'Пример', nav_journeys: 'Путешествия',
    hero_eyebrow: 'Литературный атлас путешествий',
    hero_title: 'Положите книгу на карту времени',
    hero_lead: 'Каждая книга о путешествии — это путь, который где-то и когда-то был пройден. Мы кладём текст на карту его эпохи, соединяем с энциклопедией и библиотекой — и путешествие оживает во времени и пространстве.',
    hero_cap: 'Маршрут Филеаса Фогга, 2 октября – 21 декабря 1872',
    how_eyebrow: 'Как это работает', how_title: 'Четыре слоя — одно путешествие',
    l1_t: 'Книга', l1_p: 'Полный текст по главам. Каждая остановка, дата и человек привязаны к дословной цитате.',
    l2_t: 'Карта времени', l2_p: 'Границы, названия городов и дороги того года. Кёнигсберг, а не Калининград; Эдо, а не Токио.',
    l3_t: 'Энциклопедия', l3_p: 'Кем на самом деле были люди из книги — сверено с энциклопедиями на нескольких языках. Где они расходятся, показываем оба варианта.',
    l4_t: 'Библиотека', l4_p: 'Гравюры, ранние фотографии, открытки и карты эпохи — у каждой автор и лицензия.',
    v_eyebrow: 'Пример · Жюль Верн, 1872', v_title: 'Вокруг света за восемьдесят дней',
    v_lead: 'Двигайте день — и пари разворачивается: поезда, пароходы, слон и сани под парусом.',
    j_eyebrow: 'Первые путешествия', j_title: 'Небольшие путешествия вблизи',
    j1_t: 'Путешественник 1789 года: через Швейцарию',
    j1_p: 'Базель, Цюрих, Берн, Женева — накануне революции, в дилижансе и пешком, с гравюрами, которые путешественник мог купить по дороге.',
    j2_t: 'Двенадцать дней с ослицей по Севеннам',
    j2_p: 'Роберт Льюис Стивенсон и Модестина, от Ле-Монастье до Сен-Жан-дю-Гара: около 200 км, по этому пути ходят и сегодня.',
    p_title: 'Чему можно верить',
    p1: 'У каждого факта есть источник и цитата.', p2: 'Только тексты в общественном достоянии.',
    p3: 'У каждой картинки — автор и лицензия.', p4: 'Даты старого стиля хранятся со своим календарём.',
    foot: 'Ранний проект. Карты: Natural Earth, общественное достояние. Иллюстрации: Wikimedia Commons, Смитсоновский институт (CC0), Художественные музеи Гарварда, Europeana, авторы указаны у каждой.',
    day: 'День', play: 'Пуск', contact: 'Связаться',
    dress_v: 'Путешественник 1872 года: костюм, багаж, бумаги',
    dress_1789: 'Как путешествовал господин в 1780-е',
    dress_1878: 'Пешеход 1870-х: снаряжение и спутники',
    photos_h: 'Фотографии того времени',
    edu: 'Образовательный некоммерческий проект о литературе путешествий, истории и географии.',
    nav_books: 'Книги', nav_contact: 'Связь',
    b_eyebrow: 'Уже открыто', b_title: 'Выберите книгу — и в путь',
    b_lead: 'Четыре путешествия уже лежат на карте: у каждой остановки — цитаты, люди и картинки, а где книга их знает, и даты. Без регистрации: открывайте и смотрите.',
    b1_t: 'Фрегат «Паллада»', b1_by: 'Иван Гончаров',
    b1_p: 'Из Кронштадта вокруг Африки в Японию и домой через Сибирь: 53 остановки, рейд Нагасаки, Манила, Ликейские острова.',
    b2_t: 'Письма русского путешественника', b2_by: 'Николай Карамзин',
    b2_p: 'В дорожной карете из Москвы через Германию, Швейцарию и Францию в Лондон, накануне революции: 99 остановок.',
    b3_t: 'Книга о разнообразии мира', b3_by: 'Марко Поло',
    b3_p: 'Караваном из Венеции через Персию и Памир ко двору Хубилая, домой морем через Суматру, Цейлон и Ормуз: 54 остановки, 24 года пути.',
    b5_t: 'Хожение за три моря', b5_by: 'Афанасий Никитин', b5_p: 'Тверской купец по Волге и Каспию, через Персию в Индию и домой через Трапезунд и Кафу: 60 остановок, четыре года в Бидаре и Джуннаре, древнерусский текст XV века.',
    b4_y: 'около XII в. до н. э.', b4_t: 'Одиссея', b4_by: 'Гомер',
    b4_p: 'Домой из-под Трои десять лет: циклопы, Цирцея, сирены, Сцилла и Харибда. 20 остановок по античной традиции, картины старых мастеров и чтение вслух на древнегреческом.',
    b_go: 'Открыть карту →', b_note: 'Данные карты — предложения из базы, редактор их ещё не утвердил.',
    c_eyebrow: 'Связь', c_title: 'Напишите нам',
    c_lead: 'Книга, которую вы хотите увидеть на карте, найденная ошибка, идея совместной работы — расскажите.',
    c_name: 'Ваше имя', c_email: 'Почта для ответа', c_msg: 'Сообщение', c_send: 'Отправить',
    c_need: 'Заполните имя, почту и сообщение.', c_mail: 'Открываем вашу почтовую программу — отправьте письмо из неё.',
    c_ok: 'Спасибо, сообщение отправлено.', c_fail: 'Не получилось отправить. Напишите на hello@aurav.ae.',
  },
};
T.en = {
 "nav_books": "Books",
 "nav_how": "How it works",
 "nav_example": "Example",
 "nav_journeys": "Journeys",
 "nav_contact": "Contact",
 "hero_eyebrow": "A literary travel atlas",
 "hero_title": "Put a book on the map of time",
 "hero_lead": "Every travel book is a journey that really happened somewhere, at some time. We lay the text on a map of its own era, join it with an encyclopedia and a library — and the journey comes alive in time and space.",
 "hero_cap": "Phileas Fogg’s route, 2 October – 21 December 1872",
 "b_eyebrow": "Open now",
 "b_title": "Choose a book and set off",
 "b_lead": "Six journeys are already on the map: every stop with its quotes, people and pictures, and dates where the book gives them. No sign-up — just open and look.",
 "b1_t": "The Frigate Pallada",
 "b1_by": "Ivan Goncharov",
 "b1_p": "From Kronstadt round Africa to Japan and home across Siberia: 53 stops, the Nagasaki roadstead, Manila, the Ryukyu Islands.",
 "b_go": "Open the map →",
 "b2_t": "Letters of a traveller, 1789",
 "b2_by": "A young Russian writer in Europe",
 "b2_p": "By coach from Moscow through Germany, Switzerland and France to London, on the eve of the Revolution: 99 stops.",
 "b3_t": "The Description of the World",
 "b3_by": "Marco Polo",
 "b3_p": "By caravan from Venice through Persia and the Pamirs to the court of Kublai Khan, home by sea past Sumatra, Ceylon and Hormuz: 54 stops, 24 years on the road.",
 "b6_t": "Embassy to Tamerlane",
 "b6_by": "Ruy González de Clavijo",
 "b6_p": "Castile's envoys travel from Cádiz by way of Constantinople, Trebizond and Persia to Samarkand, to Timur's feasts, and back: 119 stops, almost three years.",
 "b5_t": "A Journey Beyond Three Seas",
 "b5_by": "Afanasy Nikitin",
 "b5_p": "A merchant of Tver down the Volga, across the Caspian and Persia to India, and home by Trebizond and Caffa: 60 stops, four years in Bidar and Junnar, the Old Russian text of the 1470s.",
 "b4_y": "c. 12th century BC",
 "b4_t": "The Odyssey",
 "b4_by": "Homer",
 "b4_p": "Ten years home from Troy: the Cyclops, Circe, the Sirens, Scylla and Charybdis. 20 stops placed by ancient tradition, old-master paintings and the poem read aloud in Ancient Greek.",
 "b_note": "The map itself is in Russian for now.",
 "how_eyebrow": "How it works",
 "how_title": "Four layers, one journey",
 "l1_t": "The book",
 "l1_p": "The full text, chapter by chapter. Every stop, date and person is anchored to a verbatim quote.",
 "l2_t": "The map of time",
 "l2_p": "Borders, city names and roads as they were in that year. Königsberg, not Kaliningrad; Edo, not Tokyo.",
 "l3_t": "The encyclopedia",
 "l3_p": "Who the people really were, checked against encyclopedias in several languages. Where they disagree, we show both.",
 "l4_t": "The library",
 "l4_p": "Engravings, early photographs, postcards and maps of the period — each with its author and licence.",
 "v_eyebrow": "Example · Jules Verne, 1872",
 "v_title": "Around the World in Eighty Days",
 "v_lead": "Drag the day. Watch the wager unfold: trains, steamers, an elephant and a sledge with a sail.",
 "photos_h": "Photographs of the time",
 "dress_v": "The traveller of 1872: dress, luggage, papers",
 "j_eyebrow": "First journeys",
 "j_title": "Small journeys, close up",
 "j1_t": "A traveller in 1789: across Switzerland",
 "j1_p": "Basel, Zurich, Bern, Geneva — on the eve of the Revolution, by coach and on foot, with the engravings the traveller could have bought on the way.",
 "dress_1789": "How a gentleman travelled in the 1780s",
 "j2_t": "Twelve days with a donkey in the Cévennes",
 "j2_p": "Robert Louis Stevenson and Modestine, from Le Monastier to Saint-Jean-du-Gard: about 200 km, a route people still walk today.",
 "dress_1878": "A walker of the 1870s: kit and companions",
 "p_title": "What you can trust",
 "p1": "Every fact has a source and a quote.",
 "p2": "Only public-domain texts.",
 "p3": "Every image has an author and a licence.",
 "p4": "Old style dates keep their calendar.",
 "c_eyebrow": "Contact",
 "c_title": "Write to us",
 "c_lead": "A book you would like to see on the map, a mistake you have found, an idea for working together — tell us.",
 "c_name": "Your name",
 "c_email": "E-mail for the reply",
 "c_msg": "Message",
 "c_send": "Send",
 "foot": "An early project. Maps: Natural Earth, public domain. Illustrations: Wikimedia Commons, the Smithsonian Institution (CC0), Harvard Art Museums, Europeana, credited on each image.",
 "edu": "An educational, non-commercial project about travel literature, history and geography.",
 "contact": "Contact"
};

const EN = {};
// in-page image viewer with a period-style caption in the site language
let lbCur = null;
function lbFill() {
  if (!lbCur) return;
  const x = lbCur, L = lang === 'ru' ? 'ru' : 'en';
  const lic = { pd: ['Public domain', 'Общественное достояние'], cc0: ['CC0', 'CC0'], 'CC BY 2.0': ['CC BY 2.0', 'CC BY 2.0'], 'CC BY-SA 3.0': ['CC BY-SA 3.0', 'CC BY-SA 3.0'], 'CC BY-SA 4.0': ['CC BY-SA 4.0', 'CC BY-SA 4.0'], 'CC BY 4.0': ['CC BY 4.0', 'CC BY 4.0'] }[x.lic] || [x.lic, x.lic];
  document.getElementById('lb-t').textContent = x.t[L];
  document.getElementById('lb-by').textContent = x.by[L];
  const src = document.getElementById('lb-src'); src.textContent = `${lic[L === 'ru' ? 1 : 0]} · `;
  const a = document.createElement('a'); a.href = x.page; a.target = '_blank'; a.rel = 'noopener'; a.textContent = x.src || 'Wikimedia Commons';
  src.append(a);
}
function openLb(x) {
  lbCur = x;
  const img = document.getElementById('lb-img');
  img.src = x.big || x.thumb.replace(/width=\d+/, 'width=1600').replace(/max=\d+/, 'max=1600'); img.alt = x.t.en;
  lbFill(); document.getElementById('lb').hidden = false;
}
function gallery(id, list) {
  const box = document.getElementById(id);
  (list || []).forEach(x => {
    const a = document.createElement('a');
    a.href = x.page; a.onclick = ev => { ev.preventDefault(); openLb(x); };
    const img = document.createElement('img');
    img.loading = 'lazy'; img.decoding = 'async'; img.src = x.thumb; img.alt = x.t[lang === 'ru' ? 'ru' : 'en']; img._x = x;
    a.append(img); box.append(a);
  });
}
function closeLb() { document.getElementById('lb').hidden = true; document.getElementById('lb-img').src = ''; lbCur = null; }
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeLb(); });
const RU = {};  // base language is Russian, in the HTML; English is the translation, T.en
document.querySelectorAll('[data-i]').forEach(el => { RU[el.dataset.i] = el.textContent; });
Object.assign(EN, T.en); EN.day = 'Day';
let lang = 'ru';
try { lang = new URLSearchParams(location.search).get('lang') || localStorage.getItem('lang') || 'ru'; } catch (e) {}
const t = k => (lang === 'en' ? EN[k] : T.ru[k] || RU[k]) || RU[k] || EN[k] || k;
function applyLang() {
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-i]').forEach(el => { el.textContent = t(el.dataset.i); });
  document.getElementById('lang').textContent = lang === 'ru' ? 'EN' : 'RU';
  if (window.verneShow) verneShow(+document.getElementById('v-day').value);
  document.querySelectorAll('.thumbs img').forEach(im => { if (im._x) im.alt = im._x.t[lang === 'ru' ? 'ru' : 'en']; });
  lbFill();
}
document.getElementById('lang').onclick = () => {
  lang = lang === 'ru' ? 'en' : 'ru';
  try { localStorage.setItem('lang', lang); } catch (e) {}
  applyLang();
};

/* day = days since departure, 2 Oct 1872 20:45 (London). how = transport of the leg INTO this stop. */
const VERNE = [
  { id: 'london', en: 'London', ru: 'Лондон', lon: -0.13, lat: 51.51, day: 0, date: '2 Oct 1872', how: null,
    fact: { en: 'Reform Club, Pall Mall: the wager of twenty thousand pounds.', ru: 'Реформ-клуб на Пэлл-Мэлл: пари на двадцать тысяч фунтов.' } },
  { id: 'paris', en: 'Paris', ru: 'Париж', lon: 2.35, lat: 48.86, day: 0.5, date: '3 Oct', how: 'rail' },
  { id: 'turin', en: 'Turin', ru: 'Турин', lon: 7.69, lat: 45.07, day: 1.6, date: '4 Oct', how: 'rail',
    fact: { en: 'Through the Mont Cenis tunnel, opened in 1871.', ru: 'Через тоннель Мон-Сени, открытый в 1871 году.' } },
  { id: 'brindisi', en: 'Brindisi', ru: 'Бриндизи', lon: 17.94, lat: 40.64, day: 2.8, date: '5 Oct', how: 'rail' },
  { id: 'suez', en: 'Suez', ru: 'Суэц', lon: 32.55, lat: 29.97, day: 6.6, date: '9 Oct', how: 'sea',
    fact: { en: 'The Suez Canal had been open for only three years.', ru: 'Суэцкий канал был открыт всего три года назад.' } },
  { en: 'Aden', ru: 'Аден', lon: 45.03, lat: 12.8, day: 11.6, date: '14 Oct', how: 'sea', via: [[38.9, 20.5]] },
  { id: 'bombay', en: 'Bombay', ru: 'Бомбей', lon: 72.83, lat: 18.94, day: 17.6, date: '20 Oct', how: 'sea' },
  { id: 'kholby', en: 'Kholby', ru: 'Холби', lon: 77.5, lat: 23.2, day: 19.6, date: '22 Oct', how: 'rail',
    fact: { en: 'The railway was unfinished here: Fogg bought an elephant.', ru: 'Здесь железная дорога обрывалась — Фогг купил слона.' } },
  { id: 'allahabad', en: 'Allahabad', ru: 'Аллахабад', lon: 81.85, lat: 25.44, day: 21.1, date: '23 Oct', how: 'elephant' },
  { id: 'calcutta', en: 'Calcutta', ru: 'Калькутта', lon: 88.36, lat: 22.57, day: 22.6, date: '25 Oct', how: 'rail' },
  { id: 'singapore', en: 'Singapore', ru: 'Сингапур', lon: 103.85, lat: 1.29, day: 28.6, date: '31 Oct', how: 'sea', via: [[91.5, 15], [97.5, 6.5]] },
  { id: 'hongkong', en: 'Hong Kong', ru: 'Гонконг', lon: 114.16, lat: 22.28, day: 34.6, date: '6 Nov', how: 'sea' },
  { id: 'yokohama', en: 'Yokohama', ru: 'Иокогама', lon: 139.64, lat: 35.44, day: 42.6, date: '14 Nov', how: 'sea', via: [[121.5, 26], [129.5, 30.5]] },
  { id: 'sanfrancisco', en: 'San Francisco', ru: 'Сан-Франциско', lon: -122.42, lat: 37.77, day: 61.6, date: '3 Dec', how: 'sea',
    fact: { en: 'The first transcontinental railroad was barely three years old.', ru: 'Первой трансконтинентальной железной дороге было едва три года.' } },
  { id: 'saltlake', en: 'Salt Lake City', ru: 'Солт-Лейк-Сити', lon: -111.89, lat: 40.76, day: 63.6, date: '5 Dec', how: 'rail' },
  { id: 'fortkearney', en: 'Fort Kearney', ru: 'Форт-Керни', lon: -99.0, lat: 40.65, day: 66.1, date: '8 Dec', how: 'rail' },
  { id: 'omaha', en: 'Omaha', ru: 'Омаха', lon: -95.94, lat: 41.26, day: 67.1, date: '9 Dec', how: 'sledge',
    fact: { en: 'Across the frozen prairie on a sledge with a sail.', ru: 'Через замёрзшую прерию на санях под парусом.' } },
  { id: 'newyork', en: 'New York', ru: 'Нью-Йорк', lon: -74.0, lat: 40.71, day: 69.1, date: '11 Dec', how: 'rail' },
  { id: 'queenstown', en: 'Queenstown', ru: 'Квинстаун', lon: -8.29, lat: 51.85, day: 77.1, date: '19 Dec', how: 'sea',
    fact: { en: 'The Henrietta ran out of coal; Fogg burned her woodwork.', ru: 'На «Генриетте» кончился уголь — Фогг сжёг её деревянные части.' } },
  { en: 'Dublin', ru: 'Дублин', lon: -6.26, lat: 53.35, day: 78.6, date: '21 Dec', how: 'rail' },
  { id: 'liverpool', en: 'Liverpool', ru: 'Ливерпуль', lon: -2.98, lat: 53.41, day: 79.6, date: '21 Dec', how: 'sea' },
  { en: 'London', ru: 'Лондон', lon: -0.13, lat: 51.51, day: 80, date: '21 Dec', how: 'rail',
    fact: { en: 'Five minutes late — or so he thought. The date line had given him a day.', ru: 'Опоздал на пять минут — так он думал. Линия перемены дат подарила ему день.' } },
];
const HOW = { rail: ['by rail', 'поездом'], sea: ['by steamer', 'пароходом'], elephant: ['by elephant', 'на слоне'], sledge: ['by sail-sledge', 'на санях под парусом'] };

const pts = s => [...(s.via || []), [s.lon, s.lat]];
function lineOf(stops) { const c = [[stops[0].lon, stops[0].lat]]; stops.slice(1).forEach(s => c.push(...pts(s))); return { type: 'LineString', coordinates: c }; }

async function topo(file) { const r = await fetch(file); return r.json(); }

const SIZE = { 'hero-map': [1000, 430], 'verne-map': [960, 600] }; // fixed viewBox, SVG scales to the box
const dims = el => SIZE[el.id] || [600, 400];
function baseMap(el, projection, land, borders) {
  const [w, h] = dims(el);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${w} ${h}`);
  const path = d3.geoPath(projection);
  svg.append('path').datum(d3.geoGraticule10()).attr('class', 'grat').attr('d', path);
  svg.append('path').datum(land).attr('class', 'land').attr('d', path);
  if (borders) svg.append('path').datum(borders).attr('class', 'land').attr('fill', 'none').attr('d', path);
  return { svg, path, w, h };
}

(async function () {
  applyLang();
  const world = await topo('data/countries-110m.json');
  const land = topojson.merge(world, world.objects.countries.geometries);
  const borders = topojson.mesh(world, world.objects.countries, (a, b) => a !== b);
  try { // verified quotes and period engravings from landing research (data/verne.json)
    const extra = (await topo('data/verne.json')).stops;
    VERNE.forEach(st => Object.assign(st, extra[st.id] || {}));
  } catch (e) {}
  let PP = {};
  try { PP = await topo('data/period-photos.json'); window.PHOTOS = PP.verne; } catch (e) {}
  const route = lineOf(VERNE);

  // hero: whole route drawn once
  {
    const el = document.getElementById('hero-map');
    const proj = d3.geoNaturalEarth1().rotate([-10, 0]).fitWidth(1000, { type: 'Sphere' }); // Antarctica cropped by the box
    const m = baseMap(el, proj, land, borders);
    const p = m.svg.append('path').datum(route).attr('class', 'route').attr('d', m.path);
    const L = p.node().getTotalLength();
    p.attr('stroke-dasharray', L).attr('stroke-dashoffset', L).transition().duration(4200).ease(d3.easeCubicInOut).attr('stroke-dashoffset', 0);
    m.svg.selectAll('circle').data(VERNE).join('circle').attr('class', 'dot').attr('r', 2.6)
      .attr('transform', d => `translate(${proj([d.lon, d.lat])})`);
  }

  // Verne: day scrubber
  {
    const el = document.getElementById('verne-map');
    const proj = d3.geoNaturalEarth1().rotate([-10, 0]).fitExtent([[12, 12], [dims(el)[0] - 12, dims(el)[1] - 12]], { type: 'Sphere' });
    const m = baseMap(el, proj, land, borders);
    m.svg.append('path').datum(route).attr('class', 'route-ghost').attr('d', m.path);
    const done = m.svg.append('path').attr('class', 'route');
    const dots = m.svg.selectAll('circle.dot').data(VERNE).join('circle').attr('class', 'dot').attr('r', 3.2)
      .attr('transform', d => `translate(${proj([d.lon, d.lat])})`);
    const me = m.svg.append('circle').attr('class', 'me').attr('r', 5.5);
    const $ = id => document.getElementById(id);
    // position along the route at a given day: interpolate between stops along their leg coordinates
    function at(day) {
      let i = VERNE.findIndex(s => s.day > day);
      if (i < 0) return { idx: VERNE.length - 1, coords: route.coordinates, here: route.coordinates.at(-1) };
      const a = VERNE[i - 1], b = VERNE[i], f = (day - a.day) / (b.day - a.day);
      const leg = { type: 'LineString', coordinates: [[a.lon, a.lat], ...pts(b)] };
      const len = d3.geoLength(leg); let need = f * len, here = leg.coordinates[0]; const passed = [leg.coordinates[0]];
      for (let k = 1; k < leg.coordinates.length; k++) {
        const seg = d3.geoDistance(leg.coordinates[k - 1], leg.coordinates[k]);
        if (need <= seg) { here = d3.geoInterpolate(leg.coordinates[k - 1], leg.coordinates[k])(seg ? need / seg : 0); break; }
        need -= seg; here = leg.coordinates[k]; passed.push(here);
      }
      const before = lineOf(VERNE.slice(0, i)).coordinates;
      return { idx: i - 1, coords: [...before, ...passed.slice(1), here], here, moving: b };
    }
    window.verneShow = day => {
      const s = at(day), st = VERNE[s.idx], ru = lang === 'ru';
      done.datum({ type: 'LineString', coordinates: s.coords }).attr('d', m.path);
      me.attr('transform', `translate(${proj(s.here)})`);
      dots.classed('on', (d, k) => k === s.idx);
      $('v-daylab').textContent = `${t('day')} ${Math.floor(day)}`;
      $('vc-day').textContent = `${t('day')} ${Math.floor(st.day)}`;
      $('vc-place').textContent = ru ? st.ru : st.en;
      const how = s.moving && s.moving.how ? ` · ${HOW[s.moving.how][ru ? 1 : 0]} → ${ru ? s.moving.ru : s.moving.en}` : '';
      const date = ru ? st.date.replace('Oct', 'окт.').replace('Nov', 'нояб.').replace('Dec', 'дек.') : st.date;
      $('vc-date').textContent = date + how;
      $('vc-quote').textContent = st.quote ? `“${st.quote}”` : '';
      $('vc-fact').textContent = st.fact ? st.fact[ru ? 'ru' : 'en'] : '';
      const ph = (window.PHOTOS || {})[st.id] || [], pbox = $('vc-photos');
      $('vc-photos-box').hidden = !ph.length;
      if (pbox._stop !== st.id) { pbox._stop = st.id; pbox.textContent = ''; gallery('vc-photos', ph); }
      $('vc-fig').hidden = !st.img;
      if (st.img) { const L = lang === 'ru' ? 'ru' : 'en'; $('vc-img').src = st.img.thumb; $('vc-img').alt = st.img.t[L]; $('vc-cap').textContent = st.img.t[L]; $('vc-img').onclick = () => openLb(st.img); }
    };
    const input = $('v-day');
    input.oninput = () => verneShow(+input.value);
    let timer = null;
    $('v-play').onclick = () => {
      if (timer) { clearInterval(timer); timer = null; $('v-play').textContent = '▶'; return; }
      if (+input.value >= 80) input.value = 0;
      $('v-play').textContent = '❚❚';
      timer = setInterval(() => {
        input.value = Math.min(80, +input.value + 0.25); verneShow(+input.value);
        if (+input.value >= 80) $('v-play').click();
      }, 60);
    };
    verneShow(0);
  }

  // the rest loads only when the reader scrolls near it: each journey is its own chunk
  const near = (id, fn) => {
    const el = document.getElementById(id);
    if (!('IntersectionObserver' in window)) return fn();
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); fn(); } }, { rootMargin: '800px 0px' });
    io.observe(el);
  };
  let dressP = null; const dress = () => dressP || (dressP = topo('data/traveller-dress.json').catch(() => ({})));
  near('verne', async () => { const g = await dress(); gallery('dress-verne', [...(g.verne || []), ...(PP.people || [])]); });
  near('journeys', () => loadJourneys(PP, dress));
})();

async function loadJourneys(PP, dress) {
  // small journeys: detailed borders of Europe (50m cut to the countries around the routes)
  const eu = await topo('data/europe-50m.json');
  const euLand = topojson.merge(eu, eu.objects.countries.geometries);
  const euBorders = topojson.mesh(eu, eu.objects.countries, (a, b) => a !== b);
  function journeyMap(id, stops, labels) {
    const el = document.getElementById(id);
    const line = { type: 'LineString', coordinates: stops.map(s => [s.lon, s.lat]) };
    const proj = d3.geoMercator().fitExtent([[110, 80], [dims(el)[0] - 110, dims(el)[1] - 80]], line);
    const m = baseMap(el, proj, euLand, euBorders);
    m.svg.append('path').datum(line).attr('class', 'route').attr('d', m.path);
    m.svg.selectAll('circle').data(stops).join('circle').attr('class', 'dot').attr('r', 3)
      .attr('transform', d => `translate(${proj([d.lon, d.lat])})`);
    m.svg.selectAll('text').data(stops.filter(s => labels.includes(s.en))).join('text').attr('class', 'plabel')
      .attr('x', d => proj([d.lon, d.lat])[0] + 6).attr('y', d => proj([d.lon, d.lat])[1] + 4).text(d => d.en);
  }
  const ch = (await (await fetch('data/europe-1789.json')).json()).slice(0, 28);
  journeyMap('map-1789', ch, ['Basel', 'Zurich', 'Bern', 'Grindelwald', 'Lausanne', 'Geneva']);
  let cev = CEVENNES;
  try { cev = await topo('data/cevennes-1878.json'); } catch (e) {}
  journeyMap('map-1878', cev, ['Le Monastier', 'Langogne', 'Le Pont-de-Montvert', 'Florac', 'Saint-Jean-du-Gard']);
  // period engravings and postcards (journey-images.json), traveller's dress and kit (traveller-dress.json)
  try { const g = await topo('data/journey-images.json'); gallery('thumbs-1789', g.ch1789); gallery('thumbs-1878', g.cevennes); } catch (e) {}
  gallery('thumbs-1789', PP.ch1789); gallery('thumbs-1878', PP.cevennes);
  const g = await dress(); gallery('dress-1789', g.ch1789); gallery('dress-1878', g.cevennes);
}

/* Stevenson, Travels with a Donkey in the Cévennes, 22 Sep – 3 Oct 1878. DRAFT coordinates; research file replaces. */
var CEVENNES = [
  { en: 'Le Monastier', lon: 3.993, lat: 44.938 }, { en: 'Le Bouchet-Saint-Nicolas', lon: 3.789, lat: 44.888 },
  { en: 'Pradelles', lon: 3.884, lat: 44.769 }, { en: 'Langogne', lon: 3.855, lat: 44.727 },
  { en: 'Cheylard-l’Évêque', lon: 3.803, lat: 44.646 }, { en: 'Our Lady of the Snows', lon: 3.924, lat: 44.612 },
  { en: 'La Bastide', lon: 3.900, lat: 44.590 }, { en: 'Le Bleymard', lon: 3.733, lat: 44.487 },
  { en: 'Mont Lozère', lon: 3.755, lat: 44.428 }, { en: 'Le Pont-de-Montvert', lon: 3.745, lat: 44.367 },
  { en: 'Florac', lon: 3.594, lat: 44.324 }, { en: 'Cassagnas', lon: 3.740, lat: 44.258 },
  { en: 'Saint-Germain-de-Calberte', lon: 3.808, lat: 44.218 }, { en: 'Saint-Jean-du-Gard', lon: 3.883, lat: 44.104 },
];

/* ---------- book links and contact form ---------- */
(() => {
  Object.assign(EN, {c_need: 'Please fill in your name, e-mail and message.', c_mail: 'Opening your mail program — send the letter from there.',
    c_ok: 'Thank you, your message has been sent.', c_fail: 'Could not send. Please write to hello@aurav.ae.'});
  const f = document.getElementById('cform'), out = document.getElementById('cstatus');
  const TO = 'hello@aurav.ae', ENDPOINT = f.dataset.endpoint || '';  // set data-endpoint on the form when a mail service exists
  f.addEventListener('submit', async ev => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(f));
    if (d.website) return;  // honeypot
    if (!d.name.trim() || !d.message.trim() || !f.email.checkValidity()) { out.textContent = t('c_need'); return; }
    if (ENDPOINT) {
      try {
        const r = await fetch(ENDPOINT, {method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({name: d.name, email: d.email, message: d.message, lang})});
        if (!r.ok) throw 0;
        out.textContent = t('c_ok'); f.reset();
      } catch (e) { out.textContent = t('c_fail'); }
      return;
    }
    location.href = 'mailto:' + TO + '?subject=' + encodeURIComponent('Books that Travel — ' + d.name) +
      '&body=' + encodeURIComponent(d.message + '\n\n' + d.name + '\n' + d.email);
    out.textContent = t('c_mail');
  });
})();
