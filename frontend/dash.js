/* Главная: плитки. Календарь и привычки пока хранятся в браузере (localStorage),
   пока нет отдельных сервисов на бэкенде. */
const Store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(`dp:${S.id}:${k}`)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(`dp:${S.id}:${k}`, JSON.stringify(v)); } catch {} }
};
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const MONTHS = ['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'];
const GEN = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
const D = {view: new Date(), sel: iso(new Date())};

function renderDash() {
  const p = S.profile;
  $('#home').innerHTML = `
  <div class="dh"><h2>Привет, ${esc(S.user || 'друг')}!</h2>
    <div class="acts"><button class="btn ghost" id="edit">Настройки</button><button class="btn ghost" id="out">Выйти</button></div></div>
  <div class="dg">
    <div class="t"><h3>Профиль</h3>${p ? `<div class="facts">
      <div class="tile"><span>Возраст</span><b>${years(p.age)}</b></div>
      <div class="tile"><span>Знак</span><b>${esc(p.zodiac_sign)}</b></div>
      <div class="tile"><span>Часовой пояс</span><b>${esc(p.timezone)}</b></div></div>
      ${p.goal ? `<p class="sub" style="margin:0 0 12px">Цель: ${esc(p.goal)}</p>` : ''}
      <div class="chips">${p.interests.map(i => `<span class="chip on">${esc(i)}</span>`).join('')}</div>` : '<p class="empty">Профиль пока пуст</p>'}</div>
    <div class="t"><h3>Привычки</h3><div id="hab"></div></div>
    <div class="t"><h3>Календарь</h3><div id="cal"></div></div>
    <div class="t"><h3>События</h3><div id="evs"></div></div>
    <div class="t"><h3>Развлечения</h3><div class="fun" id="fun"></div></div>
    <div class="t"><h3>Новости</h3>
      <p class="empty">Лента новостей появится, когда будет подключён сервис новостей. Она подстроится под твои интересы${p && p.interests.length ? ': ' + esc(p.interests.slice(0, 5).join(', ')) : ''}.</p></div>
  </div>`;
  $('#edit').onclick = openSettings; $('#out').onclick = logout;
  drawCal(); drawEvs(); drawHab(); drawFun();
}

/* календарь */
function drawCal() {
  const v = D.view, y = v.getFullYear(), m = v.getMonth(), ev = Store.get('ev', {});
  const first = (new Date(y, m, 1).getDay() + 6) % 7, days = new Date(y, m + 1, 0).getDate(), today = iso(new Date());
  let cells = ['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(d => `<i>${d}</i>`).join('') + '<span></span>'.repeat(first);
  for (let d = 1; d <= days; d++) { const k = iso(new Date(y, m, d));
    cells += `<button data-d="${k}" class="${k === today ? 'today ' : ''}${k === D.sel ? 'sel ' : ''}${(ev[k] || []).length ? 'has' : ''}">${d}</button>`; }
  $('#cal').innerHTML = `<div class="cal-h"><button data-n="-1">‹</button><span>${MONTHS[m]} ${y}</span><button data-n="1">›</button></div><div class="cal-g">${cells}</div>`;
  $('#cal').onclick = e => { const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.n) { D.view = new Date(y, m + +b.dataset.n, 1); drawCal(); }
    else if (b.dataset.d) { D.sel = b.dataset.d; drawCal(); drawEvs(); } };
}
function drawEvs() {
  const ev = Store.get('ev', {}), list = ev[D.sel] || [], [y, m, d] = D.sel.split('-');
  $('#evs').innerHTML = `<p class="sub" style="margin-bottom:8px">${+d} ${GEN[m - 1]} ${y}</p>
    ${list.length ? list.map((t, i) => `<div class="li"><span>${esc(t)}</span><button class="x" data-i="${i}" aria-label="Удалить">×</button></div>`).join('') : '<p class="empty">Событий нет</p>'}
    <div class="add"><input id="evin" maxlength="100" placeholder="Новое событие"><button class="mini" id="evadd">Добавить</button></div>`;
  const add = () => { const t = $('#evin').value.trim(); if (!t) return; (ev[D.sel] = ev[D.sel] || []).push(t); Store.set('ev', ev); drawEvs(); drawCal(); };
  $('#evadd').onclick = add; $('#evin').onkeydown = e => { if (e.key === 'Enter') add(); };
  $('#evs').onclick = e => { const i = e.target.dataset.i; if (i === undefined) return;
    ev[D.sel].splice(+i, 1); if (!ev[D.sel].length) delete ev[D.sel]; Store.set('ev', ev); drawEvs(); drawCal(); };
}

/* привычки: храним даты отметок, серия считается подряд идущими днями */
function streak(done) { const s = new Set(done), d = new Date(); if (!s.has(iso(d))) d.setDate(d.getDate() - 1);
  let n = 0; while (s.has(iso(d))) { n++; d.setDate(d.getDate() - 1); } return n; }
function drawHab() {
  const hs = Store.get('hab', []), t = iso(new Date());
  $('#hab').innerHTML = (hs.length ? hs.map((h, i) => `<div class="li"><input type="checkbox" class="hb" data-c="${i}" ${h.done.includes(t) ? 'checked' : ''}>
      <span>${esc(h.name)}</span><small class="streak">${streak(h.done)} дн.</small><button class="x" data-x="${i}" aria-label="Удалить">×</button></div>`).join('') : '<p class="empty">Добавь первую привычку</p>')
    + `<div class="add"><input id="hin" maxlength="60" placeholder="Например, выпить воды"><button class="mini" id="hadd">Добавить</button></div>`;
  const add = () => { const n = $('#hin').value.trim(); if (!n || hs.length >= 20) return; hs.push({name: n, done: []}); Store.set('hab', hs); drawHab(); };
  $('#hadd').onclick = add; $('#hin').onkeydown = e => { if (e.key === 'Enter') add(); };
  $('#hab').onclick = e => { const c = e.target.dataset.c, x = e.target.dataset.x;
    if (c !== undefined) { const h = hs[+c]; h.done = e.target.checked ? [...new Set([...h.done, t])] : h.done.filter(d => d !== t); Store.set('hab', hs); drawHab(); }
    else if (x !== undefined) { hs.splice(+x, 1); Store.set('hab', hs); drawHab(); } };
}

/* развлечения: кубик, Таро, гороскоп (всё считается в браузере, для развлечения) */
const TAROT = [['Шут','начало пути, лёгкость'],['Маг','у тебя есть всё нужное'],['Жрица','прислушайся к интуиции'],['Императрица','забота и рост'],['Император','порядок и опора'],['Иерофант','совет наставника'],['Влюблённые','выбор сердцем'],['Колесница','движение вперёд'],['Сила','мягкая уверенность'],['Отшельник','время подумать'],['Колесо Фортуны','перемены к лучшему'],['Справедливость','баланс и честность'],['Повешенный','взгляд под другим углом'],['Смерть','завершение, чтобы начать новое'],['Умеренность','золотая середина'],['Дьявол','осторожно с привычками'],['Башня','неожиданный сдвиг'],['Звезда','надежда и вдохновение'],['Луна','не всё так, как кажется'],['Солнце','радость и успех'],['Суд','новый этап'],['Мир','цель достигнута']];
const HORO = {mood: ['спокойное','бодрое','мечтательное','деловое','игривое'], tip: ['начни с самого маленького дела','позвони тому, кого давно не слышал','выйди на прогулку без телефона','закончи то, что откладывал','порадуй себя чем-то вкусным','запиши идею, которая пришла в голову']};
function seed(str) { let h = 2166136261; for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; }
function drawFun() {
  const sign = S.profile && S.profile.zodiac_sign, s = seed((sign || '') + iso(new Date()));
  $('#fun').innerHTML = `<div class="row2"><button class="mini" id="roll">🎲 Бросить кубик</button><button class="mini" id="tarot">🃏 Карта Таро</button></div>
    <div class="box" id="res"><span class="sub" style="margin:0">Нажми на кнопку</span></div>
    ${sign ? `<div class="box"><b>${esc(sign)}</b><br>Сегодня настроение ${HORO.mood[s % 5]}, число дня — ${s % 9 + 1}. Совет: ${HORO.tip[(s >> 3) % 6]}.</div>` : ''}`;
  $('#roll').onclick = () => { $('#res').innerHTML = `<span class="dice"><b>${1 + Math.floor(Math.random() * 6)}</b></span>`; };
  $('#tarot').onclick = () => { const [n, t] = TAROT[Math.floor(Math.random() * TAROT.length)]; $('#res').innerHTML = `<span class="dice"><b>${n}</b> — ${t}</span>`; };
}
