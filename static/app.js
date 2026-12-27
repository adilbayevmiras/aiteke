'use strict';
/* Айтеке — клиент. Без сборки и зависимостей. */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* приватный режим */ } },
};

const T = {
  ru: {
    tagline: 'ИИ-юрист Казахстана', newChat: 'Новый разговор', clearAll: 'Очистить историю',
    railNote: 'Справочная информация, не юридическая консультация.',
    tabChat: 'Консультация', tabOracle: 'Оракул', tabDoc: 'Документ', tabLaws: 'Законы',
    chatPh: 'Задай вопрос о законе…',
    helloH: 'Спроси про закон\u00a0— получишь статью, а не догадку', helloP: 'Отвечаю по тексту кодексов Казахстана и показываю дословную норму, на которую опираюсь. Если в базе ответа нет, так и скажу.',
    scenarios: 'Частые ситуации', toOracle: 'Оракул',
    oracleH: 'Оракул: разбор ситуации', oracleLead: 'Опиши, что произошло: кто, когда, что подписано, какие есть доказательства. Оракул оценит перспективы и риски и подскажет шаги. Процентов выигрыша он не обещает: статистики судебной практики у него нет.',
    oraclePh: 'Например: работаю 3 года по договору, вчера вручили уведомление о сокращении, но мою должность не сократили…', oracleGo: 'Разобрать ситуацию', oracleFollow: 'Дополнить ситуацию', oracleFollowPh: 'Что ещё важно? Новые факты, документы, ответ работодателя…',
    docH: 'Проверка документа', docLead: 'Загрузи договор, приказ или претензию: PDF, DOCX, текст или фото. Я отмечу рискованные пункты и сверю их с нормами из базы.',
    drop: 'Перетащи файл сюда или нажми, чтобы выбрать', focusPh: 'На что обратить внимание? (необязательно)', docTextPh: 'Или вставь текст документа сюда', docGo: 'Проверить документ',
    lawsH: 'Справочник норм', lawsLead: 'Поиск по тексту загруженных кодексов. Можно написать слова («залог аренда») или номер: «ст. 52 трудовой».', findPh: 'Что найти в законах?', find: 'Найти', catalogH: 'В базе сейчас',
    normsH: 'Нормы, на которые опирается ответ', normsFoot: 'Текст дословно из загруженных кодексов. Актуальность проверяйте на adilet.zan.kz.',
    copy: 'Копировать', copied: 'Скопировано', regen: 'Ещё раз', toChat: 'В чат', print: 'Печать / PDF', showNorms: 'Нормы',
    thinking: 'Ищу нормы и отвечаю…', newTitle: 'Новый разговор', noHistory: 'Здесь появятся твои разговоры.',
    errNet: 'Не удалось связаться с сервером. Проверь интернет и попробуй ещё раз.', retry: 'Повторить',
    emptyIndex: 'База законов пуста. Положи кодексы в папку laws/ и выполни: python scripts/build_index.py',
    noKey: 'Ключ модели не настроен (GROQ_API_KEY). Ответы не заработают, пока его нет в .env.',
    notFound: 'Ничего не найдено. Попробуй другие слова.', article: 'ст.', fragment: 'фрагмент', articles: 'статей', confirmClear: 'Удалить все разговоры на этом устройстве?',
    fileChosen: 'Файл', needInput: 'Загрузи файл или вставь текст.', oracleMin: 'Опиши ситуацию подробнее — хотя бы пару предложений.', analyzing: 'Читаю документ и сверяю с нормами…', oracleWorking: 'Анализирую ситуацию…',
    tabTools: 'Инструменты', toolsH: 'Инструменты', toolsLead: 'Калькуляторы считают по формулам из статей, без ИИ.',
    dlH: 'Сроки по трудовому спору', dlKind: 'Какой спор', dlFire: 'Увольнение: в согласительную комиссию', dlCourt: 'Увольнение: в суд после комиссии', dlDirect: 'Увольнение: сразу в суд (комиссия не нужна)', dlOther: 'Другой трудовой спор',
    dlDateFire: 'Когда вручили или отправили заказным письмом приказ', dlDateCourt: 'Когда вручили или отправили решение комиссии', dlDateOther: 'Когда ты узнал о нарушении', dlLast: 'Крайний срок', dlLeft: 'Осталось дней', dlPast: 'Срок прошёл.', dlRestore: 'Комиссия может восстановить срок, если причина пропуска уважительная.', dlLawyer: 'Обратись к юристу сразу.', dlSafe: 'Не откладывай на последний день. Медиация или отсутствие комиссии приостанавливают срок.', dlWage: 'По невыплаченной зарплате Конституционный суд допускает обращение в суд в пределах трёх лет.', dlNoTerm: 'Конституционный суд (постановление № 88-НП от 12.06.2026) признал трёхмесячный срок для этого случая не соответствующим Конституции. Точную дату я не назову: подавай как можно раньше и уточни срок у юриста.', art160: 'Текст ст. 160 ТК',
    alH: 'Алименты на детей', alIncome: 'Доход родителя в месяц, тенге', alKids: 'Сколько детей', alMonth: 'в месяц', alShare1: 'четверть дохода', alShare2: 'треть дохода', alShare3: 'половина дохода', alNote: 'Это доли при взыскании через суд без соглашения. Суд может уменьшить или увеличить их.', art139: 'Текст ст. 139 Кодекса о семье',
    mrpH: 'МРП в тенге', mrpCount: 'Сколько МРП', mrpYear: 'Год',
    drH: 'Составить заявление', drKind: 'Какой документ', drSalary: 'Претензия о зарплате', drReinstate: 'В комиссию о восстановлении на работе', drGoods: 'Продавцу о браке', drRent: 'Арендодателю', drOther: 'Другое заявление', drPh: 'Что произошло, когда, чего ты хочешь добиться', drGo: 'Составить черновик', drNote: 'ФИО и адрес не вписывай: впишешь в готовый файл.', drWorking: 'Составляю черновик…', download: 'Скачать .doc', drCheck: 'Это черновик. Перед подачей заполни скобки и покажи юристу.',
    howH: 'Как это работает', how1: 'Находит статьи', how1t: 'Ищет по тексту кодексов нормы, подходящие к твоему вопросу.', how2: 'Отвечает по ним', how2t: 'Пишет простыми словами и помечает, на какую статью опирается.', how3: 'Даёт проверить', how3t: 'Открой статью рядом с ответом и прочитай дословный текст.',
    examples: ['Меня уволили без предупреждения. Что делать?', 'Как подать на алименты?', 'Магазин не принимает бракованный товар', 'Не платят зарплату второй месяц'],
    mic: 'Говори…', privacy: 'ИИН, телефоны, карты и счета в тексте скрываются до отправки в модель. Фото уходит на распознавание как есть: закрой на нём личные данные.',
    masked: 'Личные номера скрыты перед отправкой', ask: 'Спросить',
  },
  kz: {
    tagline: 'Қазақстанның ЖИ-заңгері', newChat: 'Жаңа әңгіме', clearAll: 'Тарихты тазалау',
    railNote: 'Анықтамалық ақпарат, заңгерлік кеңес емес.',
    tabChat: 'Кеңес', tabOracle: 'Оракул', tabDoc: 'Құжат', tabLaws: 'Заңдар',
    chatPh: 'Заң туралы сұрақ қой…',
    helloH: 'Заң туралы сұра\u00a0— болжам емес, бап аласың', helloP: 'Қазақстан кодекстерінің мәтіні бойынша жауап беремін және сүйенген нормамды сөзбе-сөз көрсетемін. Базада жауап болмаса, ашық айтамын.',
    scenarios: 'Жиі кездесетін жағдайлар', toOracle: 'Оракул',
    oracleH: 'Оракул: жағдайды талдау', oracleLead: 'Не болғанын сипатта: кім, қашан, не қол қойылды, қандай дәлел бар. Оракул мүмкіндіктер мен тәуекелдерді бағалап, қадамдарды ұсынады. Жеңіс пайызын уәде етпейді: онда сот тәжірибесінің статистикасы жоқ.',
    oraclePh: 'Мысалы: 3 жыл шарт бойынша жұмыс істеймін, кеше қысқарту туралы хабарлама тапсырды, бірақ менің лауазымым қысқартылмаған…', oracleGo: 'Жағдайды талдау', oracleFollow: 'Жағдайды толықтыру', oracleFollowPh: 'Тағы не маңызды? Жаңа фактілер, құжаттар, жұмыс берушінің жауабы…',
    docH: 'Құжатты тексеру', docLead: 'Шарт, бұйрық немесе талап-арызды жүктеңіз: PDF, DOCX, мәтін немесе фото. Тәуекелді тармақтарды белгілеп, базадағы нормалармен салыстырамын.',
    drop: 'Файлды осы жерге тастаңыз немесе таңдау үшін басыңыз', focusPh: 'Неге назар аудару керек? (міндетті емес)', docTextPh: 'Немесе құжат мәтінін осында қойыңыз', docGo: 'Құжатты тексеру',
    lawsH: 'Нормалар анықтамалығы', lawsLead: 'Жүктелген кодекстердің мәтіні бойынша іздеу. Сөздер («кепілақы жалдау») немесе нөмір: «52-бап еңбек».', findPh: 'Заңдардан нені іздейміз?', find: 'Іздеу', catalogH: 'Қазіргі базада',
    normsH: 'Жауап сүйенетін нормалар', normsFoot: 'Мәтін жүктелген кодекстерден сөзбе-сөз алынған. Өзектілігін adilet.zan.kz сайтында тексеріңіз.',
    copy: 'Көшіру', copied: 'Көшірілді', regen: 'Қайта', toChat: 'Чатқа', print: 'Басып шығару / PDF', showNorms: 'Нормалар',
    thinking: 'Нормаларды іздеп, жауап дайындап жатырмын…', newTitle: 'Жаңа әңгіме', noHistory: 'Әңгімелеріңіз осында пайда болады.',
    errNet: 'Серверге қосыла алмадым. Интернетті тексеріп, қайта көріңіз.', retry: 'Қайталау',
    emptyIndex: 'Заңдар базасы бос. Кодекстерді laws/ папкасына салып, іске қосыңыз: python scripts/build_index.py',
    noKey: 'Модель кілті бапталмаған (GROQ_API_KEY). .env файлына қоспайынша жауап жұмыс істемейді.',
    notFound: 'Ештеңе табылмады. Басқа сөздерді көріңіз.', article: 'бап', fragment: 'үзінді', articles: 'бап', confirmClear: 'Осы құрылғыдағы барлық әңгімелерді өшіру керек пе?',
    fileChosen: 'Файл', needInput: 'Файл жүктеңіз немесе мәтін қойыңыз.', oracleMin: 'Жағдайды толығырақ сипаттаңыз — кемінде екі сөйлем.', analyzing: 'Құжатты оқып, нормалармен салыстырудамын…', oracleWorking: 'Жағдайды талдап жатырмын…',
    tabTools: 'Құралдар', toolsH: 'Құралдар', toolsLead: 'Калькуляторлар баптардағы ережемен ЖИ-сіз есептейді.',
    dlH: 'Еңбек дауы бойынша мерзімдер', dlKind: 'Қандай дау', dlFire: 'Жұмыстан шығару: келісу комиссиясына', dlCourt: 'Жұмыстан шығару: комиссиядан кейін сотқа', dlDirect: 'Жұмыстан шығару: бірден сотқа (комиссия қажет емес)', dlOther: 'Басқа еңбек дауы',
    dlDateFire: 'Бұйрық қашан табыс етілді немесе тапсырысты хатпен жіберілді', dlDateCourt: 'Комиссия шешімі қашан табыс етілді немесе жіберілді', dlDateOther: 'Құқығыңыз бұзылғанын қашан білдіңіз', dlLast: 'Соңғы мерзім', dlLeft: 'Қалған күн', dlPast: 'Мерзім өтіп кетті.', dlRestore: 'Себебі дәлелді болса, комиссия мерзімді қалпына келтіре алады.', dlLawyer: 'Бірден заңгерге хабарласыңыз.', dlSafe: 'Соңғы күнге қалдырмаңыз. Медиация немесе комиссияның болмауы мерзімді тоқтата тұрады.', dlWage: 'Төленбеген жалақы бойынша Конституциялық Сот үш жыл шегінде сотқа жүгінуге жол береді.', dlNoTerm: 'Конституциялық Сот (12.06.2026 № 88-НҚ қаулысы) бұл жағдайдағы үш айлық мерзімді Конституцияға сәйкес емес деп таныды. Нақты күнді айтпаймын: мүмкіндігінше ертерек беріңіз және мерзімді заңгерден нақтылаңыз.', art160: 'ЕК 160-бабының мәтіні',
    alH: 'Балаларға алимент', alIncome: 'Ата-ананың айлық табысы, теңге', alKids: 'Бала саны', alMonth: 'айына', alShare1: 'табыстың төрттен бірі', alShare2: 'табыстың үштен бірі', alShare3: 'табыстың жартысы', alNote: 'Бұл келісім болмағанда сот арқылы өндірілетін үлестер. Сот оларды азайтуы не көбейтуі мүмкін.', art139: 'Отбасы кодексінің 139-бабы',
    mrpH: 'АЕК теңгемен', mrpCount: 'Неше АЕК', mrpYear: 'Жыл',
    drH: 'Өтініш құрастыру', drKind: 'Қандай құжат', drSalary: 'Жалақы туралы талап-арыз', drReinstate: 'Жұмысқа қайта алу туралы комиссияға', drGoods: 'Сатушыға ақау туралы', drRent: 'Жалға берушіге', drOther: 'Басқа өтініш', drPh: 'Не болды, қашан, неге қол жеткізгіңіз келеді', drGo: 'Жобасын жасау', drNote: 'Аты-жөні мен мекенжайды жазбаңыз: дайын файлға жазасыз.', drWorking: 'Жобаны құрастырып жатырмын…', download: '.doc жүктеу', drCheck: 'Бұл жоба. Тапсырар алдында жақшаларды толтырып, заңгерге көрсетіңіз.',
    howH: 'Қалай жұмыс істейді', how1: 'Баптарды табады', how1t: 'Сұрағыңызға сәйкес нормаларды кодекстер мәтінінен іздейді.', how2: 'Солар бойынша жауап береді', how2t: 'Қарапайым тілмен жазып, қай бапқа сүйенгенін белгілейді.', how3: 'Тексеруге мүмкіндік береді', how3t: 'Жауаптың жанынан бапты ашып, сөзбе-сөз мәтінін оқыңыз.',
    examples: ['Мені ескертусіз жұмыстан шығарды. Не істеймін?', 'Алиментке қалай арыз беремін?', 'Дүкен ақаулы тауарды қабылдамайды', 'Екі ай жалақы төлемеді'],
    mic: 'Айтыңыз…', privacy: 'Мәтіндегі ЖСН, телефон, карта мен шот нөмірлері модельге жіберілмес бұрын жасырылады. Фото танылуға сол күйі жіберіледі: ондағы жеке деректерді жабыңыз.',
    masked: 'Жіберер алдында жасырылған жеке нөмірлер', ask: 'Сұрау',
  },
};

let lang = store.get('aiteke_lang', 'ru');
let chats = store.get('aiteke_chats', []);
let activeId = store.get('aiteke_active', null);
let busy = false;
let oracleLast = '';   // последний анализ и ситуация (для дополнения)
let oracleSit = '';
const t = k => (T[lang][k] ?? T.ru[k] ?? k);

/* ---------- безопасный мини-Markdown ---------- */
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function inline(s) {
  return s
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[\s(])_(.+?)_(?=[\s).,;:!?]|$)/g, '$1<em>$2</em>')
    .replace(/\[(?:Источник|Дереккөз|Источники)\s*(\d+)\]/g, '<button class="cite" data-n="$1" type="button">$1</button>');
}
function md(src) {
  const lines = esc(src || '').split('\n');
  let html = '', list = null;
  const close = () => { if (list) { html += `</${list}>`; list = null; } };
  for (const raw of lines) {
    const l = raw.trimEnd();
    let m;
    if ((m = l.match(/^#{1,4}\s+(.*)$/))) { close(); html += `<h2>${inline(m[1])}</h2>`; }
    else if ((m = l.match(/^\s*[-*•]\s+(.*)$/))) { if (list !== 'ul') { close(); html += '<ul>'; list = 'ul'; } html += `<li>${inline(m[1])}</li>`; }
    else if ((m = l.match(/^\s*\d+[.)]\s+(.*)$/))) { if (list !== 'ol') { close(); html += '<ol>'; list = 'ol'; } html += `<li>${inline(m[1])}</li>`; }
    else if (!l.trim()) close();
    else { close(); html += `<p>${inline(l)}</p>`; }
  }
  close();
  return html;
}

/* ---------- состояние чатов ---------- */
const save = () => { store.set('aiteke_chats', chats.slice(0, 60)); store.set('aiteke_active', activeId); };
const cur = () => chats.find(c => c.id === activeId);
function newChat(select = true) {
  const c = { id: 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), title: '', messages: [], ts: Date.now() };
  chats.unshift(c);
  if (select) activeId = c.id;
  save();
  return c;
}
function renderHistory() {
  const box = $('#history');
  const items = chats.filter(c => c.messages.length);
  if (!items.length) { box.innerHTML = `<p class="h-empty">${esc(t('noHistory'))}</p>`; return; }
  box.innerHTML = '';
  for (const c of items) {
    const b = document.createElement('div');
    b.className = 'h-item' + (c.id === activeId ? ' on' : '');
    b.tabIndex = 0;
    b.innerHTML = `<span>${esc(c.title || t('newTitle'))}</span><button class="del" aria-label="Удалить" type="button"><svg><use href="#i-trash"/></svg></button>`;
    b.onclick = e => {
      if (e.target.closest('.del')) { chats = chats.filter(x => x.id !== c.id); if (activeId === c.id) activeId = null; save(); ensureChat(); renderAll(); return; }
      activeId = c.id; save(); showTab('chat'); renderAll(); closeRail();
    };
    b.onkeydown = e => { if (e.key === 'Enter') b.onclick(e); };
    box.append(b);
  }
}
function ensureChat() {
  if (!cur()) {
    const empty = chats.find(c => !c.messages.length);
    if (empty) activeId = empty.id; else newChat();
  }
}

/* ---------- сценарии ---------- */
let scenarios = [];
async function loadScenarios() {
  try { scenarios = (await (await fetch('/api/scenarios')).json()).items; } catch { scenarios = []; }
}

/* ---------- рендер чата ---------- */
function srcLabel(s) { return s.article ? `${t('article')} ${s.article}` : t('fragment'); }
function sourcesHtml(srcs) {
  if (!srcs || !srcs.length) return '';
  return `<div class="srcs">${srcs.map(s => `<button class="chip" type="button" data-n="${s.n}"><b>${esc(srcLabel(s))}</b><span>${esc(s.law)}</span></button>`).join('')}</div>`;
}
function msgEl(m, idx) {
  const el = document.createElement('div');
  el.className = 'msg ' + (m.role === 'user' ? 'user' : 'ai');
  if (m.role === 'user') { el.innerHTML = `<div class="bubble">${esc(m.content)}</div>`; return el; }
  el._src = m.sources || [];
  el.innerHTML = `<div class="bubble md">${m.error ? `<div class="err">${esc(m.content)}</div>` : md(m.content)}</div>${sourcesHtml(m.sources)}
    <div class="acts"><button class="act" data-a="copy" type="button"><svg><use href="#i-copy"/></svg>${esc(t('copy'))}</button>
    ${m.sources && m.sources.length ? `<button class="act" data-a="norms" type="button"><svg><use href="#i-book"/></svg>${esc(t('showNorms'))}</button>` : ''}
    ${m.error ? `<button class="act" data-a="retry" type="button"><svg><use href="#i-refresh"/></svg>${esc(t('retry'))}</button>` : ''}</div>`;
  el.dataset.idx = idx;
  return el;
}
/* шанырак: свод юрты. Каждая линия прорисовывается по очереди. */
function shanyrak() {
  const at = (r, i) => `${(120 + r * Math.cos(i * Math.PI / 16)).toFixed(1)} ${(120 + r * Math.sin(i * Math.PI / 16)).toFixed(1)}`;
  const rays = Array.from({ length: 32 }, (_, i) => `<path class="ray" pathLength="1" d="M${at(84, i)}L${at(i % 2 ? 102 : 116, i)}"/>`).join('');
  const h = [-22, 0, 22].map(o => `<path class="bar" pathLength="1" d="M${54 - Math.abs(o) / 6} ${120 + o}Q120 ${82 + o} ${186 + Math.abs(o) / 6} ${120 + o}"/>`).join('');
  const v = [-22, 0, 22].map(o => `<path class="bar" pathLength="1" d="M${120 + o} ${54 - Math.abs(o) / 6}Q${82 + o} 120 ${120 + o} ${186 + Math.abs(o) / 6}"/>`).join('');
  return `<svg class="shanyrak" viewBox="0 0 240 240" aria-hidden="true">${rays}<circle class="rim" pathLength="1" cx="120" cy="120" r="72"/><circle class="rim thin" pathLength="1" cx="120" cy="120" r="80"/>${h}${v}</svg>`;
}
function renderHello(log) {
  const sc = scenarios.map(s => `<button class="sc" type="button" data-sc="${s.id}"><svg><use href="#i-${s.icon}"/></svg><span><b>${esc(s.title[lang])}</b><small>${esc(s.hint[lang])}</small></span>${s.mode === 'oracle' ? `<span class="tag">${esc(t('toOracle'))}</span>` : ''}</button>`).join('');
  log.innerHTML = `<section class="hero"><canvas class="sky" aria-hidden="true"></canvas>
      <div class="hero-in"><h1>${esc(t('helloH'))}</h1><p>${esc(t('helloP'))}</p>
        <form class="ask" id="heroForm"><input id="heroInput" maxlength="2000" autocomplete="off" aria-label="${esc(t('chatPh'))}" placeholder="${esc(t('chatPh'))}"><button type="submit">${esc(t('ask'))}<svg><use href="#i-send"/></svg></button></form>
        <p class="hello-stat" id="helloStat">${esc(statText)}</p></div></section>
    <div class="home-body"><h2 class="h2">${esc(t('scenarios'))}</h2><div class="sc-list">${sc}</div>
      <h2 class="h2">${esc(t('howH'))}</h2><ol class="how">${[1, 2, 3].map(i => `<li><b>${esc(t('how' + i))}</b><span>${esc(t('how' + i + 't'))}</span></li>`).join('')}</ol></div>`;
  Scene.start($('.sky', log));
  $('#heroForm').onsubmit = e => { e.preventDefault(); const v = $('#heroInput').value.trim(); if (v) sendChat(v); else $('#heroInput').focus(); };
  cycleExamples($('#heroInput'));
  $$('.sc', log).forEach((b, i) => {
    b.style.setProperty('--i', i);
    b.onpointermove = e => { const r = b.getBoundingClientRect(); b.style.setProperty('--x', `${e.clientX - r.left}px`); b.style.setProperty('--y', `${e.clientY - r.top}px`); };
  });
}
/* в пустом поле печатаются примеры вопросов */
let typer = 0;
function cycleExamples(input) {
  clearTimeout(typer);
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const list = t('examples');
  let q = 0, n = 0, dir = 1;
  const tick = () => {
    if (!input.isConnected) return;
    n += dir;
    input.placeholder = list[q].slice(0, n) || ' ';
    let wait = dir > 0 ? 55 : 22;
    if (n >= list[q].length) { dir = -1; wait = 2200; } else if (n <= 0) { dir = 1; q = (q + 1) % list.length; wait = 350; }
    typer = setTimeout(tick, wait);
  };
  typer = setTimeout(tick, 2600);
}
let statText = '';
function renderChat() {
  const log = $('#chatLog'), c = cur();
  log.innerHTML = '';
  const home = !c || !c.messages.length;
  $('#pane-chat').classList.toggle('home', home);
  if (home) { renderHello(log); $('#chatScroll').scrollTop = 0; return; }
  Scene.stop();
  c.messages.forEach((m, i) => log.append(msgEl(m, i)));
  scrollDown(true);
}
function scrollDown(force) {
  const s = $('#chatScroll');
  const near = s.scrollHeight - s.scrollTop - s.clientHeight < 160;
  if (force || near) s.scrollTop = s.scrollHeight;
}

/* ---------- отправка в чат (стриминг) ---------- */
async function sendChat(text, retryOf) {
  text = (text || '').trim();
  if (!text || busy) return;
  const c = cur();
  if (retryOf === undefined) {
    c.messages.push({ role: 'user', content: text });
    if (!c.title) c.title = text.slice(0, 48);
  }
  busy = true; $('#chatSend').disabled = true;
  const history = c.messages.slice(0, -1).filter(m => !m.error).map(m => ({ role: m.role, content: m.content }));
  const ai = { role: 'assistant', content: '', sources: [] };
  c.messages.push(ai);
  renderChat(); renderHistory();
  const el = $('#chatLog').lastElementChild;
  const bubble = $('.bubble', el);
  bubble.innerHTML = `<span class="dots"><i></i><i></i><i></i></span>`;
  scrollDown(true);
  try {
    const r = await fetch('/api/ask/stream', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: text, lang, history }) });
    const ct = r.headers.get('content-type') || '';
    if (!r.ok || ct.includes('application/json')) {
      const j = await r.json();
      if (j.error) throw new Error(j.error);
      ai.content = j.answer; ai.sources = j.sources || []; if (j.cited && j.cited.length) ai.sources = ai.sources.filter(x => j.cited.includes(x.n));
    } else {
      const reader = r.body.getReader(), dec = new TextDecoder();
      let buf = '', disclaimer = '';
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let nl;
        while ((nl = buf.indexOf('\n')) >= 0) {
          const line = buf.slice(0, nl).trim(); buf = buf.slice(nl + 1);
          if (!line) continue;
          const ev = JSON.parse(line);
          if (ev.type === 'sources') { ai.sources = ev.sources; }
          else if (ev.type === 'delta') { ai.content += ev.text; bubble.innerHTML = md(ai.content); scrollDown(); }
          else if (ev.type === 'error') throw new Error(ev.message);
          else if (ev.type === 'done') { if (ev.warning) ai.content += `\n\n${ev.warning}`; disclaimer = ev.disclaimer || ''; if (ev.cited && ev.cited.length) ai.sources = ai.sources.filter(x => ev.cited.includes(x.n)); }
        }
      }
      if (disclaimer && !/Это справочная информация|Бұл анықтамалық ақпарат/.test(ai.content.slice(-400))) ai.content += `\n\n_${disclaimer}_`;
    }
    if (ai.sources.length) openNorms(ai.sources, null, false);
  } catch (e) {
    ai.error = true;
    ai.content = (e && e.message && e.message !== 'Failed to fetch') ? e.message : t('errNet');
    ai.retryText = text;
  }
  busy = false; $('#chatSend').disabled = false;
  save(); renderChat(); renderHistory();
}

/* ---------- панель норм ---------- */
/* В PDF строки разорваны посреди фразы: склеиваем, сохраняя пункты и части статьи. Слова не меняются. */
const reflow = s => s.replace(/\n(?!\s*(?:\d+(?:-\d+)?[.)]\s|Статья\s|\d+(?:-\d+)?-бап|Примечани|Ескерт|Сноска))/g, ' ');
function openNorms(srcs, focusN, show = true) {
  const body = $('#normsBody');
  body.innerHTML = srcs.map(s => `<div class="norm" id="norm-${s.n}"><h4>${esc(srcLabel(s))}${s.title ? '. ' + esc(s.title) : ''}</h4><div class="t">[${s.n}] ${esc(s.law)}</div><pre>${esc(reflow(s.text))}</pre></div>`).join('');
  if (show) $('.shell').classList.add('norms-open');
  if (focusN) {
    const n = $('#norm-' + focusN);
    if (n) { n.scrollIntoView({ block: 'start' }); n.classList.add('flash'); setTimeout(() => n.classList.remove('flash'), 1400); }
  }
}
function showNormsFor(el, n) {
  const src = el._src || [];
  if (!src.length) return;
  openNorms(src, n || null, true);
}

/* ---------- вкладки ---------- */
function showTab(name) {
  $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === name));
  $$('.pane').forEach(p => p.classList.toggle('on', p.id === 'pane-' + name));
  if (name !== 'chat') $('.shell').classList.remove('norms-open');
  if (name === 'laws') loadCatalog();
  store.set('aiteke_tab', name);
}

/* ---------- Оракул ---------- */
function resultCard(html, sources) {
  return `<div class="result" data-has-src="${sources && sources.length ? 1 : 0}"><div class="md">${md(html)}</div>${sourcesHtml(sources)}
  <div class="acts"><button class="act" data-a="copy" type="button"><svg><use href="#i-copy"/></svg>${esc(t('copy'))}</button>
  ${sources && sources.length ? `<button class="act" data-a="norms" type="button"><svg><use href="#i-book"/></svg>${esc(t('showNorms'))}</button>` : ''}
  <button class="act" data-a="print" type="button"><svg><use href="#i-print"/></svg>${esc(t('print'))}</button></div></div>`;
}
const maskedNote = j => (j.masked ? `<p class="masked">${esc(t('masked'))}: ${Number(j.masked)}</p>` : '');
async function post(url, body, isForm) {
  const r = await fetch(url, { method: 'POST', headers: isForm ? undefined : { 'Content-Type': 'application/json' }, body: isForm ? body : JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: t('errNet') }));
  if (!r.ok || j.error) throw new Error(j.error || t('errNet'));
  return j;
}
async function runOracle(extra) {
  const inp = $('#oracleInput');
  const text = inp.value.trim();
  if (text.length < 25) { $('#oracleOut').innerHTML = `<div class="err">${esc(t('oracleMin'))}</div>`; return; }
  const out = $('#oracleOut'), btn = $('#oracleGo');
  btn.disabled = true;
  out.innerHTML = `<div class="result"><span class="dots"><i></i><i></i><i></i></span> <span class="muted">${esc(t('oracleWorking'))}</span></div>`;
  try {
    const sit = extra ? oracleSit + '\n\n+ ' + extra : text;
    const j = await post('/api/oracle', { situation: sit, lang, prev_analysis: extra ? oracleLast : '' });
    oracleSit = sit; oracleLast = j.analysis;
    out.innerHTML = maskedNote(j) + resultCard(j.analysis, j.sources) + `<div class="followup"><h3 class="h3">${esc(t('oracleFollow'))}</h3><textarea id="oracleExtra" rows="3" placeholder="${esc(t('oracleFollowPh'))}"></textarea><div class="row"><button class="btn" id="oracleMore" type="button">${esc(t('oracleFollow'))}</button><button class="btn" id="oracleChat" type="button">${esc(t('toChat'))}</button></div></div>`;
    $('.result', out)._src = j.sources;
    $('#oracleMore').onclick = () => { const v = $('#oracleExtra').value.trim(); if (v) runOracle(v); };
    $('#oracleChat').onclick = () => { const c = newChat(); c.title = text.slice(0, 48); showTab('chat'); renderAll(); $('#chatInput').value = text; $('#chatInput').focus(); };
  } catch (e) { out.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  btn.disabled = false;
}

/* ---------- Документ ---------- */
let docFile = null;
function setFile(f) {
  docFile = f;
  const d = $('#drop');
  d.classList.toggle('has', !!f);
  $('#dropText').textContent = f ? `${t('fileChosen')}: ${f.name} (${Math.round(f.size / 1024)} КБ)` : t('drop');
}
async function runDoc() {
  const text = $('#docText').value.trim();
  const out = $('#docOut'), btn = $('#docGo');
  if (!docFile && !text) { out.innerHTML = `<div class="err">${esc(t('needInput'))}</div>`; return; }
  const fd = new FormData();
  if (docFile) fd.append('file', docFile);
  fd.append('text_input', text); fd.append('focus', $('#docFocus').value); fd.append('lang', lang);
  btn.disabled = true;
  out.innerHTML = `<div class="result"><span class="dots"><i></i><i></i><i></i></span> <span class="muted">${esc(t('analyzing'))}</span></div>`;
  try {
    const j = await post('/api/analyze', fd, true);
    out.innerHTML = maskedNote(j) + resultCard(j.analysis, j.sources);
    $('.result', out)._src = j.sources;
  } catch (e) { out.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  btn.disabled = false;
}

/* ---------- Законы ---------- */
async function loadCatalog() {
  const box = $('#catalog');
  try {
    const j = await (await fetch('/api/laws')).json();
    if (!j.laws.length) { box.innerHTML = `<div class="empty">${esc(t('emptyIndex')).replace(/(python [\w\/. ]+|laws\/)/g, '<code>$1</code>')}</div>`; return; }
    box.innerHTML = j.laws.map(l => `<div class="cat"><span>${esc(l.name)} <span class="muted">· ${l.lang === 'kz' ? 'ҚАЗ' : 'РУС'}</span></span><span>${l.articles} ${esc(t('articles'))}</span></div>`).join('');
  } catch { box.innerHTML = `<div class="err">${esc(t('errNet'))}</div>`; }
}
async function runFind(q) {
  const out = $('#findOut');
  if (!q.trim()) { out.innerHTML = ''; return; }
  try {
    const j = await (await fetch('/api/find?lang=' + lang + '&q=' + encodeURIComponent(q))).json();
    if (j.error) throw new Error(j.error);
    out.innerHTML = j.results.length ? j.results.map(r => `<div class="hit"><h4>${esc(r.law)}, ${r.article ? esc(t('article')) + ' ' + esc(r.article) : esc(t('fragment'))}${r.title ? '. ' + esc(r.title) : ''}</h4><pre>${esc(reflow(r.text))}</pre></div>`).join('') : `<div class="empty">${esc(t('notFound'))}</div>`;
  } catch (e) { out.innerHTML = `<div class="err">${esc(e.message || t('errNet'))}</div>`; }
}

/* ---------- калькуляторы: только то, что прямо написано в статьях ---------- */
/* ст. 174 ГК: то же число последнего месяца, а если такого нет — последний день месяца */
function addMonths(d, n) {
  const last = new Date(d.getFullYear(), d.getMonth() + n + 1, 0).getDate();
  return new Date(d.getFullYear(), d.getMonth() + n, Math.min(d.getDate(), last));
}
const ring = (part, label, late) => `<svg class="ring${late ? ' late' : ''}" viewBox="0 0 120 120" role="img" aria-label="${esc(label)}"><circle cx="60" cy="60" r="50"/><circle class="v" cx="60" cy="60" r="50" pathLength="100" stroke-dasharray="${(part * 100).toFixed(1)} 100"/><text x="60" y="68">${esc(label)}</text></svg>`;
const money = n => Math.round(n).toLocaleString('ru-RU') + ' ₸';
function calcDeadline() {
  const kind = $('#dlKind').value, out = $('#dlOut'), v = $('#dlDate').value;
  const direct = kind === 'direct';
  $('#dlDate').hidden = direct; $('#dlDateLabel').hidden = direct;
  $('#dlDateLabel').textContent = t(kind === 'court' ? 'dlDateCourt' : kind === 'other' ? 'dlDateOther' : 'dlDateFire');
  if (direct) { out.innerHTML = `<p>${esc(t('dlNoTerm'))}</p>`; return; }
  if (!v) { out.innerHTML = ''; return; }
  const [y, m, d] = v.split('-').map(Number);
  const end = addMonths(new Date(y, m - 1, d), { fire: 1, court: 2, other: 12 }[kind]);
  const now = new Date(); now.setHours(0, 0, 0, 0);
  const left = Math.round((end - now) / 864e5);
  const tail = left < 0 ? `${t('dlPast')} ${t(kind === 'fire' ? 'dlRestore' : 'dlLawyer')}` : `${t('dlLeft')}: ${left}. ${t('dlSafe')}`;
  const total = Math.max(1, Math.round((end - new Date(y, m - 1, d)) / 864e5));
  out.innerHTML = ring(Math.max(0, Math.min(1, left / total)), String(Math.max(0, left)), left < 0) + `<p class="calc-big${left < 0 ? ' late' : ''}">${esc(t('dlLast'))}: ${end.toLocaleDateString('ru-RU')}</p><p>${esc(tail)}</p>${kind === 'other' ? `<p>${esc(t('dlWage'))}</p>` : ''}`;
}
function calcAlimony() {
  const income = Number($('#alIncome').value), kids = Number($('#alKids').value);
  $('#alOut').innerHTML = income > 0 ? ring(1 / [0, 4, 3, 2][kids], ['', '¼', '⅓', '½'][kids]) + `<p class="calc-big">${money(income / [0, 4, 3, 2][kids])} ${esc(t('alMonth'))}</p><p>${esc(t('alShare' + kids))}. ${esc(t('alNote'))}</p>` : '';
}
function calcMrp() {
  const n = Number($('#mrpCount').value);
  $('#mrpOut').innerHTML = n > 0 ? `<p class="calc-big">${money(n * Number($('#mrpYear').value))}</p>` : '';
}
async function showArticle(law, art) {
  try {
    const j = await (await fetch(`/api/article?law=${law}_${lang === 'kz' ? 'kaz' : 'rus'}&n=${art}`)).json();
    if (!j.results.length) return;
    openNorms([{ ...j.results[0], n: 1, text: j.results.map(r => r.text).join('\n') }], null, true);
  } catch { /* офлайн */ }
}
async function runDraft() {
  const text = $('#drText').value.trim(), out = $('#drOut'), btn = $('#drGo');
  if (text.length < 20) { out.innerHTML = `<div class="err">${esc(t('oracleMin'))}</div>`; return; }
  btn.disabled = true;
  out.innerHTML = `<div class="result"><span class="dots"><i></i><i></i><i></i></span> <span class="muted">${esc(t('drWorking'))}</span></div>`;
  try {
    const j = await post('/api/draft', { situation: text, kind: $('#drKind').value, lang });
    out.innerHTML = `${maskedNote(j)}<div class="result"><p class="muted">${esc(t('drCheck'))}</p>${j.warning ? `<p class="err">${esc(j.warning)}</p>` : ''}<div class="md doc">${esc(j.draft)}</div>${sourcesHtml(j.sources)}
      <div class="acts"><button class="act" data-a="copy" type="button"><svg><use href="#i-copy"/></svg>${esc(t('copy'))}</button><button class="act" id="drSave" type="button"><svg><use href="#i-doc"/></svg>${esc(t('download'))}</button></div></div>`;
    $('.result', out)._src = j.sources;
    $('#drSave').onclick = () => {
      const html = `<html><head><meta charset="utf-8"></head><body style="font:14pt 'Times New Roman';white-space:pre-wrap">${esc(j.draft).replace(/\n/g, '<br>')}</body></html>`;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(['\ufeff', html], { type: 'application/msword' }));
      a.download = j.title + '.doc'; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    };
  } catch (e) { out.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  btn.disabled = false;
}

/* ---------- язык, тема, мобильное меню ---------- */
function applyLang() {
  document.documentElement.lang = lang === 'kz' ? 'kk' : 'ru';
  $$('[data-i18n]').forEach(n => { n.textContent = t(n.dataset.i18n); });
  $$('[data-i18n-ph]').forEach(n => { n.placeholder = t(n.dataset.i18nPh); });
  $$('.seg button').forEach(b => b.classList.toggle('on', b.dataset.lang === lang));
  setFile(docFile);
  calcDeadline(); calcAlimony(); calcMrp();
  store.set('aiteke_lang', lang);
}
function applyTheme(th) {
  document.documentElement.dataset.theme = th;
  store.set('aiteke_theme', th);
  Scene.redraw();
}
/* тема расходится кругом от кнопки */
function toggleTheme(e) {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return applyTheme(next);
  const r = e.currentTarget.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  const R = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  document.startViewTransition(() => applyTheme(next)).ready.then(() => document.documentElement.animate(
    { clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${R}px at ${x}px ${y}px)`] },
    { duration: 650, easing: 'cubic-bezier(.22,1,.36,1)', pseudoElement: '::view-transition-new(root)' }));
}
const openRail = () => { $('#rail').classList.add('open'); $('#scrim').classList.add('show'); };
const closeRail = () => { $('#rail').classList.remove('open'); $('#scrim').classList.remove('show'); };
function renderAll() { applyLang(); renderHistory(); renderChat(); }

/* ---------- голос ---------- */
function setupMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return;
  const btn = $('#micBtn'); btn.hidden = false;
  let rec = null;
  btn.onclick = () => {
    if (rec) { rec.stop(); return; }
    rec = new SR(); rec.lang = lang === 'kz' ? 'kk-KZ' : 'ru-RU'; rec.interimResults = true;
    const base = $('#chatInput').value;
    btn.classList.add('rec');
    rec.onresult = e => { $('#chatInput').value = (base + ' ' + [...e.results].map(r => r[0].transcript).join('')).trim(); autoGrow(); };
    rec.onend = rec.onerror = () => { btn.classList.remove('rec'); rec = null; };
    rec.start();
  };
}
function autoGrow() { const i = $('#chatInput'); i.style.height = 'auto'; i.style.height = Math.min(i.scrollHeight, 180) + 'px'; }

/* ---------- события ---------- */
document.addEventListener('click', e => {
  const sc = e.target.closest('.sc');
  if (sc) {
    const s = scenarios.find(x => x.id === sc.dataset.sc);
    if (!s) return;
    if (s.mode === 'oracle') { showTab('oracle'); $('#oracleInput').value = s.text[lang]; $('#oracleInput').focus(); }
    else sendChat(s.text[lang]);
    return;
  }
  const cite = e.target.closest('.cite, .chip');
  if (cite) {
    const holder = cite.closest('.msg, .result');
    if (holder && holder._src) { showNormsFor(holder, cite.dataset.n); }
    return;
  }
  const act = e.target.closest('.act');
  if (act) {
    const holder = act.closest('.msg, .result');
    const a = act.dataset.a;
    if (a === 'copy') {
      const txt = $('.md', holder).innerText;
      navigator.clipboard?.writeText(txt).then(() => { const old = act.lastChild.textContent; act.lastChild.textContent = t('copied'); setTimeout(() => { act.lastChild.textContent = old; }, 1400); });
    } else if (a === 'norms') showNormsFor(holder);
    else if (a === 'print') window.print();
    else if (a === 'retry') {
      const c = cur(); const last = c.messages.pop();
      const userMsg = c.messages[c.messages.length - 1];
      if (userMsg) { c.messages.pop(); sendChat(userMsg.content); } else { c.messages.push(last); }
    }
  }
});
$('#tabs').onclick = e => { const b = e.target.closest('button'); if (b) showTab(b.dataset.tab); };
$$('.seg button').forEach(b => b.onclick = () => { lang = b.dataset.lang; renderAll(); if ($('#pane-laws').classList.contains('on')) loadCatalog(); });
$('#themeBtn').onclick = toggleTheme;
$('#newChat').onclick = () => { const e = chats.find(c => !c.messages.length); if (e) activeId = e.id; else newChat(); save(); showTab('chat'); renderAll(); closeRail(); $('#chatInput').focus(); };
$('#clearAll').onclick = () => { if (confirm(t('confirmClear'))) { chats = []; activeId = null; ensureChat(); save(); renderAll(); } };
$('#menuBtn').onclick = openRail; $('#railClose').onclick = closeRail; $('#scrim').onclick = closeRail;
$('#normsClose').onclick = () => $('.shell').classList.remove('norms-open');
$('#chatForm').onsubmit = e => { e.preventDefault(); const i = $('#chatInput'); const v = i.value; i.value = ''; autoGrow(); sendChat(v); };
$('#chatInput').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); $('#chatForm').requestSubmit(); } });
$('#chatInput').addEventListener('input', autoGrow);
$('#oracleGo').onclick = () => runOracle();
$('#oracleInput').addEventListener('input', e => { $('#oracleCount').textContent = e.target.value.length + ' / 3500'; });
$('#docGo').onclick = runDoc;
$('#findForm').onsubmit = e => { e.preventDefault(); runFind($('#findInput').value); };
const drop = $('#drop'), fileIn = $('#docFile');
drop.onclick = e => { if (e.target !== fileIn) { e.preventDefault(); fileIn.click(); } };
drop.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileIn.click(); } };
fileIn.onchange = () => setFile(fileIn.files[0] || null);
['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove('over'); }));
drop.addEventListener('drop', e => { const f = e.dataTransfer.files[0]; if (f) setFile(f); });

$('#dlKind').onchange = $('#dlDate').oninput = calcDeadline;
$('#alIncome').oninput = $('#alKids').onchange = calcAlimony;
$('#mrpCount').oninput = $('#mrpYear').onchange = calcMrp;
$('#mrpYear').selectedIndex = new Date().getFullYear() >= 2027 ? 1 : 0;
$('#drGo').onclick = runDraft;
$$('.act[data-art]').forEach(b => b.addEventListener('click', e => { e.stopPropagation(); showArticle(b.dataset.law, b.dataset.art); }));

/* ---------- старт ---------- */
(async function init() {
  applyTheme(store.get('aiteke_theme', matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  chats = chats.filter(c => c && Array.isArray(c.messages));
  await loadScenarios();
  ensureChat(); renderAll(); setupMic();
  showTab(store.get('aiteke_tab', 'chat'));
  try {
    const h = await (await fetch('/api/health')).json();
    const b = $('#banner');
    const counts = () => { statText = lang === 'kz' ? `Базада ${h.laws} кодекс пен заң, ${h.fragments.toLocaleString('ru-RU')} үзінді` : `В базе ${h.laws} кодексов и законов, ${h.fragments.toLocaleString('ru-RU')} фрагментов`; const n = $('#helloStat'); if (n) n.textContent = statText; };
    if (h.laws) { counts(); $$('.seg button').forEach(x => x.addEventListener('click', counts)); }
    if (!h.laws) { b.className = 'banner warn'; b.textContent = t('emptyIndex'); b.hidden = false; }
    else if (!h.llm_configured) { b.className = 'banner warn'; b.textContent = t('noKey'); b.hidden = false; }
  } catch { /* офлайн */ }
})();
