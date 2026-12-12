/* Развлечения: установка и гороскоп на выбранный день, карта Таро, кубик. Всё — через /api/fun (fun-service). */
const FUN = '/api/fun';
const LS = k => `dp.${S.id}.${k}`, lsGet = k => { try { return JSON.parse(localStorage.getItem(LS(k))); } catch { return null; } }, lsSet = (k, v) => { try { localStorage.setItem(LS(k), JSON.stringify(v)); } catch {} };
const F = {key: '', tok: 0, tkey: '', ttok: 0, day: null, tarot: null, dice: null, sides: 6, count: 1, busy: false};

/** Рисует плитку развлечений (пометка «для развлечения», правила повторного результата) и навешивает кнопки. */
function bindFun() {
  const box = $('#fun'); if (!box) return;
  F.key = ''; F.tkey = ''; F.day = null; F.tarot = null; F.dice = lsGet('dice'); // главная перерисована заново: сбрасываем состояние
  box.innerHTML = `<div class="fun-top"><h3>Для настроения</h3><span class="fun-badge">Для развлечения: не прогноз и не совет</span></div>
    <div class="fun-g">
      <div class="fun-b" id="fday" aria-live="polite"></div>
      <div class="fun-b"><h4>Карта Таро</h4><div id="ftarot"></div><button type="button" class="mini" id="fdraw">Вытянуть карту</button><p class="rule">Правило: одна карта на каждый день, она хранится на сервере и одинакова на всех твоих устройствах. Повторное нажатие покажет ту же карту, новую можно вытянуть на другой день.</p></div>
      <div class="fun-b"><h4>Кубик</h4>
        <div class="fun-row">
          <label class="sr" for="fsides" style="position:absolute;left:-9999px">Грани</label>
          <select id="fsides">${[4, 6, 8, 10, 12, 20].map(n => `<option value="${n}"${n === F.sides ? ' selected' : ''}>d${n}</option>`).join('')}</select>
          <label class="sr" for="fcount" style="position:absolute;left:-9999px">Количество</label>
          <select id="fcount">${[1, 2, 3, 4, 5, 6].map(n => `<option value="${n}">${n} ${plural(n, 'кубик', 'кубика', 'кубиков')}</option>`).join('')}</select>
        </div>
        <div id="fdice"></div><button type="button" class="mini" id="froll">Бросить</button><p class="rule">Правило: бросать можно сколько угодно, каждый бросок независим. Последний результат сохраняется.</p></div>
    </div>`;
  $('#fdraw').onclick = drawTarotCard;
  $('#froll').onclick = rollDice;
  $('#fsides').onchange = e => F.sides = +e.target.value;
  $('#fcount').onchange = e => F.count = +e.target.value;
  paintTarot(); paintDice();
}

/* установка и гороскоп: запрашиваем только когда сменился день или знак */
/** Загружает установку и гороскоп только если сменился день или знак; устаревшие ответы отбрасывает. */
async function drawFun() {
  const box = $('#fday'); if (!box) return;
  loadTarot();
  const sign = S.profile && S.profile.zodiac_sign, key = D.sel + '|' + sign;
  if (!sign) { box.innerHTML = '<h4>Установка и гороскоп</h4><p class="empty">Укажи дату рождения в настройках, и появится гороскоп для твоего знака.</p>'; F.key = ''; return; }
  if (key === F.key) return;
  F.key = key; const tok = ++F.tok;
  if (!F.day) box.innerHTML = '<h4>Установка и гороскоп</h4><p class="sub">Загружаю…</p>';
  try {
    const d = await api('GET', `/day?date=${encodeURIComponent(D.sel)}&sign=${encodeURIComponent(sign)}`, undefined, FUN);
    if (tok !== F.tok) return; // пришёл ответ на уже неактуальный день
    F.day = d; paintDay();
  } catch (x) {
    if (tok !== F.tok) return;
    F.key = ''; // чтобы следующая перерисовка попробовала снова
    box.innerHTML = '<h4>Установка и гороскоп</h4><p class="empty">Не получилось загрузить. Попробуй обновить страницу позже.</p>';
    if (x.status === 401) derr(x);
  }
}
/** Показывает установку дня и гороскоп знака. */
function paintDay() {
  const d = F.day, t = parseISO(d.date);
  $('#fday').innerHTML = `<h4>Установка на ${t.getDate()} ${GEN[t.getMonth()]}</h4>
    <p class="fun-int">${esc(d.intention)}</p>
    <h4>Гороскоп: ${esc(d.sign)}</h4>
    <p>${esc(d.horoscope.text)}</p>
    <div class="fun-meta"><span>Настроение: ${esc(d.horoscope.mood)}</span><span>Число: ${d.horoscope.lucky_number}</span><span>Цвет: ${esc(d.horoscope.lucky_color)}</span></div>`;
}

/* Таро */
/** Подгружает с сервера карту выбранного дня (если её уже тянули); тот же день повторно не запрашивает. */
async function loadTarot() {
  if (F.tkey === D.sel) return paintTarot();
  F.tkey = D.sel; F.tarot = null; paintTarot(); const tok = ++F.ttok;
  try {
    const r = await api('GET', `/tarot?date=${encodeURIComponent(D.sel)}`, undefined, FUN);
    if (tok !== F.ttok) return; // пришёл ответ на уже неактуальный день
    F.tarot = r.card; paintTarot();
  } catch (x) { if (tok !== F.ttok) return; F.tkey = ''; if (x.status === 401) derr(x); }
}
/** Тянет карту Таро: одна на день, повторное нажатие показывает ту же карту. Результат хранится на сервере. */
async function drawTarotCard() {
  if (F.tarot) return toast('На этот день карта уже вытянута. Выбери другой день', 'ok');
  if (F.busy) return; F.busy = true; const b = $('#fdraw'); b.disabled = true; const day = D.sel;
  try {
    const r = await api('POST', '/tarot', {date: day}, FUN);
    if (day === D.sel) { F.tarot = r.card; paintTarot(); }
    if (r.already_drawn) toast('На этот день карта уже была вытянута: показываем её', 'ok');
  } catch (x) { derr(x); } finally { F.busy = false; b.disabled = false; }
}
/** Показывает вытянутую карту выбранного дня или приглашение вытянуть. */
function paintTarot() {
  const c = F.tarot, box = $('#ftarot'); if (!box) return;
  box.innerHTML = c
    ? `<div class="fun-card${c.reversed ? ' rev' : ''}"><span class="fun-no">${c.number}</span><span class="fun-name">${esc(c.name)}</span><small>${c.reversed ? 'перевёрнутая' : 'прямая'}</small></div><p>${esc(c.meaning)}</p>`
    : '<p class="sub">Сосредоточься на вопросе и вытяни карту.</p>';
}

/* кубик */
/** Бросает кубики: можно сколько угодно, каждый бросок независим, последний результат запоминается. */
async function rollDice() {
  if (F.busy) return; F.busy = true; const b = $('#froll'); b.disabled = true;
  try { F.dice = await api('POST', '/dice', {sides: F.sides, count: F.count}, FUN); lsSet('dice', F.dice); paintDice(true); }
  catch (x) { derr(x); } finally { F.busy = false; b.disabled = false; }
}
/** Показывает последний бросок и сумму (с анимацией сразу после броска). */
function paintDice(anim) {
  const r = F.dice, box = $('#fdice'); if (!box) return;
  box.innerHTML = r
    ? `<div class="fun-dice">${r.rolls.map(v => `<span class="fun-die${anim ? ' roll' : ''}">${v}</span>`).join('')}</div>${r.rolls.length > 1 ? `<p>Сумма: <b>${r.total}</b></p>` : ''}`
    : '<p class="sub">Выбери кубик и брось.</p>';
}
