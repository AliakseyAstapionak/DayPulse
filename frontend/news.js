/* Новости: реальная подборка из news-service с причинами и отметками «интересно» / «не интересно». */
const NEWS = '/api/news';
const PAGE = 8; // сколько новостей добавляет «Показать ещё»
const N = {items: [], taste: {more: [], less: []}, personalized: true, hasMore: false, size: PAGE, state: 'idle', busy: new Set(), unavailable: [], total: 0};

/** Рисует плитку новостей, навешивает «Обновить» и «Сбросить отметки» и загружает подборку. */
function bindNews() {
  const box = $('#news'); if (!box) return;
  N.items = []; N.state = 'idle'; N.size = PAGE; N.hasMore = false;
  box.innerHTML = `<div class="news-h"><h3>Новости</h3>
      <div class="acts"><button type="button" class="mini" id="nref">Обновить</button><button type="button" class="mini" id="nreset">Сбросить отметки</button></div></div>
    <div id="nbody" aria-live="polite"></div>`;
  $('#nref').onclick = () => { N.size = PAGE; loadNews(true); }; // «Обновить» возвращает первые 8
  $('#nreset').onclick = e => confirmTap(e.currentTarget, resetNews, 'Точно сбросить?');
  $('#nbody').onclick = onNewsClick;
  loadNews();
}

/** Загружает подборку с сервера (`more` увеличивает размер списка); показывает загрузку, пустое состояние и ошибки. */
async function loadNews(manual, more) {
  const body = $('#nbody'); if (!body) return;
  if (N.state === 'loading') return;
  N.state = 'loading';
  const had = new Set(N.items.map(x => x.id));
  if (!N.items.length) body.innerHTML = '<p class="sub">Собираю свежие новости…</p>';
  else if (more) paintNews(); // кнопка показывает «Загружаю…»
  try {
    // сервер каждый раз отдаёт список с начала, а на большем limit порядок не меняется: новые новости просто дописываются
    const d = await api('GET', `/?limit=${N.size}`, undefined, NEWS);
    N.items = d.items; N.taste = d.taste; N.personalized = d.personalized; N.hasMore = d.has_more; N.state = 'ready';
    N.unavailable = d.unavailable_sources || []; N.total = d.sources_total || 0; // какие ленты не загрузились
    if (manual) toast('Подборка обновлена', 'ok');
  } catch (x) {
    N.state = 'error';
    if (more) N.size = Math.max(PAGE, N.size - PAGE); // не получилось: размер возвращаем, можно нажать ещё раз
    if (x.status === 401) return derr(x);
    if (!N.items.length) { const b = $('#nbody'); if (b) b.innerHTML = '<p class="empty">Не получилось загрузить новости. Попробуй обновить чуть позже.</p>'; return; }
    toast('Не удалось загрузить новости');
  }
  paintNews();
  if (more && N.state === 'ready') { // фокус на первую новую новость: удобно с клавиатуры и для скринридеров
    const first = N.items.find(x => !had.has(x.id));
    if (first) { const li = [...$$('.news-i', $('#nbody'))].find(el => el.dataset.id === first.id); if (li) li.querySelector('a').focus(); }
    else toast('Новых новостей больше нет', 'ok');
  }
}

/** Подпись «сколько времени назад» для даты публикации. */
const ago = iso => {
  if (!iso) return '';
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  if (m < 1) return 'только что';
  if (m < 60) return m + ' мин назад';
  const h = Math.round(m / 60);
  if (h < 24) return h + ' ч назад';
  const d = Math.round(h / 24); return d + ' ' + plural(d, 'день', 'дня', 'дней') + ' назад';
};

/** Рисует подборку: предупреждение о недоступных источниках, учтённые вкусы, карточки и кнопку «Показать ещё». */
function paintNews() {
  const body = $('#nbody'); if (!body) return;
  const t = N.taste, parts = [];
  if (t.more.length) parts.push('больше: ' + t.more.join(', '));
  if (t.less.length) parts.push('меньше: ' + t.less.join(', '));
  const taste = parts.length ? `<p class="news-taste">Учитываем твои отметки, ${esc(parts.join('; '))}.</p>` : '';
  const bad = N.unavailable, allBad = bad.length > 0 && bad.length >= N.total;
  const warn = bad.length ? `<p class="news-taste news-warn" role="status">${allBad ? 'Не удалось загрузить ни один источник' : `Не удалось загрузить ${bad.length} из ${N.total} источников`}: ${esc(bad.join(', '))}. ${allBad ? '' : 'Показываем новости из остальных. '}Попробуй «Обновить» чуть позже.</p>` : '';
  const note = warn + (N.personalized ? '' : '<p class="news-taste">Профиль сейчас недоступен, поэтому показываем общую ленту.</p>');
  if (!N.items.length) { body.innerHTML = note + `<p class="empty">${bad.length ? 'Новостей пока нет.' : 'Новостей нет: возможно, нет связи с сервером.'} Нажми «Обновить» чуть позже.</p>`; return; }
  const more = N.state === 'loading'
    ? '<button type="button" class="mini" disabled>Загружаю…</button>'
    : N.hasMore ? '<button type="button" class="mini" data-more="1">Показать ещё</button>' : '<p class="news-taste">Это все новости на сейчас. Загляни позже, ленты обновляются.</p>';
  body.innerHTML = note + taste + `<ul class="news-list">${N.items.map(card).join('')}</ul><div class="news-more">${more}</div>`;
}

/** Карточка новости: заголовок-ссылка, источник, время, описание, причины показа и кнопки отметок. */
function card(n) {
  const why = n.reasons.length > 1
    ? `<ul>${n.reasons.map(r => `<li>${esc(r)}</li>`).join('')}</ul>`
    : ` ${esc(n.reasons[0] || '')}`;
  return `<li class="news-i${n.vote === 1 ? ' liked' : ''}" data-id="${esc(n.id)}">
    <a class="news-t" href="${esc(n.url)}" target="_blank" rel="noopener noreferrer">${esc(n.title)}</a>
    <div class="news-m">${esc(n.source)}${n.published ? ' · ' + ago(n.published) : ''}</div>
    ${n.summary ? `<p class="news-s">${esc(n.summary)}</p>` : ''}
    <div class="news-why"><b>Почему в подборке:</b>${why}</div>
    <div class="news-v">
      <button type="button" class="mini" data-vote="1" aria-pressed="${n.vote === 1}">Интересно</button>
      <button type="button" class="mini" data-vote="-1" aria-pressed="false">Не интересно</button>
    </div></li>`;
}

/** Делегированный обработчик: «Показать ещё» и отметки «интересно» / «не интересно». */
function onNewsClick(e) {
  if (e.target.closest('[data-more]')) { N.size += PAGE; return loadNews(false, true); }
  const b = e.target.closest('[data-vote]'); if (!b) return;
  const id = b.closest('[data-id]').dataset.id; vote(id, +b.dataset.vote);
}

/** Ставит, меняет или снимает отметку; «не интересно» скрывает новость и пересобирает подборку. */
async function vote(id, v) {
  if (N.busy.has(id)) return;
  const item = N.items.find(x => x.id === id); if (!item) return;
  N.busy.add(id);
  try {
    if (item.vote === v) { // повторное нажатие снимает отметку
      await api('DELETE', `/${id}/vote`, undefined, NEWS);
      item.vote = null; paintNews(); toast('Отметка снята', 'ok');
    } else {
      const r = await api('PUT', `/${id}/vote`, {vote: v}, NEWS);
      N.taste = r.taste;
      if (v === -1) { N.items = N.items.filter(x => x.id !== id); paintNews(); toast('Скрыли. Будем показывать меньше такого', 'ok'); await loadNews(); }
      else { item.vote = 1; paintNews(); toast('Учтём: покажем больше похожего', 'ok'); }
    }
  } catch (x) { derr(x); if (x.status === 404) loadNews(); }
  finally { N.busy.delete(id); }
}

/** Сбрасывает все отметки пользователя и перезагружает подборку без адаптации. */
async function resetNews() {
  try { await api('DELETE', '/feedback', undefined, NEWS); toast('Отметки сброшены', 'ok'); await loadNews(); }
  catch (x) { derr(x); }
}
