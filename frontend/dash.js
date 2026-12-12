/* Главная: календарь, шкала дня, привычки, профиль.
   Календарь — /api/calendar, привычки — /api/habits, профиль — users-service. */
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const parseISO = k => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d); };
const MONTHS = ['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'];
const GEN = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
const WEEK = ['Пн','Вт','Ср','Чт','Пт','Сб','Вс'];
const CAL = '/api/calendar', HAB = '/api/habits';
const D = {view: new Date(), sel: iso(new Date()), ev: {}, byId: {}, hab: [], loaded: false, tok: 0, edit: null};

const plural = (n, a, b, c) => n % 100 > 10 && n % 100 < 15 ? c : n % 10 === 1 ? a : n % 10 > 1 && n % 10 < 5 ? b : c;
const toMin = t => +t.slice(0, 2) * 60 + +t.slice(3, 5), hhmm = t => t.slice(0, 5);
const dur = m => { const h = Math.floor(m / 60), r = m % 60; return (h ? h + ' ч' : '') + (h && r ? ' ' : '') + (r ? r + ' мин' : ''); };

/* ---------- уведомления и ошибки ---------- */
let toastTimer = null;
/** Короткое уведомление: `ok` исчезает быстро, ошибка висит дольше. */
function toast(msg, kind = 'err') {
  const t = $('#toast'); t.textContent = msg; t.className = kind; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.hidden = true, kind === 'ok' ? 2600 : 5500);
}
/** Показывает ошибку запроса; при 401 сообщает об истёкшей сессии и выходит из аккаунта. */
const derr = x => {
  if (x.status === 401) { toast('Сессия истекла. Войдите снова.'); setTimeout(logout, 1600); }
  else toast(x.message || 'Что-то пошло не так. Попробуйте ещё раз.');
};
/* двухшаговое подтверждение вместо confirm() */
/** Двухшаговое подтверждение вместо `confirm()`: первое нажатие меняет подпись, второе выполняет `run`. */
function confirmTap(b, run, label = 'Удалить?') {
  if (b.dataset.sure) { clearTimeout(b._t); delete b.dataset.sure; return run(); }
  b.dataset.sure = '1'; b.dataset.orig = b.textContent; b.textContent = label; b.classList.add('sure');
  b._t = setTimeout(() => { delete b.dataset.sure; b.textContent = b.dataset.orig; b.classList.remove('sure'); }, 3000);
}

/* ---------- каркас ---------- */
/** Рисует главную (плитки календаря, привычек, дня, развлечений, профиля, новостей) и запускает загрузку данных. */
function renderDash() {
  const p = S.profile, now = new Date();
  Object.assign(D, {view: new Date(), sel: iso(now), ev: {}, byId: {}, hab: [], loaded: false, edit: null});
  $('#home').innerHTML = `
  <header class="dh">
    <div><h2>Привет, ${esc(S.user || 'друг')}!</h2><p class="when">${now.toLocaleDateString('ru-RU', {weekday: 'long', day: 'numeric', month: 'long'})}</p></div>
    <div class="acts"><button class="btn ghost" id="edit">Настройки</button><button class="btn ghost" id="out">Выйти</button></div>
  </header>
  <div class="dg">
    <section class="t a-cal"><h3>Календарь</h3><div id="cal"></div></section>
    <section class="t a-hab"><div class="th"><h3>Привычки</h3><button type="button" class="mini" id="hall">Календарь привычек</button></div><div id="hab"></div></section>
    <section class="t a-day" id="evs"></section>
    <section class="t a-fun" id="fun"></section>
    <section class="t a-prof"><h3>Профиль</h3>${p ? `<div class="facts">
      <div class="tile"><span>Возраст</span><b>${years(p.age)}</b></div>
      <div class="tile"><span>Знак</span><b>${esc(p.zodiac_sign)}</b></div>
      <div class="tile"><span>Часовой пояс</span><b>${esc(p.timezone)}</b></div></div>
      ${p.goal ? `<p class="sub" style="margin:0 0 12px">Цель: ${esc(p.goal)}</p>` : ''}
      <div class="chips">${p.interests.map(i => `<span class="chip on">${esc(i)}</span>`).join('')}</div>` : '<p class="empty">Профиль пока пуст</p>'}</section>
    <section class="t a-news" id="news"></section>
  </div>`;
  $('#edit').onclick = openSettings; $('#out').onclick = logout;
  bindCal(); bindDay(); bindHab(); bindDialog();
  bindFun(); bindNews(); drawCal(); drawEvs(); drawHab(); loadMonth(); loadHab();
}

/* ---------- месяц ---------- */
const monthRange = () => { const y = D.view.getFullYear(), m = D.view.getMonth(); return [iso(new Date(y, m, 1)), iso(new Date(y, m + 1, 0))]; };
/** Загружает события выбранного месяца; устаревшие ответы (после смены месяца) отбрасывает. */
async function loadMonth() {
  const tok = ++D.tok, [s, e] = monthRange();
  try {
    const list = await api('GET', `/?start=${s}&end=${e}`, undefined, CAL);
    if (tok !== D.tok) return; // пришёл ответ на уже неактуальный месяц
    D.ev = {}; D.byId = {};
    list.forEach(x => { (D.ev[x.event_date] = D.ev[x.event_date] || []).push(x); D.byId[x.id] = x; });
    D.loaded = true; drawCal(); drawEvs();
  } catch (x) { if (tok === D.tok) { D.loaded = true; drawEvs(); derr(x); } }
}
function bindCal() {
  $('#cal').onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.n) {
      const v = D.view, t = new Date(), nv = new Date(v.getFullYear(), v.getMonth() + +b.dataset.n, 1);
      const same = nv.getMonth() === t.getMonth() && nv.getFullYear() === t.getFullYear();
      D.view = nv; D.sel = iso(same ? t : nv); D.ev = {}; D.byId = {}; D.loaded = false;
      drawCal(); drawEvs(); loadMonth();
    } else if (b.dataset.d) goDay(b.dataset.d);
  };
}
/** Рисует месячную сетку календаря с отметками дня, сегодняшнего дня и числом событий. */
function drawCal() {
  const v = D.view, y = v.getFullYear(), m = v.getMonth();
  const first = (new Date(y, m, 1).getDay() + 6) % 7, days = new Date(y, m + 1, 0).getDate(), today = iso(new Date());
  let cells = WEEK.map(d => `<i>${d}</i>`).join('') + '<span></span>'.repeat(first);
  for (let d = 1; d <= days; d++) {
    const k = iso(new Date(y, m, d)), n = (D.ev[k] || []).length;
    cells += `<button type="button" data-d="${k}" class="${k === today ? 'today ' : ''}${k === D.sel ? 'sel' : ''}" aria-label="${d} ${GEN[m]}${n ? ', ' + n + ' ' + plural(n, 'событие', 'события', 'событий') : ''}"${k === D.sel ? ' aria-current="date"' : ''}>${d}<span class="dots">${'<b></b>'.repeat(Math.min(n, 3))}</span></button>`;
  }
  $('#cal').innerHTML = `<div class="cal-h"><button type="button" data-n="-1" aria-label="Предыдущий месяц">‹</button><span>${MONTHS[m]} ${y}</span><button type="button" data-n="1" aria-label="Следующий месяц">›</button></div><div class="cal-g">${cells}</div>`;
}
/* перейти на день; если он в другом месяце — подгрузить месяц */
async function goDay(k, reload = false) {
  const t = parseISO(k), same = t.getFullYear() === D.view.getFullYear() && t.getMonth() === D.view.getMonth();
  D.sel = k;
  if (!same) { D.view = new Date(t.getFullYear(), t.getMonth(), 1); D.ev = {}; D.byId = {}; D.loaded = false; }
  drawCal(); drawEvs();
  if (!same || reload) await loadMonth();
}

/* ---------- день: горизонтальная шкала, ширина события = его длительность ---------- */
const MIN_PPH = 72, LANE_H = 46, RULER_H = 28, SNAP = 15; // px в часе (минимум), высота дорожки, высота линейки, шаг клика по шкале
const CH_TITLE = 7.4, CH_SMALL = 6.2; // оценка ширины символа для подписей

/** Раскладывает события дня по дорожкам шкалы: ширина полоски пропорциональна длительности, подписи не накладываются. */
function layoutDay(timed, from, pph) {
  const items = timed.map(e => {
    const a = toMin(e.start_time), b = e.end_time ? toMin(e.end_time) : null;
    const left = (a - from * 60) * pph / 60;
    const bar = b === null ? 14 : Math.max((b - a) * pph / 60, 4); // ширина строго пропорциональна длительности (минимум 4px, чтобы минутное событие было видно)
    const range = hhmm(e.start_time) + (b === null ? '' : '–' + hhmm(e.end_time)), sub = b === null ? range : range + ' · ' + dur(b - a);
    const inside = b !== null && bar >= e.title.length * CH_TITLE + 22; // название помещается внутри полоски
    const showSub = inside && bar >= sub.length * CH_SMALL + 22; // время и длительность — только если есть место
    const outW = inside ? 0 : Math.max(e.title.length * CH_TITLE, sub.length * CH_SMALL) + 12;
    return {e, a, b, left, bar, sub, inside, showSub, occ: left + bar + (inside ? 0 : outW + 6) + 6};
  }).sort((x, y) => x.a - y.a || x.occ - y.occ);
  const lanes = [];
  items.forEach(it => { let l = lanes.findIndex(end => end <= it.left); if (l < 0) l = lanes.length; lanes[l] = it.occ; it.lane = l; });
  return {items, laneCount: Math.max(lanes.length, 1)};
}
/** Сколько минут занято в дне: пересекающиеся события учитываются один раз. */
function busyMinutes(timed) { // занятое время без двойного учёта пересечений
  const iv = timed.filter(e => e.end_time).map(e => [toMin(e.start_time), toMin(e.end_time)]).sort((x, y) => x[0] - y[0]);
  let total = 0, cs = null, ce = null;
  iv.forEach(([a, b]) => { if (cs === null) { cs = a; ce = b; } else if (a <= ce) ce = Math.max(ce, b); else { total += ce - cs; cs = a; ce = b; } });
  return cs === null ? 0 : total + ce - cs;
}
/** Рисует выбранный день: сводку, события без времени и горизонтальную шкалу со временем и маркером «сейчас». */
function drawEvs() {
  const box = $('#evs'); if (!box) return;
  const list = D.ev[D.sel] || [], t = parseISO(D.sel), now = new Date(), isToday = D.sel === iso(now);
  const allDay = list.filter(e => !e.start_time), timed = list.filter(e => e.start_time);
  const nowMin = now.getHours() * 60 + now.getMinutes();

  const edge = [...timed.map(e => toMin(e.start_time)), ...timed.map(e => e.end_time ? toMin(e.end_time) : toMin(e.start_time))];
  let from = Math.min(8, ...edge.map(m => Math.floor(m / 60))), to = Math.max(20, ...edge.map(m => Math.ceil(m / 60)));
  if (isToday) { from = Math.min(from, Math.floor(nowMin / 60)); to = Math.max(to, Math.ceil(nowMin / 60)); }
  to = Math.min(to, 24); from = Math.max(0, Math.min(from, to - 1));
  const W = Math.max(box.clientWidth - 48, 0), hours = to - from, pph = Math.max(MIN_PPH, W / hours);
  const {items, laneCount} = layoutDay(timed, from, pph);
  const width = Math.max(hours * pph, ...items.map(i => i.occ + 8)), height = RULER_H + 10 + laneCount * LANE_H;

  const label = t.toLocaleDateString('ru-RU', {weekday: 'long', day: 'numeric', month: 'long', ...(t.getFullYear() !== now.getFullYear() ? {year: 'numeric'} : {})});
  const busy = busyMinutes(timed);
  const summary = !D.loaded ? 'Загружаю…' : list.length
    ? `${list.length} ${plural(list.length, 'событие', 'события', 'событий')}${busy ? ' · занято ' + dur(busy) : ''}`
    : 'Свободный день';
  const shift = n => iso(new Date(t.getFullYear(), t.getMonth(), t.getDate() + n));

  box.innerHTML = `
    <div class="dayh">
      <div class="dayt">
        <div class="daynav"><button type="button" class="mini" id="dprev" aria-label="Предыдущий день">‹</button><button type="button" class="mini" id="dnext" aria-label="Следующий день">›</button></div>
        <div><h3>${esc(label)}</h3><p class="sub">${summary}</p></div>
      </div>
      <div class="dayacts">${isToday ? '' : '<button type="button" class="mini" id="dtoday">Сегодня</button>'}<button type="button" class="btn sm" id="dnew">+ Событие</button></div>
    </div>
    ${allDay.length ? `<div class="allday"><span class="lbl">Без времени</span>${allDay.map(e => `<button type="button" class="ad" data-e="${e.id}" title="${esc(e.notes || e.title)}">${esc(e.title)}</button>`).join('')}</div>` : ''}
    <div class="tl" id="tl"><div class="tl-in" data-from="${from}" style="width:${width}px;height:${height}px;--pph:${pph}px">
      <div class="rl">${Array.from({length: hours}, (_, k) => `<span class="tk" style="left:${k * pph + 5}px">${String(from + k).padStart(2, '0')}:00</span>`).join('')}</div>
      ${isToday && nowMin >= from * 60 && nowMin <= to * 60 ? `<div class="now" style="left:${(nowMin - from * 60) * pph / 60}px"><i>${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}</i></div>` : ''}
      ${items.map(it => {
        const pt = it.b === null, top = RULER_H + 10 + it.lane * LANE_H + (pt ? 12 : 0);
        const text = `<b>${esc(it.e.title)}</b>${it.inside && !it.showSub ? '' : `<small>${it.sub}</small>`}`;
        return `<button type="button" class="ev c${it.e.id % 2}${pt ? ' pt' : ''}${!pt && it.bar < 14 ? ' thin' : ''}" data-e="${it.e.id}" style="left:${it.left}px;top:${top}px;width:${it.bar}px" title="${esc(it.e.title)}, ${it.sub}${it.e.notes ? '\n' + esc(it.e.notes) : ''}">${it.inside ? `<span class="in">${text}</span>` : `<span class="evl">${text}</span>`}</button>`;
      }).join('')}
      ${D.loaded && !list.length ? '<p class="tl-empty">В этот день пока ничего нет. Нажмите на шкалу, чтобы добавить событие.</p>' : ''}
    </div></div>`;

  const tl = $('#tl'), anchor = items.length ? Math.min(...items.map(i => i.left)) : isToday ? (nowMin - from * 60) * pph / 60 : 0;
  tl.scrollLeft = Math.max(0, anchor - 60);
  box._shift = shift;
  if ($('#hab')) drawHab();
  drawFun(); // подтянет установку и гороскоп, если день или знак сменились
}
let globalBound = false;
/** Навешивает обработчики плитки дня: навигация, создание события кликом по шкале, перерисовка при ресайзе и раз в минуту. */
function bindDay() {
  const box = $('#evs');
  box.onclick = e => {
    const t = e.target, shift = box._shift;
    const ev = t.closest('[data-e]'); if (ev) return openEv(D.byId[ev.dataset.e]);
    if (t.closest('#dprev')) return goDay(shift(-1));
    if (t.closest('#dnext')) return goDay(shift(1));
    if (t.closest('#dtoday')) return goDay(iso(new Date()));
    if (t.closest('#dnew')) return openEv(null);
    const inner = t.closest('.tl-in');
    if (inner) { // клик по пустому месту шкалы: создаём событие на это время
      const pph = parseFloat(inner.style.getPropertyValue('--pph')), from = +inner.dataset.from;
      const x = e.clientX - inner.getBoundingClientRect().left;
      const m = Math.min(23 * 60 + 45, Math.floor((from * 60 + x * 60 / pph) / SNAP) * SNAP);
      const hm = v => String(Math.floor(v / 60)).padStart(2, '0') + ':' + String(v % 60).padStart(2, '0');
      openEv(null, {start: hm(m), end: m + 60 < 1440 ? hm(m + 60) : ''});
    }
  };
  if (globalBound) return; globalBound = true; // глобальные слушатели ставим один раз, даже если главная рисуется повторно
  let rt = null;
  addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (!$('#home').hidden && $('#evs')) drawEvs(); }, 150); });
  setInterval(() => { if (!$('#home').hidden && D.sel === iso(new Date()) && !$('#evd').open) drawEvs(); }, 60000);
}

/* ---------- окно события: создание, правка, удаление ---------- */
/** Проверяет интервал времени в форме события теми же правилами, что на сервере; возвращает `[поле, сообщение]` или `null`. */
function timeIssue(E) { // проверка интервала — те же правила, что на сервере
  const a = E.start.value, b = E.end.value;
  if (b && !a) return ['start', 'Укажите время начала: без него конец не имеет смысла'];
  if (a && b && b <= a) return ['end', b === a ? 'Начало и конец совпадают. Конец должен быть позже начала' : 'Конец раньше начала. Событие должно укладываться в один день'];
  return null;
}
/** Живая подсказка в форме события: длительность, предпросмотр на шкале или ошибка интервала. */
function liveCheck() {
  const E = $('#evf').elements, is = timeIssue(E), a = E.start.value, b = E.end.value, out = $('#dur');
  ['start', 'end'].forEach(n => E[n].classList.toggle('bad', !!is && is[0] === n));
  out.classList.toggle('badbox', !!is);
  if (is) out.innerHTML = `<p>${is[1]}</p>`;
  else if (a && b) { const x = toMin(a), y = toMin(b); out.innerHTML = `<p>Длительность: <b>${dur(y - x)}</b></p><div class="pv"><i style="left:${x / 14.4}%;width:${Math.max((y - x) / 14.4, .6)}%"></i></div>`; }
  else if (a) out.innerHTML = '<p>Без конца: на шкале событие отметится точкой</p>';
  else out.innerHTML = '<p>Без времени: событие на весь день</p>';
}
/** Открывает окно события: создание (с подставленным временем) или правка существующего. */
function openEv(ev, pre = {}) {
  const f = $('#evf'), E = f.elements; D.edit = ev || null;
  $('#evh').textContent = ev ? 'Редактирование' : 'Новое событие';
  E.ttl.value = ev ? ev.title : ''; E.date.value = ev ? ev.event_date : D.sel;
  E.start.value = ev && ev.start_time ? hhmm(ev.start_time) : pre.start || '';
  E.end.value = ev && ev.end_time ? hhmm(ev.end_time) : pre.end || '';
  E.notes.value = ev ? ev.notes || '' : '';
  err($('.alert', f)); const del = $('#evdel'); del.hidden = !ev; clearTimeout(del._t); delete del.dataset.sure; del.textContent = 'Удалить'; del.classList.remove('sure');
  liveCheck(); $('#evd').showModal(); E.ttl.focus();
}
let dlgBound = false;
/** Один раз навешивает обработчики окна события: сохранение (PATCH шлёт только изменённое), удаление, отмена. */
function bindDialog() {
  if (dlgBound) return; dlgBound = true;
  const dlg = $('#evd'), f = $('#evf');
  dlg.onclick = e => { if (e.target === dlg) dlg.close(); };
  $('#evcancel').onclick = () => dlg.close();
  f.oninput = () => { liveCheck(); err($('.alert', f)); };
  $$('.clr', f).forEach(b => b.onclick = () => { f.elements[b.dataset.f].value = ''; liveCheck(); });
  $('#evdel').onclick = e => confirmTap(e.currentTarget, async () => {
    try { await api('DELETE', '/' + D.edit.id, undefined, CAL); dlg.close(); toast('Событие удалено', 'ok'); await loadMonth(); }
    catch (x) { if (x.status === 401) { dlg.close(); derr(x); } else err($('.alert', f), x.message); }
  }, 'Точно удалить?');
  f.onsubmit = e => {
    e.preventDefault();
    const E = f.elements, box = $('.alert', f), t = E.ttl.value.trim(), d = E.date.value, a = E.start.value, b = E.end.value, n = E.notes.value.trim();
    const bad = (m, fld) => { err(box, m); E[fld].focus(); };
    if (!t) return bad('Введите название события', 'ttl');
    if (!d) return bad('Укажите дату', 'date');
    if (d < '2000-01-01' || d > '2100-12-31') return bad('Год должен быть от 2000 до 2100', 'date');
    const is = timeIssue(E); if (is) return bad(is[1], is[0]);
    err(box);
    const body = {title: t, event_date: d, start_time: a || null, end_time: b || null, notes: n || null}, o = D.edit;
    busy($('#evsave'), async () => {
      try {
        if (o) { // PATCH: отправляем только изменённое
          const cur = {title: o.title, event_date: o.event_date, start_time: o.start_time ? hhmm(o.start_time) : null, end_time: o.end_time ? hhmm(o.end_time) : null, notes: o.notes || null}, ch = {};
          for (const k in body) if (body[k] !== cur[k]) ch[k] = body[k];
          if (!Object.keys(ch).length) return dlg.close();
          await api('PATCH', '/' + o.id, ch, CAL);
        } else await api('POST', '/', body, CAL);
        dlg.close(); toast(o ? 'Событие сохранено' : 'Событие добавлено', 'ok'); await goDay(d, true);
      } catch (x) { if (x.status === 401) { dlg.close(); derr(x); } else err(box, x.message); } // ошибки сервера (в т.ч. «конец раньше начала») показываем прямо в окне
    });
  };
}

/* ---------- привычки: неделя отметок, серия считается на сервере ---------- */
/** Загружает привычки пользователя с серией и датами выполнения. */
async function loadHab() { try { D.hab = await api('GET', '/', undefined, HAB); drawHab(); } catch (x) { derr(x); } }
/** Рисует привычки: неделя отметок, оканчивающаяся выбранным днём; будущие дни отметить нельзя. */
function drawHab() {
  const base = parseISO(D.sel), td = iso(new Date()), days = Array.from({length: 7}, (_, i) => iso(new Date(base.getFullYear(), base.getMonth(), base.getDate() - 6 + i))), t = D.sel;
  const fut = D.sel > td, selLbl = base.toLocaleDateString('ru-RU', {day: 'numeric', month: 'long', weekday: 'long'});
  $('#hab').innerHTML = `<p class="habday">Отметки за <b>${selLbl}</b>${fut ? '<small>Будущий день: отметить можно только сегодняшний и прошедшие дни</small>' : ''}</p>` + (D.hab.length ? D.hab.map(h => `<div class="hrow">
      <div class="hmeta"><button type="button" class="hname" data-o="${h.id}" title="Открыть календарь привычки">${esc(h.name)}</button><small class="streak">${h.streak ? 'серия: ' + h.streak + ' ' + plural(h.streak, 'день', 'дня', 'дней') : 'серии пока нет'}</small></div>
      <div class="hdots">${days.map(k => { const on = h.done_dates.includes(k), dt = parseISO(k);
        return `<button type="button" class="hd${on ? ' on' : ''}${k === t ? ' td' : ''}"${k > td ? ' disabled' : ''} data-h="${h.id}" data-d="${k}" aria-pressed="${on}" title="${dt.toLocaleDateString('ru-RU', {weekday: 'short', day: 'numeric', month: 'short'})}" aria-label="${esc(h.name)}, ${dt.getDate()} ${GEN[dt.getMonth()]}">${dt.getDate()}</button>`; }).join('')}</div>
      <button type="button" class="x" data-x="${h.id}" aria-label="Удалить привычку ${esc(h.name)}">×</button></div>`).join('') : '<p class="empty">Добавь первую привычку и отмечай дни.</p>')
    + `<div class="add"><input id="hin" maxlength="60" placeholder="Например, выпить воды" aria-label="Название привычки"><button type="button" class="mini" id="hadd">Добавить</button></div>`;
}
/** Обработчики плитки привычек: добавить, отметить или снять день, удалить, открыть календарь привычки. */
function bindHab() {
  const box = $('#hab');
  $('#hall').onclick = () => openHC('all');
  const add = async () => {
    const inp = $('#hin'), n = inp.value.trim(); if (!n) return;
    if (D.hab.some(h => h.name === n)) return toast('Такая привычка уже есть');
    try { D.hab.push(await api('POST', '/', {name: n}, HAB)); drawHab(); $('#hin').focus(); } catch (x) { derr(x); }
  };
  box.onclick = async e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.id === 'hadd') return add();
    if (b.dataset.o) return openHC(+b.dataset.o);
    if (b.dataset.h) {
      const on = b.getAttribute('aria-pressed') === 'true'; b.disabled = true;
      try { const h = await api(on ? 'DELETE' : 'PUT', `/${b.dataset.h}/days/${b.dataset.d}`, undefined, HAB); D.hab = D.hab.map(o => o.id === h.id ? h : o); drawHab(); }
      catch (x) { derr(x); loadHab(); }
    } else if (b.dataset.x) confirmTap(b, async () => {
      try { await api('DELETE', '/' + b.dataset.x, undefined, HAB); D.hab = D.hab.filter(o => o.id !== +b.dataset.x); drawHab(); } catch (x) { derr(x); }
    }, 'Удалить?');
  };
  box.onkeydown = e => { if (e.key === 'Enter' && e.target.id === 'hin') { e.preventDefault(); $('#hadd').click(); } };
}

/* ---------- календарь привычек: одна привычка или все по отдельности ---------- */
const HCOL = ['#3b8bf0', '#ef5a9e', '#2fbf8f', '#f5a524', '#8b6cf0', '#14b8c4', '#e5584f', '#7a8aa0'];
const HIST = 400; // столько дней истории хранит и принимает сервис привычек
const H = {mode: 'all', view: new Date(), day: null, busy: false};
const hcol = h => HCOL[D.hab.findIndex(o => o.id === h.id) % HCOL.length];

/** Открывает календарь привычек в режиме одной привычки или всех сразу. */
function openHC(mode) {
  bindHC(); H.mode = mode; H.view = new Date(); H.day = null;
  err($('#hcerr')); drawHC(); $('#hcd').showModal();
}
function bindHC() {
  if (H.bound) return; H.bound = true;
  const dlg = $('#hcd');
  dlg.onclick = e => { if (e.target === dlg) dlg.close(); };
  $('#hcclose').onclick = () => dlg.close();
  $('#hcb').onclick = e => {
    const b = e.target.closest('button'); if (!b || b.disabled) return;
    err($('#hcerr'));
    if (b.dataset.m) { H.mode = b.dataset.m === 'all' ? 'all' : +b.dataset.m; H.day = null; return drawHC(); }
    if (b.dataset.n) { const v = H.view; H.view = new Date(v.getFullYear(), v.getMonth() + +b.dataset.n, 1); H.day = null; return drawHC(); }
    if (b.dataset.k) return markDay(+b.dataset.k, H.day); // список привычек выбранного дня
    if (b.dataset.d) { if (H.mode === 'all') { H.day = b.dataset.d; return drawHC(); } return markDay(H.mode, b.dataset.d); }
  };
}
/** Ставит или снимает отметку привычки на день и обновляет плитку и календарь привычек. */
async function markDay(id, day) {
  const h = D.hab.find(o => o.id === id); if (!h || !day || H.busy) return;
  const on = h.done_dates.includes(day); H.busy = true;
  try {
    const r = await api(on ? 'DELETE' : 'PUT', `/${id}/days/${day}`, undefined, HAB);
    D.hab = D.hab.map(o => o.id === r.id ? r : o); drawHab(); H.busy = false; drawHC();
  } catch (x) {
    H.busy = false;
    if (x.status === 401) { $('#hcd').close(); derr(x); } else err($('#hcerr'), x.message); // тост перекрыт модальным окном, поэтому ошибка внутри окна
  }
}
/** Рисует календарь привычек: месяц, цвета привычек, статистику месяца и список выбранного дня. */
function drawHC() {
  const hs = D.hab, box = $('#hcb'); if (!box) return;
  if (H.mode !== 'all' && !hs.some(h => h.id === H.mode)) H.mode = 'all';
  const cur = H.mode === 'all' ? null : hs.find(h => h.id === H.mode);
  const v = H.view, y = v.getFullYear(), m = v.getMonth(), first = (new Date(y, m, 1).getDay() + 6) % 7, n = new Date(y, m + 1, 0).getDate();
  const t = new Date(), today = iso(t), oldest = iso(new Date(t.getFullYear(), t.getMonth(), t.getDate() - HIST));
  const inMonth = h => h.done_dates.filter(d => d.startsWith(`${y}-${String(m + 1).padStart(2, '0')}`)).length;

  if (!hs.length) { box.innerHTML = '<p class="empty">Привычек пока нет. Добавьте первую на главной.</p>'; return; }
  const chips = `<div class="hchips"><button type="button" class="hchip${cur ? '' : ' on'}" data-m="all">Все привычки</button>${hs.map(h =>
    `<button type="button" class="hchip${cur && cur.id === h.id ? ' on' : ''}" data-m="${h.id}"><i class="sw" style="background:${hcol(h)}"></i>${esc(h.name)}</button>`).join('')}</div>`;

  let cells = WEEK.map(d => `<i>${d}</i>`).join('') + '<span></span>'.repeat(first);
  for (let d = 1; d <= n; d++) {
    const k = iso(new Date(y, m, d)), off = k > today || k < oldest, cls = ['dc'];
    if (k === today) cls.push('today');
    if (cur) {
      const on = cur.done_dates.includes(k); if (on) cls.push('on');
      cells += `<button type="button" class="${cls.join(' ')}" data-d="${k}"${off ? ' disabled' : ''} aria-pressed="${on}" aria-label="${d} ${GEN[m]}${on ? ', выполнено' : ''}">${d}</button>`;
    } else {
      if (k === H.day) cls.push('sel');
      const dots = hs.filter(h => h.done_dates.includes(k)).map(h => `<b style="background:${hcol(h)}"></b>`).join('');
      cells += `<button type="button" class="${cls.join(' ')}" data-d="${k}"${off ? ' disabled' : ''} aria-label="${d} ${GEN[m]}">${d}<span class="dd">${dots}</span></button>`;
    }
  }
  let foot;
  if (cur) {
    foot = `<p class="hstat"><b>${inMonth(cur)}</b> из ${n} дн. в этом месяце · серия: <b>${cur.streak}</b></p><p class="hint">Нажмите на день, чтобы отметить его или снять отметку.</p>`;
  } else {
    const dayBox = H.day ? `<div class="hday"><h4>${parseISO(H.day).toLocaleDateString('ru-RU', {day: 'numeric', month: 'long', weekday: 'long'})}</h4>
      ${hs.map(h => { const on = h.done_dates.includes(H.day); return `<button type="button" class="hk${on ? ' on' : ''}" data-k="${h.id}" aria-pressed="${on}"><i class="sw" style="background:${hcol(h)}"></i><span>${esc(h.name)}</span><em>${on ? 'выполнено' : 'не отмечено'}</em></button>`; }).join('')}</div>`
      : '<p class="hint">Выберите день, чтобы отметить или снять отметки по каждой привычке.</p>';
    foot = `${dayBox}<div class="hleg">${hs.map(h => `<button type="button" class="hl" data-m="${h.id}"><i class="sw" style="background:${hcol(h)}"></i><span>${esc(h.name)}</span><em>${inMonth(h)} из ${n} дн.</em></button>`).join('')}</div>`;
  }
  box.innerHTML = `${chips}
    <div class="cal-h"><button type="button" data-n="-1" aria-label="Предыдущий месяц">‹</button><span>${MONTHS[m]} ${y}</span><button type="button" data-n="1" aria-label="Следующий месяц">›</button></div>
    <div class="hc-g">${cells}</div>${foot}`;
}
