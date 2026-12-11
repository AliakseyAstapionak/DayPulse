/* Развлечения: установка и гороскоп на выбранный день, карта Таро, кубик. Всё — через /api/fun (fun-service). */
const FUN = '/api/fun';
const LS = k => `dp.${S.id}.${k}`, lsGet = k => { try { return JSON.parse(localStorage.getItem(LS(k))); } catch { return null; } }, lsSet = (k, v) => { try { localStorage.setItem(LS(k), JSON.stringify(v)); } catch {} };
const F = {key: '', tok: 0, day: null, tarot: null, dice: null, sides: 6, count: 1, busy: false};

function bindFun() {
  const box = $('#fun'); if (!box) return;
  F.key = ''; F.day = null; F.tarot = null; F.dice = lsGet('dice'); // главная перерисована заново: сбрасываем состояние
  box.innerHTML = `<div class="fun-top"><h3>Для настроения</h3><span class="fun-badge">Для развлечения: не прогноз и не совет</span></div>
    <div class="fun-g">
      <div class="fun-b" id="fday" aria-live="polite"></div>
      <div class="fun-b"><h4>Карта Таро</h4><div id="ftarot"></div><button type="button" class="mini" id="fdraw">Вытянуть карту</button><p class="rule">Правило: одна карта на день. Повторное нажатие покажет ту же карту, новая будет на другой день.</p></div>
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
async function drawFun() {
  const box = $('#fday'); if (!box) return;
  F.tarot = lsGet('tarot.' + D.sel); paintTarot();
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
function paintDay() {
  const d = F.day, t = parseISO(d.date);
  $('#fday').innerHTML = `<h4>Установка на ${t.getDate()} ${GEN[t.getMonth()]}</h4>
    <p class="fun-int">${esc(d.intention)}</p>
    <h4>Гороскоп: ${esc(d.sign)}</h4>
    <p>${esc(d.horoscope.text)}</p>
    <div class="fun-meta"><span>Настроение: ${esc(d.horoscope.mood)}</span><span>Число: ${d.horoscope.lucky_number}</span><span>Цвет: ${esc(d.horoscope.lucky_color)}</span></div>`;
}

/* Таро */
async function drawTarotCard() {
  if (F.tarot) return toast('На этот день карта уже вытянута. Выбери другой день', 'ok');
  if (F.busy) return; F.busy = true; const b = $('#fdraw'); b.disabled = true;
  try { F.tarot = await api('POST', '/tarot', undefined, FUN); lsSet('tarot.' + D.sel, F.tarot); paintTarot(); }
  catch (x) { derr(x); } finally { F.busy = false; b.disabled = false; }
}
function paintTarot() {
  const c = F.tarot, box = $('#ftarot'); if (!box) return;
  box.innerHTML = c
    ? `<div class="fun-card${c.reversed ? ' rev' : ''}"><span class="fun-no">${c.number}</span><span class="fun-name">${esc(c.name)}</span><small>${c.reversed ? 'перевёрнутая' : 'прямая'}</small></div><p>${esc(c.meaning)}</p>`
    : '<p class="sub">Сосредоточься на вопросе и вытяни карту.</p>';
}

/* кубик */
async function rollDice() {
  if (F.busy) return; F.busy = true; const b = $('#froll'); b.disabled = true;
  try { F.dice = await api('POST', '/dice', {sides: F.sides, count: F.count}, FUN); lsSet('dice', F.dice); paintDice(true); }
  catch (x) { derr(x); } finally { F.busy = false; b.disabled = false; }
}
function paintDice(anim) {
  const r = F.dice, box = $('#fdice'); if (!box) return;
  box.innerHTML = r
    ? `<div class="fun-dice">${r.rolls.map(v => `<span class="fun-die${anim ? ' roll' : ''}">${v}</span>`).join('')}</div>${r.rolls.length > 1 ? `<p>Сумма: <b>${r.total}</b></p>` : ''}`
    : '<p class="sub">Выбери кубик и брось.</p>';
}
