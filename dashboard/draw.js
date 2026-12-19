// dashboard/draw.js
// Рисование поверх графика: кисть, маркер, стрелка, прямоугольник, ломаная, линия тренда, луч, горизонтальная линия, текст.
// Выделение, перенос, правка точек, панель свойств, история (undo).
// Фигуры привязаны к времени (сек, UTC) и цене. Сохранение в localStorage по символу.

(function () {
  'use strict';

  // ---------- Константы ----------
  const STORAGE_KEY = 'dalchart.draw.v1';
  const STYLE_KEY = 'dalchart.drawstyle.v1';
  const POS_VIS_KEY = 'dalchart.drawposvis.v1';
  const TOOLS = ['cursor', 'line', 'ray', 'hline', 'fib', 'brush', 'marker', 'arrow', 'rect', 'path', 'text', 'long', 'short'];
  const POS_SIDES = ['long', 'short'];
  const POS_PROFIT = '#089981';
  const POS_LOSS = '#f23645';
  const POS_FILL = 0.18;
  const DEFAULT_COLOR = '#2962ff';
  const BRUSH_W = 2;
  const MARKER_W = 14;
  const MARKER_COLOR = '#ffd600';
  const ARROW_W = 2;
  const RECT_W = 1.5;
  const RECT_FILL = 0.12;
  const PATH_W = 2;
  const LINE_W = 2;
  const TEXT_SIZE = 14;
  const MIN_DRAG_PX = 2;
  const MIN_SIZE_PX = 3;
  const HANDLE_R = 6;
  const HIT_EXTRA = 3;
  const MAX_HISTORY = 50;

  // Палитра TradingView (16 цветов) + «Свой цвет»
  const TV_PALETTE = [
    '#2962ff', '#089981', '#f23645', '#ff9800', '#ffd600', '#9c27b0',
    '#00bcd4', '#e91e63', '#4caf50', '#795548', '#607d8b', '#000000',
    '#787b86', '#b2b5be', '#ffffff', '#0d47a1'
  ];

  // Стили по умолчанию для каждого инструмента
  const DEFAULT_STYLES = {
    brush:  { color: '#2962ff', w: BRUSH_W,  dash: 'solid', alpha: 1,   fill: 0 },
    marker: { color: MARKER_COLOR, w: MARKER_W, dash: 'solid', alpha: 0.45, fill: 0 },
    arrow:  { color: DEFAULT_COLOR, w: ARROW_W,  dash: 'solid', alpha: 1,   fill: 0 },
    rect:   { color: DEFAULT_COLOR, w: RECT_W,   dash: 'solid', alpha: 1,   fill: RECT_FILL },
    path:   { color: DEFAULT_COLOR, w: PATH_W,   dash: 'solid', alpha: 1,   fill: 0 },
    line:   { color: DEFAULT_COLOR, w: LINE_W,   dash: 'solid', alpha: 1,   fill: 0 },
    fib:    { color: DEFAULT_COLOR, w: LINE_W,   dash: 'solid', alpha: 1,   fill: 0 },
    ray:    { color: DEFAULT_COLOR, w: LINE_W,   dash: 'solid', alpha: 1,   fill: 0 },
    hline:  { color: DEFAULT_COLOR, w: LINE_W,   dash: 'solid', alpha: 1,   fill: 0 },
    text:   { color: DEFAULT_COLOR, w: TEXT_SIZE, dash: 'solid', alpha: 1,   fill: 0 },
    position: { color: DEFAULT_COLOR, w: LINE_W, dash: 'solid', alpha: 1, fill: POS_FILL }
  };

  // ---------- Состояние ----------
  const ds = {
    tool: 'cursor',
    draft: null,           // {kind, pts:[{t,p}], color, w, dash, alpha, fill}
    pathPts: null,         // вершины ломаной во время рисования
    lastMouse: null,       // {x,y} для резиновой линии path
    shapesBySym: {},       // { [sym]: [shape] }
    stylesByKind: {},      // { [kind]: style }
    posVisible: { long: true, short: true }, // видимость позиций по сторонам
    histBySym: {},         // { [sym]: [snapshot] }
    selectedId: null,      // id выделенной фигуры
    propsAnchor: null,     // {id, x, y} — normalized click point for the properties panel
    drag: null,            // {mode:'move'|'handle', shape, handleIdx, start:{x,y}, origPts:[{x,y,t,p}]}
    listenersBound: false,
    propsEl: null,
    closePalette: null
  };

  // ---------- Утилиты ----------
  function getSym() { return state.sym; }
  function getCandles() { return candles(); }
  function getSeries() { return series; }
  function getChart() { return chart; }
  function getWrap() { return el('chartWrap'); }
  function getPlotWidth() { return plotWidth(getWrap().clientWidth); }
  function getPlotHeight() { return (getWrap()?.clientHeight || 0) - 26; }

  function uid() {
    return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }

  function loadShapes() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      ds.shapesBySym = raw ? JSON.parse(raw) : {};
    } catch (e) {
      ds.shapesBySym = {};
    }
    // миграция старых фигур
    for (const sym in ds.shapesBySym) {
      for (const sh of ds.shapesBySym[sym]) {
        if (!sh.id) sh.id = uid();
        if (!sh.dash) sh.dash = 'solid';
        if (sh.alpha == null) sh.alpha = sh.kind === 'marker' ? 0.45 : 1;
        if (sh.fill == null) sh.fill = sh.kind === 'rect' ? RECT_FILL : 0;
        if (sh.kind === 'text' && sh.text == null) sh.text = 'Текст';
      }
    }
    // стили
    try {
      const raw = localStorage.getItem(STYLE_KEY);
      ds.stylesByKind = raw ? JSON.parse(raw) : {};
    } catch (e) {
      ds.stylesByKind = {};
    }
    for (const k in DEFAULT_STYLES) {
      if (!ds.stylesByKind[k]) ds.stylesByKind[k] = { ...DEFAULT_STYLES[k] };
    }
    try {
      const vis = JSON.parse(localStorage.getItem(POS_VIS_KEY) || '{}');
      for (const side of POS_SIDES) ds.posVisible[side] = vis[side] !== false;
    } catch (e) { /* остаются значения по умолчанию */ }
  }

  function saveShapes() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(ds.shapesBySym));
    } catch (e) { /* ignore */ }
  }

  function saveStyles() {
    try {
      localStorage.setItem(STYLE_KEY, JSON.stringify(ds.stylesByKind));
    } catch (e) { /* ignore */ }
  }

  function isShown(shape) {
    return shape.kind !== 'position' || ds.posVisible[shape.side] !== false;
  }

  function shownShapes() { return shapes().filter(isShown); }

  function shapes() {
    const s = getSym();
    return ds.shapesBySym[s] || (ds.shapesBySym[s] = []);
  }

  function pushHistory() {
    const s = getSym();
    const arr = ds.shapesBySym[s];
    if (!arr) return;
    const hist = ds.histBySym[s] || (ds.histBySym[s] = []);
    hist.push(JSON.parse(JSON.stringify(arr)));
    if (hist.length > MAX_HISTORY) hist.shift();
    updateUndoButton();
  }

  function addShape(shape) {
    const arr = shapes();
    pushHistory();
    arr.push(shape);
    saveShapes();
    selectShape(shape.id);
  }

  function removeShape(id) {
    const arr = shapes();
    const idx = arr.findIndex(s => s.id === id);
    if (idx >= 0) {
      pushHistory();
      arr.splice(idx, 1);
      saveShapes();
      if (ds.selectedId === id) ds.selectedId = null;
      hideProps();
      window.requestPaint?.();
    }
  }

  function removeLastShape() {
    const arr = shapes();
    if (arr.length) {
      pushHistory();
      arr.pop();
      saveShapes();
      ds.selectedId = null;
      hideProps();
      window.requestPaint?.();
    }
  }

  function clearShapes() {
    const s = getSym();
    if (ds.shapesBySym[s]?.length) {
      pushHistory();
      ds.shapesBySym[s] = [];
      saveShapes();
      ds.selectedId = null;
      hideProps();
      window.requestPaint?.();
    }
  }

  function undo() {
    const s = getSym();
    const hist = ds.histBySym[s];
    if (!hist?.length) return;
    const prev = hist.pop();
    ds.shapesBySym[s] = prev;
    saveShapes();
    ds.selectedId = null;
    hideProps();
    updateUndoButton();
    window.requestPaint?.();
  }

  const { tToX, xToT, pToY, yToP, getShapeCoords, rayEnd, positionBox,
    hitTestShape, getHandles, textBox } = window.createDrawGeometry({
    getSelectedId: () => ds.selectedId, getCandles, getChart, getSeries, getPlotWidth, getPlotHeight,
    getFibLevels: () => state.manualFib.levels, HANDLE_R, HIT_EXTRA, TEXT_SIZE
  });

  const drawShape = window.createDrawRenderer({
    getSeries, pToY, textBox, getShapeCoords, rayEnd, getHandles,
    TEXT_SIZE, POS_PROFIT, POS_LOSS, POS_FILL
  });

  // --- 2. Клонирование фигуры со сдвигом в пикселях ---
  function cloneShape(shape, dxPx, dyPx) {
    const copy = JSON.parse(JSON.stringify(shape));
    copy.id = uid();
    if (!copy.pts || !copy.pts.length) return copy;

    const isHline = copy.kind === 'hline';
    for (const pt of copy.pts) {
      const x = tToX(pt.t);
      const y = pToY(pt.p);
      if (x == null || y == null) continue;
      const nx = x + dxPx;
      const ny = y + dyPx;
      const nt = xToT(nx);
      const np = yToP(ny);
      if (nt != null) pt.t = isHline ? pt.t : nt; // hline: время не меняем
      if (np != null) pt.p = np;
    }
    return copy;
  }

  // --- 3. Буфер обмена ---
  function copySelected() {
    const sym = getSym();
    const arr = ds.shapesBySym[sym] || [];
    const shape = arr.find(s => s.id === ds.selectedId);
    if (!shape) return false;
    ds.clipboard = JSON.parse(JSON.stringify(shape));
    return true;
  }

  function pasteClipboard() {
    if (!ds.clipboard) return null;
    const shape = cloneShape(ds.clipboard, 20, 20);
    addShape(shape);
    // обновить буфер для следующей вставки «лесенкой»
    ds.clipboard = JSON.parse(JSON.stringify(shape));
    return shape;
  }

  function duplicateSelected() {
    const sym = getSym();
    const arr = ds.shapesBySym[sym] || [];
    const shape = arr.find(s => s.id === ds.selectedId);
    if (!shape) return null;
    const copy = cloneShape(shape, 20, 20);
    addShape(copy);
    return copy;
  }

  // ---------- Отрисовка всего слоя ----------
  window.paintDrawingTexts = function paintDrawingTexts(ctx, W, H, fib) {
    if (!getSym()) return;
    for (const sh of shownShapes()) drawShape(ctx, sh, W, H, false, 'texts', fib);
  };

  window.paintDrawings = function paintDrawings(ctx, W, H, fib) {
    const sym = getSym();
    if (!sym) return;
    const arr = shownShapes();
    for (const sh of arr) {
      const sel = sh.id === ds.selectedId;
      drawShape(ctx, sh, W, H, sel, 'shapes', fib);
      window.rec?.('draw', { kind: sh.kind, id: sh.id, sel, label: sh.label || '' });
    }
    if (ds.draft) {
      drawShape(ctx, ds.draft, W, H, false, undefined, fib);
      window.rec?.('draw', { kind: ds.draft.kind, draft: true });
    }
    // резиновая линия для path
    if (ds.tool === 'path' && ds.pathPts && ds.pathPts.length >= 1 && ds.lastMouse) {
      const s = getSeries();
      const cs = getChart();
      if (s && cs) {
        const first = ds.pathPts[0];
        const x0 = tToX(first.t);
        const y0 = pToY(first.p);
        if (x0 != null && y0 != null) {
          ctx.save();
          ctx.strokeStyle = ds.stylesByKind.path?.color || DEFAULT_COLOR;
          ctx.lineWidth = ds.stylesByKind.path?.w || PATH_W;
          ctx.lineCap = 'round';
          ctx.lineJoin = 'round';
          ctx.setLineDash([6, 4]);
          ctx.beginPath();
          ctx.moveTo(x0, y0);
          for (let i = 1; i < ds.pathPts.length; i++) {
            const xi = tToX(ds.pathPts[i].t);
            const yi = pToY(ds.pathPts[i].p);
            if (xi != null && yi != null) ctx.lineTo(xi, yi);
          }
          ctx.lineTo(ds.lastMouse.x, ds.lastMouse.y);
          ctx.stroke();
          ctx.restore();
        }
      }
    }
    // позиция панели свойств
    updatePropsPosition();
  };

  const { buildToolbar, updateToolbar, updateUndoButton, styleKind, setTool, updateCursor } =
    window.createDrawToolbar({
      ds, el: id => el(id), getSym, getWrap, undo, clearAllWithConfirm,
      openManualFibSettings: () => openManualFibSettings(),
      openPositionSettings: () => openPositionSettings(), POS_SIDES, TOOLS, deselect,
      showToolTemplates: kind => showToolTemplates(kind), hideProps: () => hideProps()
    });

  const { applyTemplate, showToolTemplates, showProps, hideProps } = window.createDrawProps({
    ds, getWrap, DEFAULT_STYLES, saveStyles, pushHistory, saveShapes,
    state, TV_PALETTE, duplicateSelected, removeShape
  });

  const updatePropsPosition = window.createDrawPropsPosition({
    ds, shapes, getShapeCoords, textBox, getPlotWidth, getPlotHeight,
    getFibLevels: () => state.manualFib.levels, pToY, getWrap
  });

  function makePropsAnchor(id, point) {
    const W = getPlotWidth(), H = getPlotHeight();
    if (!point || W <= 0 || H <= 0) return null;
    return {
      id,
      x: Math.max(0, Math.min(1, point.x / W)),
      y: Math.max(0, Math.min(1, point.y / H))
    };
  }

  function selectShape(id, point = null) {
    ds.selectedId = id;
    ds.propsAnchor = makePropsAnchor(id, point);
    const shape = shapes().find(s => s.id === id);
    if (shape) showProps(shape);
    else hideProps();
    window.requestPaint?.();
  }

  function deselect() {
    ds.selectedId = null;
    hideProps();
    window.requestPaint?.();
  }

  const bindEvents = window.createDrawEvents({
    ds, getWrap, getPlotWidth, getPlotHeight, getSeries, getChart, getCandles,
    xToT, yToP, styleKind, DEFAULT_STYLES, uid, state, POS_SIDES, addShape,
    setTool, shownShapes, hitTestShape, pushHistory, getShapeCoords, getHandles,
    selectShape, deselect, updateCursor, tToX, pToY, MIN_DRAG_PX, saveShapes,
    MIN_SIZE_PX, makePropsAnchor, getSym, updateUndoButton, shapes, removeShape,
    undo, copySelected, pasteClipboard
  });

  function clearAllWithConfirm() {
    if (confirm('Удалить все рисунки для этого символа?')) {
      clearShapes();
    }
  }

  // ---------- Публичное API для тестов ----------
  window.DRAW = {
    get tool() { return ds.tool; },
    setTool(name) { setTool(name); },
    shapes() { return shapes(); },
    clear() { clearShapes(); },
    get selected() { return ds.selectedId; },
    select(id) { selectShape(id); },
    undo() { undo(); },
    style(kind) { return ds.stylesByKind[kind] || DEFAULT_STYLES[kind]; },
    positionVisibility() { return { ...ds.posVisible }; },
    setPositionVisibility(vis) {
      for (const side of POS_SIDES) ds.posVisible[side] = vis[side] !== false;
      try { localStorage.setItem(POS_VIS_KEY, JSON.stringify(ds.posVisible)); } catch (e) { /* ignore */ }
      const sel = shapes().find(s => s.id === ds.selectedId);
      if (sel && !isShown(sel)) deselect();
      window.requestPaint?.();
    },
    selectedFib() { return shapes().find(s => s.id === ds.selectedId && s.kind === 'fib') || null; },
    applyTemplate(kind, tpl) {
      applyTemplate(kind, tpl, shapes().find(s => s.id === ds.selectedId));
    },
    setSelectedFibLevels(levels) {
      const sh = this.selectedFib();
      if (!sh) return;
      pushHistory();
      sh.levels = JSON.parse(JSON.stringify(levels));
      saveShapes();
      window.requestPaint?.();
    }
  };

  // ---------- Инициализация ----------
  function init() {
    loadShapes();
    buildToolbar();
    bindEvents();
    updateToolbar();
    updateCursor();
    // перезагрузка при смене символа
    let lastSym = getSym();
    const origPaintDrawings = window.paintDrawings;
    const syncSym = () => {
      const sym = getSym();
      if (sym !== lastSym) {
        lastSym = sym;
        loadShapes();
        updateToolbar();
        deselect();
      }
    };
    const origTexts = window.paintDrawingTexts;
    window.paintDrawingTexts = function (ctx, W, H, fib) { syncSym(); return origTexts(ctx, W, H, fib); };
    window.paintDrawings = function (ctx, W, H, fib) { syncSym(); return origPaintDrawings(ctx, W, H, fib); };
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
