'use strict';

window.createDrawToolbar = function ({
  ds, el, getSym, getWrap, undo, clearAllWithConfirm,
  openManualFibSettings, openPositionSettings, POS_SIDES, TOOLS, deselect,
  showToolTemplates, hideProps
}) {
  // ---------- Панель инструментов ----------
  function buildToolbar() {
    const bar = el('drawBar');
    if (!bar) return;
    bar.innerHTML = '';

    const btnDefs = [
      { id: 'cursor', title: 'Курсор', svg: '<path d="M6 3l12 9-5.5 1.2L15 19l-2.4 1.2-2.6-5.8L6 18z"/>' },
      { id: 'line', title: 'Линия тренда', svg: '<path d="M4 19L20 5"/><circle cx="4" cy="19" r="1.6"/><circle cx="20" cy="5" r="1.6"/>' },
      { id: 'ray', title: 'Луч', svg: '<circle cx="5" cy="18" r="1.6"/><path d="M5 18L21 4"/>' },
      { id: 'hline', title: 'Горизонтальная линия', svg: '<path d="M3 12h18"/><circle cx="12" cy="12" r="1.6"/>' },
      { id: 'fib', title: 'Ручная сетка Фибоначчи', svg: '<path d="M3 5h18M3 10h18M3 15h18M3 20h18"/><path d="M5 5v15"/>' },
      { act: 'fibSettings', title: 'Настройки ручной сетки Фибоначчи', svg: '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="10" cy="18" r="2"/>' },
      { id: 'long', title: 'Long позиция', svg: '<path d="M4 12h16"/><path d="M4 4h16v8H4z"/><path d="M12 20v-4"/>' },
      { id: 'short', title: 'Short позиция', svg: '<path d="M4 12h16"/><path d="M4 12h16v8H4z"/><path d="M12 4v4"/>' },
      { act: 'posSettings', title: 'Настройки видимости позиций Long и Short', svg: '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="14" cy="18" r="2"/>' },
      { id: 'brush', title: 'Кисть', svg: '<path d="M20 4L9.5 14.5"/><path d="M9 15c-2.5 0-4 1.5-4 3.5S3.5 21 3 21c4 0 7-1.5 7-4.5"/>' },
      { id: 'marker', title: 'Маркер', svg: '<path d="M15 4l5 5-8 8H7v-5z"/><path d="M4 21h9"/>' },
      { id: 'arrow', title: 'Стрелка', svg: '<path d="M3 18l12-12"/><path d="M15 3l6 6-6 6"/>' },
      { id: 'rect', title: 'Прямоугольник', svg: '<rect x="3" y="3" width="12" height="12" rx="1"/>' },
      { id: 'path', title: 'Ломаная линия', svg: '<polyline points="3 15 7 9 11 15 15 9 18 3"/>' },
      { id: 'text', title: 'Текст', svg: '<path d="M5 5h14M12 5v14M9 19h6"/>' },
      { sep: true },
      { act: 'undo', title: 'Отменить (Ctrl+Z)', svg: '<path d="M11 17a5 5 0 0 1-5-5"/><path d="M6 12l-3 3 3 3"/>' },
      { act: 'clear', title: 'Удалить все рисунки', svg: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>' }
    ];

    for (const def of btnDefs) {
      if (def.sep) {
        const sep = document.createElement('div');
        sep.className = 'hsep';
        bar.appendChild(sep);
        continue;
      }
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tb';
      btn.title = def.id === 'cursor' ? 'Курсор: повторный клик переключает наложенные рисунки' : def.title;
      btn.setAttribute('aria-label', def.title);
      btn.innerHTML = `<svg class="ico" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${def.svg}</svg>`;
      if (def.id) {
        btn.dataset.tool = def.id;
        btn.setAttribute('aria-pressed', def.id === ds.tool ? 'true' : 'false');
        if (def.id === ds.tool) btn.classList.add('on');
        btn.addEventListener('click', () => setTool(def.id));
      } else if (def.act) {
        btn.dataset.act = def.act;
        if (def.act === 'undo') btn.id = 'drawUndoBtn';
        btn.addEventListener('click', () => {
          if (def.act === 'undo') undo();
          else if (def.act === 'clear') clearAllWithConfirm();
          else if (def.act === 'fibSettings') openManualFibSettings();
          else if (def.act === 'posSettings') openPositionSettings();
        });
      }
      bar.appendChild(btn);
    }
    updateUndoButton();
  }

  function updateToolbar() {
    const bar = el('drawBar');
    if (!bar) return;
    for (const btn of bar.querySelectorAll('button.tb')) {
      if (btn.dataset.tool) {
        const active = btn.dataset.tool === ds.tool;
        btn.classList.toggle('on', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      }
    }
    updateUndoButton();
  }

  function updateUndoButton() {
    const btn = el('drawUndoBtn');
    if (btn) {
      const s = getSym();
      const hist = ds.histBySym[s];
      btn.disabled = !hist?.length;
    }
  }

  function styleKind(tool) { return POS_SIDES.includes(tool) ? 'position' : tool; }

  function setTool(name) {
    if (!TOOLS.includes(name)) return;
    if (name !== 'cursor' && ds.selectedId) deselect();
    // отмена черновика при смене инструмента
    if (ds.draft || ds.pathPts) {
      ds.draft = null;
      ds.pathPts = null;
      ds.lastMouse = null;
      window.requestPaint?.();
    }
    ds.tool = name;
    if (name !== 'cursor') showToolTemplates(styleKind(name)); else if (!ds.selectedId) hideProps();
    updateToolbar();
    updateCursor();
  }

  function updateCursor() {
    const wrap = getWrap();
    if (!wrap) return;
    if (ds.tool === 'cursor') {
      wrap.style.cursor = ds.drag ? (ds.drag.mode === 'handle' ? 'pointer' : 'move') : '';
    } else {
      wrap.style.cursor = 'crosshair';
    }
  }

  return { buildToolbar, updateToolbar, updateUndoButton, styleKind, setTool, updateCursor };
};
