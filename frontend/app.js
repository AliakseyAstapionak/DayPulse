const API = '/api/users'; // nginx проксирует /api/users/* в users-service (префикс срезается)

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => s.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const S = {};
const save = () => {}; // состояние хранит сервер, запрашиваем его через /me
const go = v => { $$('.view').forEach(e => e.hidden = e.id !== v); scrollTo(0, 0); };
const err = (box, m) => { box.textContent = m || ''; box.hidden = !m; };
/** Блокирует кнопку и показывает загрузку, пока выполняется `fn`. */
async function busy(btn, fn) { btn.disabled = true; btn.classList.add('load'); try { await fn(); } finally { btn.disabled = false; btn.classList.remove('load'); } }

/** Запрос к API с cookie; ошибки сервера превращает в `{status, message}` (русский текст для пользователя). */
async function api(method, path, body, base = API) {
  let r;
  try { r = await fetch(base + path, {method, credentials: 'include', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}); }
  catch { throw {status: 0, message: 'Нет связи с сервером. Попробуйте позже.'}; }
  let d = null; try { d = await r.json(); } catch {}
  if (!r.ok) {
    let m = d && d.detail;
    if (Array.isArray(m)) { // наши русские сообщения показываем как есть, остальные — списком полей
      const own = m.filter(x => x.type === 'value_error').map(x => x.msg.replace(/^Value error, /, ''));
      m = own.length ? own.join('. ') : 'Проверьте поля: ' + m.map(x => x.loc.slice(1).join('.')).join(', ');
    }
    throw {status: r.status, message: m || 'Что-то пошло не так. Попробуйте ещё раз.'};
  }
  return d;
}

const post = (p, b) => api('POST', p, b), patch = (p, b) => api('PATCH', p, b);

/* вкладки, показ пароля */
$$('.tabs button').forEach(b => b.onclick = () => {
  $$('.tabs button').forEach(x => x.classList.toggle('on', x === b));
  $('#login').hidden = b.dataset.tab !== 'login'; $('#reg').hidden = b.dataset.tab !== 'reg';
});
$$('.eye').forEach(b => b.onclick = () => {
  const i = b.previousElementSibling; i.type = i.type === 'password' ? 'text' : 'password';
  b.textContent = i.type === 'password' ? 'Показать' : 'Скрыть';
});

/* правила пароля — как в RegistrationSchema */
/** Проверка пароля по тем же правилам, что на сервере: длина, не только буквы или цифры, без пробелов по краям. */
const rules = p => ({
  len: p.length >= 8 && new TextEncoder().encode(p).length <= 72,
  mix: p.length > 0 && !(/^\d+$/.test(p) || /^\p{L}+$/u.test(p)),
  sp: p.length > 0 && p === p.trim()
});
$('#reg [name=password]').oninput = e => { const r = rules(e.target.value); $$('.rules li').forEach(li => li.classList.toggle('ok', r[li.dataset.r])); };

/* вход */
$('#login').onsubmit = e => {
  e.preventDefault();
  const f = e.target, box = $('.alert', f), u = f.username.value.trim(), p = f.password.value;
  if (!u || !p) return err(box, 'Введите имя пользователя и пароль');
  busy($('.btn', f), async () => {
    try { err(box); await post('/login', {username: u, password: p});
      await loadMe(); enter();
    } catch (x) { err(box, x.message); }
  });
};

/* регистрация: создаём аккаунт и сразу входим, чтобы получить cookie для онбординга */
$('#reg').onsubmit = e => {
  e.preventDefault();
  const f = e.target, box = $('.alert', f), u = f.username.value.trim(), p = f.password.value;
  if (!/^[A-Za-z0-9_]{3,32}$/.test(u)) return err(box, 'Имя: 3–32 символа, только латиница, цифры и _');
  if (!Object.values(rules(p)).every(Boolean)) return err(box, 'Пароль не подходит под правила ниже поля');
  busy($('.btn', f), async () => {
    try { err(box); await post('/registration', {username: u, password: p});
      await post('/login', {username: u, password: p});
      await loadMe(); enter();
    } catch (x) { err(box, x.message); }
  });
};

/* онбординг */
const PRESETS = ['Музыка','Спорт','Путешествия','Книги','Кино','Кулинария','Технологии','Искусство','Природа','Йога','Игры','Фотография'];
const topics = [...PRESETS], sel = new Set(); let cur = 1;
const SIGNS = [[120,'Водолей'],[219,'Рыбы'],[321,'Овен'],[420,'Телец'],[521,'Близнецы'],[621,'Рак'],[723,'Лев'],[823,'Дева'],[923,'Весы'],[1023,'Скорпион'],[1122,'Стрелец'],[1222,'Козерог']];
/** Знак зодиака по дате `YYYY-MM-DD` (для предпросмотра; итог считает сервер). */
const zodiac = v => { const [, m, d] = v.split('-').map(Number), k = m * 100 + d; let s = 'Козерог'; for (const [t, n] of SIGNS) if (k >= t) s = n; return s; };
/** Возраст в полных годах по дате рождения `YYYY-MM-DD`. */
const ageOf = v => { const [y, m, d] = v.split('-').map(Number), t = new Date(); let a = t.getFullYear() - y; if (t.getMonth() + 1 < m || (t.getMonth() + 1 === m && t.getDate() < d)) a--; return a; };
const years = n => n + ' ' + (n % 100 > 10 && n % 100 < 15 ? 'лет' : n % 10 === 1 ? 'год' : n % 10 > 1 && n % 10 < 5 ? 'года' : 'лет');
const todayISO = () => new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);

function drawChips() { $('#chips').innerHTML = topics.map(t => `<button type="button" class="chip${sel.has(t) ? ' on' : ''}" data-t="${esc(t)}">${esc(t)}</button>`).join(''); }
$('#chips').onclick = e => { const t = e.target.dataset.t; if (!t) return;
  if (sel.has(t)) sel.delete(t); else if (sel.size < 20) sel.add(t); else return err($('#onb .alert'), 'Можно выбрать не больше 20 тем');
  err($('#onb .alert')); drawChips(); };
$('#custom').onkeydown = e => { if (e.key !== 'Enter') return; e.preventDefault();
  const v = e.target.value.trim(); if (!v) return;
  if (!topics.includes(v)) topics.push(v);
  if (sel.size < 20) sel.add(v); e.target.value = ''; drawChips(); };
$('#bd').max = todayISO(); $('#bd').min = (+todayISO().slice(0, 4) - 120) + todayISO().slice(4);
$('#bd').oninput = e => { const v = e.target.value, z = $('#zod');
  if (!v || v >= todayISO()) return z.hidden = true;
  z.hidden = false; z.innerHTML = `<div><b>${zodiac(v)}</b><br><span class="sub" style="margin:0">${years(ageOf(v))}</span></div>`; };
$('#goal').oninput = e => $('#cnt').textContent = e.target.value.length + '/255';

/** Заполняет список часовых поясов и выбирает пояс браузера (или `pick`). */
function fillTz(id = '#tz', pick) {
  const mine = pick || Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
  let list = typeof Intl.supportedValuesOf === 'function' ? Intl.supportedValuesOf('timeZone') : ['Europe/Moscow','Europe/Minsk','Europe/Kyiv','Europe/Berlin','Asia/Almaty','America/New_York'];
  if (!list.includes(mine)) list = [mine, ...list];
  $(id).innerHTML = list.map(z => `<option${z === mine ? ' selected' : ''}>${esc(z)}</option>`).join('');
}
/** Показывает шаг онбординга `n` (1–3) и обновляет прогресс и кнопки. */
function step(n) {
  cur = n; $$('.step').forEach(s => s.hidden = +s.dataset.s !== n);
  $('#sn').textContent = n; $('.prog i').style.width = n / 3 * 100 + '%';
  $('#back').hidden = n === 1; $('#next').textContent = n < 3 ? 'Далее' : 'Завершить'; err($('#onb .alert'));
}
$('#back').onclick = () => step(cur - 1);
$('#next').onclick = () => {
  const box = $('#onb .alert'), v = $('#bd').value;
  if (cur === 1) { if (!v) return err(box, 'Укажите дату рождения'); if (v >= todayISO()) return err(box, 'Дата рождения должна быть в прошлом'); if (v < $('#bd').min) return err(box, 'Возраст не может быть больше 120 лет'); }
  if (cur === 2 && !sel.size) return err(box, 'Выберите хотя бы один интерес');
  if (cur < 3) return step(cur + 1);
  busy($('#next'), async () => {
    try { err(box);
      const r = await post('/registration/onboard', {birth_date: v, interests: [...sel], timezone: $('#tz').value, locale: $('#loc').value, goal: $('#goal').value.trim() || null});
      S.done = true; S.profile = r; save(); home();
    } catch (x) {
      if (x.status === 409) { try { await loadMe(); } catch {} S.done = true; home(); }
      else if (x.status === 401) { err(box, 'Сессия истекла. Войдите снова.'); setTimeout(logout, 1600); }
      else err(box, x.message);
    }
  });
};

/** Загружает аккаунт и профиль из `/me` в состояние `S`. */
async function loadMe() {
  let r;
  try { r = await fetch(API + '/me', {credentials: 'include'}); }
  catch { throw {status: 0, message: 'Нет связи с сервером.'}; }
  if (!r.ok) throw {status: r.status, message: 'Не удалось загрузить профиль'};
  const m = await r.json();
  S.id = m.id; S.user = m.username; S.done = m.is_onboarding_completed; S.profile = m.profile;
}

/** После входа ведёт на главную или на онбординг, если он не пройден. */
function enter() { if (S.done) home(); else { fillTz(); drawChips(); step(1); go('onb'); } }

function home() { go('home'); renderDash(); } // сначала показываем экран: шкале дня нужна реальная ширина

/* настройки */
const note = (box, kind, m) => { const a = $('.alert', box), o = $('.okmsg', box); a.hidden = o.hidden = true;
  if (m) { const t = kind === 'ok' ? o : a; t.textContent = m; t.hidden = false; } };
const failMsg = (box, x) => { if (x.status === 401) { note(box, 'err', 'Сессия истекла. Войдите снова.'); setTimeout(logout, 1600); } else note(box, 'err', x.message); };
const interests = () => (S.profile && S.profile.interests) || [];
/** Рисует интересы в настройках и список готовых тем для быстрого добавления. */
function drawS() {
  $('#schips').innerHTML = interests().length
    ? interests().map(t => `<span class="chip on">${esc(t)}<button type="button" class="x" data-del="${esc(t)}" aria-label="Удалить ${esc(t)}">×</button></span>`).join('')
    : '<small class="hint">Интересов пока нет</small>';
  $('#sclear').hidden = !interests().length;
  const rest = PRESETS.filter(t => !interests().includes(t));
  $('#ssug').innerHTML = rest.length ? rest.map(t => `<button type="button" class="chip" data-add="${esc(t)}">+ ${esc(t)}</button>`).join('') : '<small class="hint">Все готовые темы уже добавлены</small>';
}
function drawHead() { const p = S.profile; $('#sav').textContent = (S.user || '?')[0].toUpperCase();
  $('#ssum').textContent = p ? `${S.user} · ${years(p.age)} · ${p.zodiac_sign}` : S.user; }
function zodS() { const v = $('#sbd').value, z = $('#szod');
  if (!v || v >= todayISO()) return z.hidden = true;
  z.hidden = false; z.innerHTML = `<div><b>${zodiac(v)}</b><br><span class="sub" style="margin:0">${years(ageOf(v))}</span></div>`; }
/** Открывает настройки, заполняя формы текущими данными профиля. */
function openSettings() {
  if (!S.profile) return;
  $('#sbd').max = todayISO(); $('#sbd').min = (+todayISO().slice(0, 4) - 120) + todayISO().slice(4);
  $('#facc [name=username]').value = S.user; $('#sbd').value = S.profile.birth_date; zodS();
  resetClear(); drawS(); drawHead(); $('#fpass').reset();
  [$('#facc'), $('#fint'), $('#fpass')].forEach(b => note(b)); go('set');
}
$('#sback').onclick = home; $('#sout').onclick = logout;
$('#ssug').onclick = async e => { const t = e.target.dataset.add; if (!t) return;
  try { note(box()); S.profile.interests = (await post('/me/interests', {name: t})).interests; drawS(); } catch (x) { failMsg(box(), x); } };
$('#sbd').oninput = zodS;

/* аккаунт: PATCH /me, отправляем только изменённое */
$('#facc').onsubmit = e => { e.preventDefault();
  const f = e.target, u = f.username.value.trim(), bd = $('#sbd').value, ch = {};
  if (!/^[A-Za-z0-9_]{3,32}$/.test(u)) return note(f, 'err', 'Имя: 3–32 символа, только латиница, цифры и _');
  if (!bd) return note(f, 'err', 'Укажите дату рождения');
  if (bd >= todayISO()) return note(f, 'err', 'Дата рождения должна быть в прошлом');
  if (bd < $('#sbd').min) return note(f, 'err', 'Возраст не может быть больше 120 лет');
  if (u !== S.user) ch.username = u;
  if (bd !== S.profile.birth_date) ch.birth_date = bd;
  if (!Object.keys(ch).length) return note(f, 'ok', 'Изменений нет');
  busy($('.btn', f), async () => { try { note(f);
    const m = await patch('/me', ch); S.id = m.id; S.user = m.username; S.profile = m.profile; zodS(); drawHead();
    note(f, 'ok', 'Сохранено'); } catch (x) { failMsg(f, x); } });
};

/* интересы: добавить / удалить один / удалить все */
const box = () => $('#fint');
$('#scustom').onkeydown = async e => { if (e.key !== 'Enter') return; e.preventDefault();
  const v = e.target.value.trim(); if (!v) return;
  try { note(box()); S.profile.interests = (await post('/me/interests', {name: v})).interests; e.target.value = ''; drawS(); }
  catch (x) { failMsg(box(), x); } };
$('#schips').onclick = async e => { const t = e.target.dataset.del; if (!t) return;
  try { note(box()); S.profile.interests = (await api('DELETE', '/me/interests/' + encodeURIComponent(t))).interests; drawS(); }
  catch (x) { failMsg(box(), x); } };
let clearTimer = null;
function resetClear() { clearTimeout(clearTimer); $('#sclear').textContent = 'Удалить все'; $('#sclear').dataset.sure = ''; }
$('#sclear').onclick = async () => {
  if (!$('#sclear').dataset.sure) { // двойное нажатие вместо confirm()
    $('#sclear').textContent = 'Точно удалить все?'; $('#sclear').dataset.sure = '1'; clearTimer = setTimeout(resetClear, 4000); return; }
  resetClear();
  try { note(box()); S.profile.interests = (await api('DELETE', '/me/interests')).interests; drawS(); note(box(), 'ok', 'Все интересы удалены'); }
  catch (x) { failMsg(box(), x); }
};

/* пароль: токен не перевыпускается, сессия остаётся как была */
$('#fpass').onsubmit = e => { e.preventDefault();
  const f = e.target, cur = f.current.value, nw = f.next.value;
  if (!cur) return note(f, 'err', 'Введите текущий пароль');
  if (!Object.values(rules(nw)).every(Boolean)) return note(f, 'err', 'Новый пароль: 8–72 символа, буквы и цифры, без пробелов по краям');
  busy($('.btn', f), async () => { try { note(f);
    await post('/me/password', {current_password: cur, new_password: nw});
    f.reset(); note(f, 'ok', 'Пароль изменён'); } catch (x) { failMsg(f, x); } });
};

/** Выход: удаляет cookie на сервере, очищает состояние и показывает экран входа. */
async function logout() {
  try { await fetch(API + '/logout', {method: 'POST', credentials: 'include'}); } catch {}
  Object.keys(S).forEach(k => delete S[k]); sel.clear();
  $$('form').forEach(f => f.reset()); go('auth');
}

// при загрузке страницы спрашиваем сервер, есть ли живая сессия (cookie)
loadMe().then(enter).catch(() => go('auth'));
