window.DashboardFactories.createSettingsModule = function createSettingsModule(core, indicators, structure, canvas, environment) {
const {window, document, MTFEMA} = environment;
const {state, CAT, CATALOG, clone, el, cur, candles, on, cfg, save, fmt, chart,
  TFLIST, FAMILIES, TITLES, COLORS, TF_COL, ROLE_LABEL, MANUAL_FIB_DEFAULTS, SOON} = core;
const {fibGrids} = indicators;
const {TF_NAME, UPC, DNC} = structure;
const {candleOpts} = canvas;
const ICON = {
  eye:'<svg class="ico" viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  eyeOff:'<svg class="ico" viewBox="0 0 24 24"><path d="M3 3l18 18"/><path d="M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.1M6.6 6.6C3.8 8.4 2 12 2 12s3.5 7 10 7c1.7 0 3.2-.5 4.5-1.2"/></svg>',
  gear:'<svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
  trash:'<svg class="ico" viewBox="0 0 24 24"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>'
};

function renderOhlc(bar){
  const d = cur(); if (!d) return;
  const tfl = (TFLIST.find(t => t[1] === state.tf) || [''])[0];
  if (!bar){ const cd = candles(); bar = cd[cd.length - 1]; }
  let s = '<b>' + d.label + ' · ' + tfl + ' · Bybit</b>&nbsp;&nbsp;';
  if (bar){
    const cls = bar.close >= bar.open ? 'up' : 'dn', p = d.precision;
    s += `<span class="v">ОТКР <span class="${cls}">${fmt(bar.open,p)}</span></span>` +
         `<span class="v">МАКС <span class="${cls}">${fmt(bar.high,p)}</span></span>` +
         `<span class="v">МИН <span class="${cls}">${fmt(bar.low,p)}</span></span>` +
         `<span class="v">ЗАКР <span class="${cls}">${fmt(bar.close,p)}</span></span>`;
    if (bar.volume != null) s += `<span class="v">ОБЪЁМ ${fmt(bar.volume, 2)}</span>`;
  }
  el('ohlc').innerHTML = s;
}
chart.subscribeCrosshairMove(p => {
  const bar = p && p.seriesData && core.series ? p.seriesData.get(core.series) : null;
  if (bar && cur()){
    const cd = candles(), full = cd.find(c => c.time === bar.time);
    renderOhlc(full || bar);
  } else renderOhlc(null);
});

let undoTimer = null;
const undoStack = [];

function renderUndo() {
  const t = document.getElementById('undoToast');
  if (!t) return;
  if (undoStack.length === 0) {
    t.style.display = 'none';
    return;
  }
  const top = undoStack[undoStack.length - 1];
  t.innerHTML = '';
  t.style.display = 'flex';
  const sp = document.createElement('span');
  let txt = top.text;
  if (undoStack.length > 1) txt += ' (+' + (undoStack.length - 1) + ')';
  sp.textContent = txt + ' · ';
  const b = document.createElement('button');
  b.textContent = 'Отменить';
  b.style.cssText = 'background:none;border:0;color:#8ab4ff;cursor:pointer;font-size:12px;text-decoration:underline;padding:0';
  const hide = () => {
    clearTimeout(undoTimer);
    undoStack.length = 0;
    t.style.display = 'none';
  };
  b.onclick = () => {
    clearTimeout(undoTimer);
    const item = undoStack.pop();
    item.undo();
    renderUndo();
  };
  t.append(sp, b);
  clearTimeout(undoTimer);
  undoTimer = setTimeout(hide, 6000);
}

function showUndo(text, undo) {
  let t = document.getElementById('undoToast');
  if (!t) {
    t = document.createElement('div');
    t.id = 'undoToast';
    t.setAttribute('role', 'status');
    t.style.cssText = 'position:fixed;left:50%;bottom:18px;transform:translateX(-50%);background:#131722;color:#fff;padding:8px 14px;border-radius:6px;font-size:12px;z-index:9999;display:flex;gap:12px;align-items:center;box-shadow:0 2px 8px rgba(0,0,0,.3)';
    document.body.appendChild(t);
  }
  undoStack.push({ text, undo });
  renderUndo();
}
function renderLegend(){
  renderOhlc(null);
  const box = el('indList'); box.innerHTML = '';
  const tg = document.createElement('button');
  tg.id = 'legendToggle'; tg.className = 'ltg';
  tg.title = state.legendCollapsed ? 'Показать список индикаторов' : 'Свернуть список индикаторов';
  tg.setAttribute('aria-expanded', String(!state.legendCollapsed));
  tg.textContent = (state.legendCollapsed ? '▸ ' : '▾ ') + 'Индикаторы · ' + state.active.length;
  tg.onclick = () => { state.legendCollapsed = !state.legendCollapsed; save(); renderLegend(); };
  box.appendChild(tg);
  if (state.legendCollapsed) return;
  state.active.forEach((a, i) => {
    const row = document.createElement('div');
    row.className = 'ind' + (a.vis ? '' : ' hid');
    row.innerHTML = `<span class="nm">${CAT[a.id].short}</span><span class="act">` +
      `<button class="ib" data-a="eye" title="${a.vis ? 'Скрыть' : 'Показать'}">${a.vis ? ICON.eye : ICON.eyeOff}</button>` +
      `<button class="ib" data-a="gear" title="Настройки">${ICON.gear}</button>` +
      `<button class="ib" data-a="trash" title="Удалить">${ICON.trash}</button></span>`;
    row.querySelector('[data-a=eye]').onclick = () => { a.vis = !a.vis; changed(); };
    row.querySelector('[data-a=gear]').onclick = () => openSettings(a.id);
    row.querySelector('[data-a=trash]').onclick = () => {
      const removed = state.active.splice(i, 1)[0]; changed();
      showUndo('Удалён ' + CAT[removed.id].short, () => {
        if (!state.active.some(x => x.id === removed.id)) state.active.splice(Math.min(i, state.active.length), 0, removed);
        changed();
      });
    };
    row.querySelector('.nm').ondblclick = () => openSettings(a.id);
    box.appendChild(row);
  });
}

function changed(){
  const pane = el('rsiPane'), hidden = !on('rsi');
  if (pane.hidden !== hidden){ pane.hidden = hidden; core.fit(); }
  save(); if (core.series) core.series.applyOptions(candleOpts());
  core.drawLines(); renderLegend(); renderFibTable(); renderSide(); core.requestPaint();
}

function statusTag(s){
  const cls = s.indexOf('набора') >= 0 ? 'go' : s.indexOf('ждём') >= 0 ? 'wait'
            : s.indexOf('фиксации') >= 0 ? 'fix' : 'zone';
  const txt = s.replace('в зоне фиксации −0.18/−0.27', 'зона 0.27').replace('ждём коррекцию в 0.5+', 'до 0.5')
               .replace('отработка: 0 пробит', 'за нулём').replace('в зоне набора', 'OTE / набор')
               .replace('мелкий откат, −0.18/−0.27 взяты: ждём возврат в 0.5–0.618', 'ждём возврат в 0.5–0.618');
  return `<span class="tag ${cls}">${txt}</span>`;
}
function renderFibTable(){
  const box = el('fibTable'), parts = [];
  const d = cur(), T = (d && d.tools) || {};
  if (on('structure') && cfg('structure').table && T.structure){
    const rows = TFLIST.map(t => t[1]).map(k => {
      const S = ((cfg('structure').swing === '5' ? T.structure5 : cfg('structure').swing === '33' ? T.structure33 : T.structure) || {})[k]; if (!S || !S.trend) return '';
      const z = S.zone, col = S.trend > 0 ? UPC : DNC;
      const zn = z ? z.name : '—';
      const cls = !z ? 'zone' : z.name === 'OTE' ? 'go' : z.name === 'до 0.5' ? 'wait' : 'zone';
      return `<tr><td><span class="dot" style="background:${col}"></span>${TF_NAME[k]}</td>` +
             `<td>${S.trend > 0 ? '↑ рост' : '↓ падение'}</td><td><span class="tag ${cls}">${zn}</span></td>` +
             `<td>${S.bos ? fmt(S.bos.p, d.precision) : '—'}</td>` +
             `<td style="color:#1565c0">${S.inbos ? fmt(S.inbos.p, d.precision) : (S.in_breaks || []).length ? 'слом ✓' : '—'}</td></tr>`;
    }).join('');
    if (rows) parts.push('<table><tr><th>ТФ</th><th>Структура</th><th>Зона</th><th>BOS</th><th title="Внутренний слом отката (урок 3): цена — откат идёт, слом ✓ — откат закончен">inBoS</th></tr>' + rows + '</table>');
  }
  if (on('fibdiv') && cfg('fibdiv').table){
    const gs = fibGrids();
    if (gs.length) parts.push('<table><tr><th>ТФ</th><th>Сетка</th><th>Зона</th><th>Откат</th><th>Цель</th></tr>' +
      gs.map(g => `<tr><td><span class="dot" style="background:${TF_COL[g.tf]}"></span>${g.tf}</td>` +
        `<td>${g.dir === 'up' ? '↑' : '↓'} ${ROLE_LABEL[g.role] || g.role}${g.latest ? ' ●' : ''}</td><td>${statusTag(g.status)}</td>` +
        `<td>${g.depth_body.toFixed(2)}</td><td>${g.target_txt}</td></tr>`).join('') + '</table>');
  }
  box.style.display = parts.length ? 'block' : 'none';
  box.innerHTML = parts.join('<div style="height:1px;background:var(--line)"></div>');
}

function renderSide(){
  el('side').classList.toggle('open', !!state.side);
  el('sideBtn').classList.toggle('on', !!state.side);
  el('sideBtn').setAttribute('aria-pressed', state.side ? 'true' : 'false');
  const d = cur(); if (!d || !state.side) return;
  const box = el('cards'); box.innerHTML = '';
  const c = cfg('dal');
  FAMILIES.forEach(f => {
    const lv = d.levels[f]; if (!lv) return;
    const card = document.createElement('div');
    card.className = 'card' + (c.fam[f] ? '' : ' off');
    card.innerHTML = `<div class="card-top"><input type="checkbox" ${c.fam[f] ? 'checked' : ''}><b>${f}</b>` +
      `<small>${TITLES[f]}<br>${lv.span || ''}</small></div>` +
      (lv.complete ? ['VAH','POC','VAL'].map(k =>
        `<div class="rowline"><i style="color:${COLORS[k]}">${k}</i><span>${fmt(lv[k], d.precision)}</span></div>`).join('')
        : '<div class="warn">недостаточно данных за период</div>');
    card.querySelector('.card-top').onclick = () => { c.fam[f] = !c.fam[f]; changed(); };
    box.appendChild(card);
  });
  const fb = el('fibCards'); fb.innerHTML = '';
  const T = d.tools || {};
  (T.fibs || []).forEach(g => {
    const div = document.createElement('div'); div.className = 'card';
    div.innerHTML = `<div class="card-top"><span class="dot" style="background:${TF_COL[g.tf]}"></span>` +
      `<b>${g.tf} · ${ROLE_LABEL[g.role] || g.role}</b><small>${g.dir === 'up' ? 'рост' : 'падение'} · ${g.rule}</small></div>` +
      `<div class="hint" style="margin:4px 0 2px">${g.status}; откат телами ${g.depth_body.toFixed(2)}, цель ${g.target_txt}</div>` +
      ['1','0.5','0.618','0.786','0','-0.18','-0.27','-0.618'].map(k =>
        `<div class="rowline"><i>${k}</i><span>${fmt(g.levels[k], d.precision)}</span></div>`).join('') +
      (g.poc != null ? `<div class="rowline"><i style="color:#d50000">PoC swing</i><span>${fmt(g.poc, d.precision)}</span></div>` : '');
    fb.appendChild(div);
  });
  if (!(T.fibs || []).length) fb.innerHTML = '<div class="hint">живых сеток нет</div>';
}

const modalStack = [];
function openModal(id, focusEl){
  const b = el(id); if (b.classList.contains('open')) return;
  modalStack.push({id, opener: document.activeElement});
  b.classList.add('open');
  setTimeout(() => { const f = focusEl || b.querySelector('.btn.pri'); if (f) f.focus(); }, 30);
}
function closeTop(){
  const m = modalStack.pop(); if (!m) return;
  if (m.id === 'setModal' && editing === 'manualFib' && !fibSettingsAccepted)
    window.DrawTemplates?.setActive('fib', fibActiveBefore);
  el(m.id).classList.remove('open');
  if (m.opener && m.opener.focus && document.contains(m.opener)) m.opener.focus();
}
function closeModals(){ while (modalStack.length) closeTop(); document.querySelectorAll('.back').forEach(b => b.classList.remove('open')); }
document.querySelectorAll('[data-close]').forEach(b => { b.setAttribute('aria-label', 'Закрыть'); b.title = 'Закрыть'; b.onclick = closeTop; });
document.querySelectorAll('.back').forEach(b => b.addEventListener('mousedown', e => { if (e.target === b) closeTop(); }));
document.addEventListener('keydown', e => {
  if (e.key === 'Escape'){ closeTop(); el('symMenu').classList.remove('open'); return; }
  if (e.key !== 'Tab' || !modalStack.length) return;
  const box = el(modalStack[modalStack.length - 1].id);
  const f = [...box.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])')].filter(n => !n.disabled && n.offsetParent);
  if (!f.length) return;
  const first = f[0], last = f[f.length - 1];
  if (!box.contains(document.activeElement)){ e.preventDefault(); first.focus(); }
  else if (e.shiftKey && document.activeElement === first){ e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last){ e.preventDefault(); first.focus(); }
});
function keyAct(node, fn){
  node.tabIndex = 0; node.setAttribute('role', 'button');
  node.onkeydown = e => { if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); fn(); } };
}

function renderCatalog(){
  const q = el('indSearch').value.trim().toLowerCase();
  const box = el('indCatalog'); box.innerHTML = '';
  CATALOG.filter(c => !q || c.name.toLowerCase().includes(q)).forEach(c => {
    const li = document.createElement('div');
    const added = state.active.some(a => a.id === c.id);
    li.className = 'li' + (added ? ' added' : '');
    li.innerHTML = `<span class="nm">${c.name}</span>`;
    li.onclick = () => {
      const a = state.active.find(x => x.id === c.id);
      if (a) a.vis = true; else state.active.push({id:c.id, vis:true});
      changed(); closeModals();
    };
    keyAct(li, li.onclick);
    box.appendChild(li);
  });
  const soon = SOON.filter(n => !q || n.toLowerCase().includes(q));
  if (soon.length){
    const cap = document.createElement('div'); cap.className = 'cap'; cap.textContent = 'В бэклоге';
    box.appendChild(cap);
    soon.forEach(n => {
      const li = document.createElement('div'); li.className = 'li';
      li.style.color = 'var(--muted)'; li.style.cursor = 'default';
      li.innerHTML = `<span>${n}</span><small>скоро</small>`;
      box.appendChild(li);
    });
  }
}
el('indBtn').onclick = () => { el('indSearch').value = ''; renderCatalog(); openModal('indModal', el('indSearch')); };
el('indSearch').oninput = renderCatalog;

let editing = null, draft = null;
let fibActiveBefore = null, fibSettingsAccepted = false;
function openSettings(id){
  editing = id; draft = clone(cfg(id));
  el('setTitle').textContent = CAT[id].name;
  el('setModal').querySelector('[role=dialog]').setAttribute('aria-label', CAT[id].name);
  renderSettings(); openModal('setModal');
}
function setManualFibLevels(levels){ state.manualFib = {levels: clone(levels)}; changed(); }
let fibTemplate = null;
function openManualFibSettings(){
  const target = window.DRAW?.selectedFib?.();
  fibActiveBefore = window.DrawTemplates?.active('fib')?.id ?? null;
  fibSettingsAccepted = false;
  editing = 'manualFib'; fibTemplate = null;
  draft = clone(target?.levels ? {levels: target.levels} : state.manualFib);
  el('setTitle').textContent = 'Ручная сетка Фибоначчи';
  el('setModal').querySelector('[role=dialog]').setAttribute('aria-label', 'Ручная сетка Фибоначчи');
  renderSettings(); openModal('setModal', el('fibNewLevel'));
}
function openPositionSettings(){
  editing = 'positions'; draft = window.DRAW.positionVisibility();
  el('setTitle').textContent = 'Позиции Long и Short';
  el('setModal').querySelector('[role=dialog]').setAttribute('aria-label', 'Позиции Long и Short');
  renderSettings(); openModal('setModal');
}
function renderSettings(){
  const box = el('setBody'); box.innerHTML = '';
  if (editing === 'positions'){
    for (const [side, name] of [['long', 'Long'], ['short', 'Short']]){
      const row = document.createElement('div'); row.className = 'row';
      row.innerHTML = `<label><input type="checkbox" ${draft[side] ? 'checked' : ''}> ${name}</label>`;
      row.querySelector('input').onchange = e => { draft[side] = e.target.checked; };
      box.appendChild(row);
    }
    return;
  }
  if (editing === 'manualFib'){
    const hint = document.createElement('p');
    hint.className = 'hint';
    hint.textContent = 'Первая точка сетки — уровень 1, вторая — уровень 0. Настройки применяются к выбранной сетке и к новым сеткам.';
    box.appendChild(hint);
    if (window.DrawTemplates){
      const tplBox = document.createElement('div'); tplBox.id = 'fibTemplates'; tplBox.className = 'row';
      box.appendChild(tplBox);
      window.DrawTemplates.mountPicker(tplBox, 'fib', {
        getSnapshot: () => {
          const s = window.DRAW?.selectedFib?.() || window.DRAW?.style('fib') || {};
          return {style: {color:s.color, w:s.w, dash:s.dash, alpha:s.alpha, fill:s.fill}, levels: clone(draft.levels)};
        },
        onApply: tpl => { fibTemplate = tpl; if (tpl?.levels) draft = {levels: clone(tpl.levels)}; renderSettings(); }
      });
    }
    draft.levels.forEach((level, index) => {
      const row = document.createElement('div'); row.className = 'row';
      const label = document.createElement('label');
      const check = document.createElement('input'); check.type = 'checkbox'; check.checked = level.enabled;
      check.onchange = () => { level.enabled = check.checked; };
      label.append(check, document.createTextNode(' ' + level.value));
      const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'btn';
      remove.textContent = 'Удалить'; remove.setAttribute('aria-label', 'Удалить уровень ' + level.value);
      remove.onclick = () => { draft.levels.splice(index, 1); renderSettings(); el('fibNewLevel').focus(); };
      row.append(label, remove); box.appendChild(row);
    });
    const add = document.createElement('div'); add.className = 'row';
    add.innerHTML = '<label for="fibNewLevel">Новый уровень</label><input id="fibNewLevel" type="text" inputmode="decimal" placeholder="Например, 0.382" aria-describedby="fibError"><button type="button" class="btn" id="fibAddLevel">Добавить</button>';
    box.appendChild(add);
    const error = document.createElement('div'); error.id = 'fibError'; error.className = 'warn'; error.setAttribute('role', 'alert'); box.appendChild(error);
    const input = el('fibNewLevel');
    const addLevel = () => {
      const text = input.value.trim().replace(',', '.');
      const value = Number(text);
      if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(text) || !Number.isFinite(value))
        error.textContent = 'Введите конечное число, например 0.382.';
      else if (draft.levels.some(l => l.value === value))
        error.textContent = 'Этот уровень уже добавлен.';
      else {
        draft.levels.push({value, enabled:true}); draft.levels.sort((a, b) => a.value - b.value);
        renderSettings(); el('fibNewLevel').focus(); return;
      }
      input.setAttribute('aria-invalid', 'true'); input.focus();
    };
    el('fibAddLevel').onclick = addLevel;
    input.onkeydown = e => { if (e.key === 'Enter'){ e.preventDefault(); addLevel(); } };
    input.oninput = () => { error.textContent = ''; input.removeAttribute('aria-invalid'); };
    return;
  }
  CAT[editing].schema.forEach(f => {
    const row = document.createElement('div');
    if (f.type === 'bool'){
      row.className = 'row';
      row.innerHTML = `<label><input type="checkbox" ${draft[f.key] ? 'checked' : ''}> ${f.label}</label>`;
      row.querySelector('input').onchange = e => { draft[f.key] = e.target.checked; };
    } else if (f.type === 'select'){
      row.className = 'row';
      row.innerHTML = `<span>${f.label}</span><select>${f.options.map(([v, t]) =>
        `<option value="${v}" ${draft[f.key] === v ? 'selected' : ''}>${t}</option>`).join('')}</select>`;
      row.querySelector('select').onchange = e => { draft[f.key] = e.target.value; };
    } else if (f.type === 'chips'){
      row.innerHTML = `<div class="cap">${f.label}</div><div class="chips"></div>` +
                      (f.hint ? `<div class="hint" style="margin-top:6px">${f.hint}</div>` : '');
      const chips = row.querySelector('.chips');
      Object.keys(draft[f.key]).forEach(k => {
        const ch = document.createElement('span');
        ch.className = 'chip' + (draft[f.key][k] ? ' on' : '');
        ch.textContent = (f.names && f.names[k]) || k;
        ch.onclick = () => { draft[f.key][k] = !draft[f.key][k]; ch.classList.toggle('on', draft[f.key][k]); };
        chips.appendChild(ch);
      });
    } else if (f.type === 'color'){
      row.className = 'row';
      row.innerHTML = `<span>${f.label}</span><input type="color" value="${draft[f.key]}">`;
      row.querySelector('input').oninput = e => { draft[f.key] = e.target.value; };
    } else if (f.type === 'number'){
      row.className = 'row';
      row.innerHTML = `<label>${f.label} <input required type="number" min="${f.min}" max="${f.max}" step="1" value="${draft[f.key]}"></label>`;
      row.querySelector('input').oninput = e => {
        e.target.setCustomValidity('');
        if (e.target.validity.valid) draft[f.key] = e.target.valueAsNumber;
      };
    } else if (f.type === 'mtfema'){
      MTFEMA.renderRows(row, draft);
    } else if (f.type === 'range'){
      row.className = 'row';
      row.innerHTML = `<span>${f.label}</span><input type="range" min="${f.min}" max="${f.max}" step="${f.step}" value="${draft[f.key]}"><b>${draft[f.key]}${f.unit || ''}</b>`;
      const inp = row.querySelector('input'), out = row.querySelector('b');
      inp.oninput = e => { draft[f.key] = +e.target.value; out.textContent = draft[f.key] + (f.unit || ''); };
    }
    box.appendChild(row);
  });
}
el('setOk').onclick = () => {
  if (editing === 'rsi'){
    const numbers = [...el('setBody').querySelectorAll('input[type=number]')];
    numbers.forEach(input => input.setCustomValidity(''));
    if (draft.minDistance > draft.maxDistance)
      numbers[4].setCustomValidity('Минимальное расстояние не может превышать максимальное.');
    const invalid = numbers.find(input => !input.checkValidity());
    if (invalid){ invalid.reportValidity(); return; }
  }
  if (editing === 'manualFib'){
    if (el('fibNewLevel').value.trim()){
      el('fibError').textContent = 'Добавьте уровень или очистите поле.';
      el('fibNewLevel').setAttribute('aria-invalid', 'true'); el('fibNewLevel').focus(); return;
    }
    if (fibTemplate) window.DRAW?.applyTemplate('fib', fibTemplate);
    state.manualFib = draft;
    window.DRAW?.setSelectedFibLevels(draft.levels);
  } else if (editing === 'positions') window.DRAW.setPositionVisibility(draft);
  else state.cfg[editing] = draft;
  if (editing === 'manualFib') fibSettingsAccepted = true;
  closeModals(); changed();
};
el('setReset').title = 'сбрасывает поля в окне; применится после Ок';
el('setReset').onclick = () => {
  if (editing === 'manualFib') {
    fibTemplate = null;
    window.DrawTemplates?.setActive('fib', null);
  }
  draft = editing === 'positions' ? {long:true, short:true} : clone(editing === 'manualFib' ? MANUAL_FIB_DEFAULTS : CAT[editing].defaults);
  renderSettings();
};
el('rsiSettings').onclick = () => openSettings('rsi');

return {
  changed, renderOhlc, renderLegend, renderFibTable, renderSide, keyAct,
  openSettings, setManualFibLevels, openManualFibSettings, openPositionSettings,
  closeModals, renderSettings
};
};

