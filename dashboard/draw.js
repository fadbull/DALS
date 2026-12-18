// dashboard/draw.js
// Рисование поверх графика: кисть, маркер, стрелка, прямоугольник, ломаная, линия тренда, луч, горизонтальная линия, текст.
// Выделение, перенос, правка точек, панель свойств, история (undo).
// Фигуры привязаны к времени (сек, UTC) и цене. Сохранение в localStorage по символу.

(function () {
  'use strict';

  // ---------- Константы ----------
  const STORAGE_KEY = 'dalchart.draw.v1';
  const STYLE_KEY = 'dalchart.drawstyle.v1';
  const TOOLS = ['cursor', 'line', 'ray', 'hline', 'fib', 'brush', 'marker', 'arrow', 'rect', 'path', 'text'];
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
    text:   { color: DEFAULT_COLOR, w: TEXT_SIZE, dash: 'solid', alpha: 1,   fill: 0 }
  };

  // ---------- Состояние ----------
  const ds = {
    tool: 'cursor',
    draft: null,           // {kind, pts:[{t,p}], color, w, dash, alpha, fill}
    pathPts: null,         // вершины ломаной во время рисования
    lastMouse: null,       // {x,y} для резиновой линии path
    shapesBySym: {},       // { [sym]: [shape] }
    stylesByKind: {},      // { [kind]: style }
    histBySym: {},         // { [sym]: [snapshot] }
    selectedId: null,      // id выделенной фигуры
    drag: null,            // {mode:'move'|'handle', shape, handleIdx, start:{x,y}, origPts:[{x,y,t,p}]}
    listenersBound: false,
    propsEl: null,
    closePalette: null,
    textMeasureCtx: null   // кэш контекста для измерения текста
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

  // ---------- Координаты: время <-> X ----------
  function tToX(t) {
    const cd = getCandles();
    const cs = getChart();
    if (!cd.length || !cs) return null;
    const ts = cs.timeScale();
    const n = cd.length;
    let logical;
    if (n === 1) {
      logical = 0;
    } else {
      const step = cd[1].time - cd[0].time;
      if (t <= cd[0].time) {
        logical = (t - cd[0].time) / step;
      } else if (t >= cd[n - 1].time) {
        logical = n - 1 + (t - cd[n - 1].time) / step;
      } else {
        let lo = 0, hi = n - 2;
        while (lo <= hi) {
          const mid = (lo + hi) >> 1;
          if (cd[mid].time <= t && t < cd[mid + 1].time) { lo = mid; break; }
          if (t < cd[mid].time) hi = mid - 1;
          else lo = mid + 1;
        }
        const i = lo;
        const dt = cd[i + 1].time - cd[i].time;
        logical = i + (dt ? (t - cd[i].time) / dt : 0);
      }
    }
    // координата по времени баров графика — как xOfTime в app.js
    const i0 = Math.floor(logical);
    const x0 = i0 >= 0 && i0 < n ? ts.timeToCoordinate(cd[i0].time) : null;
    if (x0 == null || i0 + 1 >= n) return x0 != null ? x0 + (logical - i0) * (ts.logicalToCoordinate(1) - ts.logicalToCoordinate(0)) : ts.logicalToCoordinate(logical);
    const x1 = ts.timeToCoordinate(cd[i0 + 1].time);
    if (x1 == null) return x0;
    return x0 + (logical - i0) * (x1 - x0);
  }

  function xToT(x) {
    const cd = getCandles();
    const cs = getChart();
    if (!cd.length || !cs) return null;
    const ts = cs.timeScale();
    const L = ts.coordinateToLogical(x);
    const n = cd.length;
    if (n === 1) return cd[0].time;
    const step = cd[1].time - cd[0].time;
    if (L <= 0) return cd[0].time + L * step;
    if (L >= n - 1) return cd[n - 1].time + (L - (n - 1)) * step;
    const i = Math.floor(L);
    const frac = L - i;
    if (i >= n - 1) return cd[n - 1].time;
    const dt = cd[i + 1].time - cd[i].time;
    return cd[i].time + frac * dt;
  }

  // Цена <-> Y
  function pToY(p) {
    const s = getSeries();
    if (!s) return null;
    return s.priceToCoordinate(p);
  }

  function yToP(y) {
    const s = getSeries();
    if (!s) return null;
    return s.coordinateToPrice(y);
  }

  // ---------- Геометрия попадания ----------
  function distToSegment(px, py, x1, y1, x2, y2) {
    const dx = x2 - x1, dy = y2 - y1;
    const len2 = dx * dx + dy * dy;
    if (len2 === 0) return Math.hypot(px - x1, py - y1);
    let t = ((px - x1) * dx + (py - y1) * dy) / len2;
    t = Math.max(0, Math.min(1, t));
    const cx = x1 + t * dx, cy = y1 + t * dy;
    return Math.hypot(px - cx, py - cy);
  }

  function pointInRect(px, py, x, y, w, h) {
    return px >= x && px <= x + w && py >= y && py <= y + h;
  }

  function getShapeCoords(shape) {
    const coords = [];
    for (const pt of shape.pts) {
      const x = tToX(pt.t);
      const y = pToY(pt.p);
      if (x == null || y == null) return null;
      coords.push({ x, y, t: pt.t, p: pt.p });
    }
    return coords;
  }

  // Конец луча на границе области [0..W] x [0..H]
  function rayEnd(x0, y0, x1, y1, W, H) {
    const dx = x1 - x0;
    const dy = y1 - y0;
    if (dx === 0 && dy === 0) return { x: x0, y: y0 };
    let t = Infinity;
    if (dx > 0) t = Math.min(t, (W - x0) / dx);
    else if (dx < 0) t = Math.min(t, (0 - x0) / dx);
    if (dy > 0) t = Math.min(t, (H - y0) / dy);
    else if (dy < 0) t = Math.min(t, (0 - y0) / dy);
    return { x: x0 + dx * t, y: y0 + dy * t };
  }

  function hitTestShape(shape, mx, my) {
    const coords = getShapeCoords(shape);
    if (!coords || coords.length === 0) return null;
    const w = shape.w || 1;
    const tol = Math.max(HANDLE_R, w / 2 + HIT_EXTRA);
    const W = getPlotWidth();
    const H = getPlotHeight();

    // ручки (для выделенной фигуры)
    if (shape.id === ds.selectedId) {
      const handles = getHandles(shape, coords);
      for (let i = 0; i < handles.length; i++) {
        const h = handles[i];
        if (Math.hypot(mx - h.x, my - h.y) <= HANDLE_R) return { type: 'handle', index: i };
      }
    }

    const kind = shape.kind;
    if (kind === 'fib') {
      const a = coords[0], b = coords[1];
      if ([a, b].some(pt => Math.hypot(mx - pt.x, my - pt.y) <= tol)) return { type: 'body' };
      if (mx < Math.min(a.x, b.x) - tol || mx > Math.max(a.x, b.x) + tol) return null;
      for (const level of shape.levels || state.manualFib.levels) {
        if (!level.enabled) continue;
        const price = shape.pts[1].p + (shape.pts[0].p - shape.pts[1].p) * level.value;
        const y = pToY(price);
        if (y != null && Math.abs(my - y) <= tol) return { type: 'body' };
      }
      return null;
    }
    if (kind === 'rect') {
      const a = coords[0], b = coords[1];
      const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
      const ww = Math.abs(b.x - a.x), hh = Math.abs(b.y - a.y);
      if (pointInRect(mx, my, x - tol, y - tol, ww + 2 * tol, hh + 2 * tol)) return { type: 'body' };
      return null;
    }

    if (kind === 'hline') {
      const y = coords[0].y;
      if (mx >= 0 && mx <= W && Math.abs(my - y) <= tol) return { type: 'body' };
      return null;
    }

    if (kind === 'text') {
      const box = textBox(shape);
      if (box && mx >= box.x - HIT_EXTRA && mx <= box.x + box.w + HIT_EXTRA &&
                my >= box.y - HIT_EXTRA && my <= box.y + box.h + HIT_EXTRA) {
        return { type: 'body' };
      }
      return null;
    }

    // линии: brush, marker, arrow, path, line, ray
    let segs = [];
    if (kind === 'ray') {
      const end = rayEnd(coords[0].x, coords[0].y, coords[1].x, coords[1].y, W, H);
      segs.push({ x1: coords[0].x, y1: coords[0].y, x2: end.x, y2: end.y });
    } else {
      for (let i = 1; i < coords.length; i++) {
        segs.push({ x1: coords[i-1].x, y1: coords[i-1].y, x2: coords[i].x, y2: coords[i].y });
      }
    }
    for (const s of segs) {
      const d = distToSegment(mx, my, s.x1, s.y1, s.x2, s.y2);
      if (d <= tol) return { type: 'body' };
    }
    return null;
  }

  function getHandles(shape, coords) {
    const kind = shape.kind;
    const handles = [];
    if (kind === 'arrow' || kind === 'line' || kind === 'ray' || kind === 'fib') {
      handles.push({ x: coords[0].x, y: coords[0].y, idx: 0, t: coords[0].t, p: coords[0].p });
      handles.push({ x: coords[1].x, y: coords[1].y, idx: 1, t: coords[1].t, p: coords[1].p });
    } else if (kind === 'path') {
      for (let i = 0; i < coords.length; i++) {
        handles.push({ x: coords[i].x, y: coords[i].y, idx: i, t: coords[i].t, p: coords[i].p });
      }
    } else if (kind === 'rect') {
      const a = coords[0], b = coords[1];
      const x0 = Math.min(a.x, b.x), y0 = Math.min(a.y, b.y);
      const x1 = Math.max(a.x, b.x), y1 = Math.max(a.y, b.y);
      handles.push({ x: x0, y: y0, idx: 0, t: a.t, p: a.p, corner: 'tl' });
      handles.push({ x: x1, y: y0, idx: 1, t: b.t, p: a.p, corner: 'tr' });
      handles.push({ x: x0, y: y1, idx: 2, t: a.t, p: b.p, corner: 'bl' });
      handles.push({ x: x1, y: y1, idx: 3, t: b.t, p: b.p, corner: 'br' });
    } else if (kind === 'hline') {
      const c = coords[0];
      handles.push({ x: c.x, y: c.y, idx: 0, t: c.t, p: c.p });
    }
    // text — ручек нет
    return handles;
  }

  // ---------- Измерение текста ----------
  function getTextMeasureCtx() {
    if (!ds.textMeasureCtx) {
      const c = document.createElement('canvas');
      ds.textMeasureCtx = c.getContext('2d');
    }
    return ds.textMeasureCtx;
  }

  function textBox(shape) {
    const coords = getShapeCoords(shape);
    if (!coords || !coords.length) return null;
    const ctx = getTextMeasureCtx();
    const size = shape.w || TEXT_SIZE;
    ctx.font = `${size}px system-ui, sans-serif`;
    const lines = (shape.text || '').split('\n');
    let maxW = 0;
    for (const line of lines) {
      const m = ctx.measureText(line);
      if (m.width > maxW) maxW = m.width;
    }
    const lineH = size * 1.25;
    const h = lines.length * lineH;
    return { x: coords[0].x, y: coords[0].y, w: maxW, h };
  }

  // ---------- Рисование фигур ----------
  function setLineDash(ctx, dash, w) {
    if (dash === 'dash') ctx.setLineDash([3 * w + 4, 2 * w + 3]);
    else if (dash === 'dot') ctx.setLineDash([w, 2 * w + 2]);
    else ctx.setLineDash([]);
  }

  // Текстовые части фигуры (цена hline, надпись text, подпись) — отдельный проход,
  // чтобы app.js мог рисовать их ПОД свечами: phase 'texts' — только они, 'shapes' — всё остальное.
  function drawTextParts(ctx, shape, coords, W, fib) {
    const { kind, color, alpha } = shape;
    if (kind === 'hline') {
      const s = getSeries();
      if (s) {
        const y = coords[0].y;
        const p = coords[0].p;
        const fmt = s.priceFormatter ? s.priceFormatter().format(p) : p.toFixed(2);
        const fs = 11;
        ctx.save();
        ctx.font = `${fs}px system-ui, sans-serif`;
        const tw = ctx.measureText(fmt).width;
        const pad = 4;
        const rx = W - tw - pad * 2;
        const ry = y - fs / 2 - 2;
        ctx.fillStyle = color;
        ctx.globalAlpha = 1;
        ctx.fillRect(rx, ry, tw + pad * 2, fs + 4);
        ctx.fillStyle = '#fff';
        ctx.fillText(fmt, rx + pad, y + fs / 2 - 1);
        ctx.restore();
      }
    } else if (kind === 'fib') {
      ctx.save();
      ctx.font = '11px system-ui, sans-serif';
      ctx.textBaseline = 'bottom'; ctx.textAlign = 'left'; ctx.fillStyle = color;
      ctx.globalAlpha = alpha != null ? alpha : 1;
      for (const level of shape.levels || fib.levels) {
        if (!level.enabled) continue;
        const price = shape.pts[1].p + (shape.pts[0].p - shape.pts[1].p) * level.value;
        const y = pToY(price);
        if (y == null || !Number.isFinite(y)) continue;
        const formatter = getSeries().priceFormatter();
        ctx.fillText(`${level.value} (${formatter.format(price)})`, Math.min(coords[0].x, coords[1].x) + 3, y - 2);
      }
      ctx.restore();
    } else if (kind === 'text') {
      const box = textBox(shape);
      if (!box) return;
      const size = shape.w || TEXT_SIZE;
      ctx.save();
      ctx.font = `${size}px system-ui, sans-serif`;
      ctx.textBaseline = 'top';
      ctx.fillStyle = color;
      ctx.globalAlpha = alpha != null ? alpha : 1;
      const lines = (shape.text || '').split('\n');
      const lineH = size * 1.25;
      for (let i = 0; i < lines.length; i++) {
        ctx.fillText(lines[i], box.x, box.y + i * lineH);
      }
      ctx.restore();
    }
    drawLabel(ctx, shape, coords, W);
  }

  function drawShape(ctx, shape, W, H, isSelected, phase, fib) {
    const { kind, pts, color, w, dash, alpha, fill } = shape;
    if (!pts || pts.length === 0) return;
    const coords = getShapeCoords(shape);
    if (!coords) return;
    if (phase === 'texts') { drawTextParts(ctx, shape, coords, W, fib); return; }

    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = w;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha = alpha != null ? alpha : 1;
    setLineDash(ctx, dash, w);

    if (kind === 'brush' || kind === 'marker') {
      ctx.beginPath();
      ctx.moveTo(coords[0].x, coords[0].y);
      for (let i = 1; i < coords.length; i++) ctx.lineTo(coords[i].x, coords[i].y);
      ctx.stroke();
    } else if (kind === 'arrow') {
      const a = coords[0], b = coords[1];
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
      // наконечник
      const ang = Math.atan2(b.y - a.y, b.x - a.x);
      const headLen = 8 + 2 * w;
      const hx = b.x - headLen * Math.cos(ang);
      const hy = b.y - headLen * Math.sin(ang);
      const ah = headLen * 0.6;
      ctx.beginPath();
      ctx.moveTo(b.x, b.y);
      ctx.lineTo(hx + ah * Math.sin(ang), hy - ah * Math.cos(ang));
      ctx.lineTo(hx - ah * Math.sin(ang), hy + ah * Math.cos(ang));
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.globalAlpha = alpha != null ? alpha : 1;
      ctx.fill();
    } else if (kind === 'rect') {
      const a = coords[0], b = coords[1];
      const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
      const ww = Math.abs(b.x - a.x), hh = Math.abs(b.y - a.y);
      if (fill > 0) {
        ctx.fillStyle = color;
        ctx.globalAlpha = fill;
        ctx.fillRect(x, y, ww, hh);
        ctx.globalAlpha = alpha != null ? alpha : 1;
      }
      ctx.strokeRect(x, y, ww, hh);
    } else if (kind === 'path') {
      ctx.beginPath();
      ctx.moveTo(coords[0].x, coords[0].y);
      for (let i = 1; i < coords.length; i++) ctx.lineTo(coords[i].x, coords[i].y);
      ctx.stroke();
    } else if (kind === 'fib') {
      for (const level of shape.levels || fib.levels) {
        if (!level.enabled) continue;
        const price = pts[1].p + (pts[0].p - pts[1].p) * level.value;
        const y = pToY(price);
        if (y == null || !Number.isFinite(y)) continue;
        ctx.beginPath(); ctx.moveTo(coords[0].x, y); ctx.lineTo(coords[1].x, y); ctx.stroke();
        if (phase === 'shapes') window.rec?.('manualFib', {id:shape.id, level:level.value, price, y});
      }
    } else if (kind === 'line') {
      const a = coords[0], b = coords[1];
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    } else if (kind === 'ray') {
      const a = coords[0], b = coords[1];
      const end = rayEnd(a.x, a.y, b.x, b.y, W, H);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(end.x, end.y);
      ctx.stroke();
    } else if (kind === 'hline') {
      const y = coords[0].y;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
      ctx.stroke();
    }
    ctx.restore();
    if (phase !== 'shapes') drawTextParts(ctx, shape, coords, W, fib);

    // ручки выделенной фигуры
    if (isSelected) {
      const handles = getHandles(shape, coords);
      for (const h of handles) {
        ctx.save();
        ctx.beginPath();
        ctx.arc(h.x, h.y, 4.5, 0, Math.PI * 2);
        ctx.fillStyle = '#fff';
        ctx.fill();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.restore();
      }
      // рамка для brush/marker/text
      if (kind === 'brush' || kind === 'marker' || kind === 'text') {
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        if (kind === 'text') {
          const box = textBox(shape);
          if (box) {
            minX = box.x; minY = box.y; maxX = box.x + box.w; maxY = box.y + box.h;
          }
        } else {
          for (const c of coords) {
            minX = Math.min(minX, c.x); maxX = Math.max(maxX, c.x);
            minY = Math.min(minY, c.y); maxY = Math.max(maxY, c.y);
          }
        }
        if (minX !== Infinity) {
          ctx.save();
          ctx.strokeStyle = color;
          ctx.lineWidth = 1;
          ctx.setLineDash([4, 4]);
          ctx.strokeRect(minX - 2, minY - 2, maxX - minX + 4, maxY - minY + 4);
          ctx.restore();
        }
      }
    }
  }

  // --- 1. Подпись к фигуре ---
  function drawLabel(ctx, shape, coords, W) {
    if (!shape || !shape.label || shape.kind === 'text') return;
    if (!coords || coords.length === 0) return;

    const label = String(shape.label);
    const color = shape.color || '#2962ff';
    const w = shape.w || 1;

    ctx.save();
    ctx.font = '12px system-ui, sans-serif';
    ctx.fillStyle = color;
    ctx.globalAlpha = 1;
    ctx.setLineDash([]);
    ctx.textBaseline = 'bottom';
    ctx.textAlign = 'left';

    const metrics = ctx.measureText(label);
    const tw = metrics.width;
    const th = 15; // высота строки ~1.25 * 12
    const pad = 3;

    let lx, ly, align = 'left', baseline = 'bottom';

    switch (shape.kind) {
      case 'line':
      case 'arrow':
      case 'fib':
      case 'ray': {
        const a = coords[0], b = coords[1];
        lx = (a.x + b.x) / 2;
        ly = (a.y + b.y) / 2 - 6;
        align = 'center';
        baseline = 'bottom';
        break;
      }
      case 'hline': {
        lx = 8;
        ly = coords[0].y - 4;
        align = 'left';
        baseline = 'bottom';
        break;
      }
      case 'rect': {
        const a = coords[0], b = coords[1];
        lx = Math.min(a.x, b.x) + 6;
        ly = Math.min(a.y, b.y) + 6;
        align = 'left';
        baseline = 'top';
        break;
      }
      case 'brush':
      case 'marker':
      case 'path': {
        // самая верхняя точка (минимальный y)
        let top = coords[0];
        for (const c of coords) if (c.y < top.y) top = c;
        lx = top.x;
        ly = top.y - 6 - (shape.kind === 'marker' ? w / 2 : 0);
        align = 'left';
        baseline = 'bottom';
        break;
      }
      default:
        ctx.restore();
        return;
    }

    ctx.textAlign = align;
    ctx.textBaseline = baseline;

    // подложка
    const bx = align === 'center' ? lx - tw / 2 - pad : lx - pad;
    const by = baseline === 'top' ? ly - pad : ly - th - pad;
    ctx.fillStyle = 'rgba(255,255,255,0.8)';
    ctx.fillRect(bx, by, tw + pad * 2, th + pad * 2);

    // текст
    ctx.fillStyle = color;
    ctx.fillText(label, lx, ly);
    ctx.restore();
  }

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
    for (const sh of shapes()) drawShape(ctx, sh, W, H, false, 'texts', fib);
  };

  window.paintDrawings = function paintDrawings(ctx, W, H, fib) {
    const sym = getSym();
    if (!sym) return;
    const arr = shapes();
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
    if (name !== 'cursor') showToolTemplates(name); else if (!ds.selectedId) hideProps();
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

  // ---------- Панель свойств ----------
  function injectPropsStyles() {
    if (document.getElementById('drawPropsCss')) return;
    const style = document.createElement('style');
    style.id = 'drawPropsCss';
    style.textContent = `
      #drawProps {
        position: absolute;
        z-index: 9;
        display: none;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px;
        padding: 4px 8px;
        background: var(--panel, #fff);
        border: 1px solid var(--line, #e0e0e0);
        border-radius: 6px;
        box-shadow: 0 2px 8px rgba(0,0,0,.15);
        font: 12px/1.4 system-ui, sans-serif;
        color: var(--text, #111);
        min-width: 220px;
        max-width: 360px;
      }
      #drawProps .prop-group { display: flex; align-items: center; gap: 4px; }
      #drawProps label { font-size: 11px; color: var(--muted, #666); white-space: nowrap; }
      #drawProps select, #drawProps input[type=range], #drawProps textarea { font-size: 11px; }
      #drawProps .color-swatch {
        width: 20px; height: 20px; border: 1px solid var(--line, #ccc); border-radius: 3px; cursor: pointer; flex-shrink: 0;
      }
      #drawProps .palette {
        position: absolute; z-index: 10; display: grid; grid-template-columns: repeat(8, 22px); gap: 4px;
        padding: 6px; background: var(--panel, #fff); border: 1px solid var(--line, #ccc); border-radius: 6px;
        box-shadow: 0 2px 8px rgba(0,0,0,.15);
      }
      #drawProps .palette button { width: 22px; height: 22px; border: 2px solid transparent; border-radius: 3px; cursor: pointer; padding: 0; }
      #drawProps .palette button:hover { border-color: var(--accent, #2962ff); transform: scale(1.1); }
      #drawProps .palette .custom { display: flex; align-items: center; gap: 4px; grid-column: span 8; padding-top: 4px; border-top: 1px solid var(--line, #ccc); }
      #drawProps .palette input[type=color] { width: 28px; height: 22px; border: none; border-radius: 3px; cursor: pointer; }
      #drawProps button.icon-btn { background: none; border: none; padding: 4px; cursor: pointer; border-radius: 3px; display: flex; align-items: center; justify-content: center; }
      #drawProps button.icon-btn:hover { background: var(--hover, #f0f0f0); }
      #drawProps button.icon-btn svg { width: 16px; height: 16px; stroke: currentColor; }
      #drawProps textarea { min-width: 120px; max-width: 260px; min-height: 40px; resize: both; padding: 2px 4px; border: 1px solid var(--line, #ccc); border-radius: 3px; }
    `;
    document.head.appendChild(style);
  }

  function createPropsPanel() {
    injectPropsStyles();
    const wrap = getWrap();
    if (!wrap) return;
    const div = document.createElement('div');
    div.id = 'drawProps';
    div.addEventListener('mousedown', e => e.stopPropagation());
    div.addEventListener('click', e => e.stopPropagation());
    wrap.appendChild(div);
    ds.propsEl = div;
  }

  function styleSnapshot(src) {
    return { color: src.color, w: src.w, dash: src.dash, alpha: src.alpha != null ? src.alpha : 1, fill: src.fill != null ? src.fill : 0 };
  }

  // Шаблон копируется в владельцев «вида для новых фигур» (stylesByKind, state.manualFib) и в выбранную фигуру
  function applyTemplate(kind, tpl, shape) {
    if (!tpl) return;
    ds.stylesByKind[kind] = { ...DEFAULT_STYLES[kind], ...tpl.style };
    saveStyles();
    if (tpl.levels) window.setManualFibLevels?.(tpl.levels);
    if (shape && shape.kind === kind) {
      pushHistory();
      Object.assign(shape, tpl.style);
      if (tpl.levels) shape.levels = JSON.parse(JSON.stringify(tpl.levels));
      saveShapes();
      showProps(shape);
    }
    window.requestPaint?.();
  }

  function mountTemplatePicker(container, kind, shape) {
    window.DrawTemplates.mountPicker(container, kind, {
      getSnapshot: () => ({
        style: styleSnapshot(shape || ds.stylesByKind[kind] || DEFAULT_STYLES[kind]),
        levels: kind === 'fib' ? JSON.parse(JSON.stringify(shape?.levels || state.manualFib.levels)) : undefined
      }),
      onApply: tpl => applyTemplate(kind, tpl, shape)
    });
  }

  // Панель выбора шаблона при активном инструменте рисования, до создания фигуры
  function showToolTemplates(kind) {
    if (!window.DrawTemplates) return;
    applyTemplate(kind, window.DrawTemplates.active(kind), null);
    if (!ds.propsEl) createPropsPanel();
    const el = ds.propsEl;
    if (!el) return;
    el.innerHTML = '';
    const box = document.createElement('div');
    box.className = 'prop-group';
    box.dataset.tplBox = kind;
    el.appendChild(box);
    mountTemplatePicker(box, kind, null);
    el.style.display = 'flex';
    el.style.left = '8px';
    el.style.top = '8px';
  }

  function showProps(shape) {
    if (!ds.propsEl) createPropsPanel();
    const el = ds.propsEl;
    const style = ds.stylesByKind[shape.kind] || DEFAULT_STYLES[shape.kind];
    const isRect = shape.kind === 'rect';
    const isMarker = shape.kind === 'marker';
    const isText = shape.kind === 'text';

    // Цвет
    const colorHtml = `
      <div class="prop-group">
        <label>Цвет</label>
        <div class="color-swatch" id="propColorSwatch" style="background:${shape.color}" title="Выбрать цвет"></div>
        <div class="palette" id="propPalette" style="display:none"></div>
      </div>`;

    // Толщина / Размер
    let widthHtml = '';
    if (isText) {
      const sizes = [10, 12, 14, 16, 20, 24, 28, 36];
      const opts = sizes.map(s => `<option value="${s}"${s === shape.w ? ' selected' : ''}>${s} px</option>`).join('');
      widthHtml = `<div class="prop-group"><label>Размер</label><select id="propSize">${opts}</select></div>`;
    } else if (isMarker) {
      const widths = [8, 14, 20, 28];
      const opts = widths.map(w => `<option value="${w}"${w === shape.w ? ' selected' : ''}>${w} px</option>`).join('');
      widthHtml = `<div class="prop-group"><label>Толщина</label><select id="propWidth">${opts}</select></div>`;
    } else {
      const widths = [1, 2, 3, 4];
      const opts = widths.map(w => `<option value="${w}"${w === shape.w ? ' selected' : ''}>${w} px</option>`).join('');
      widthHtml = `<div class="prop-group"><label>Толщина</label><select id="propWidth">${opts}</select></div>`;
    }

    // Стиль линии
    let dashHtml = '';
    if (!isMarker && !isText) {
      const dashOpts = ['solid', 'dash', 'dot'].map(d => `<option value="${d}"${d === shape.dash ? ' selected' : ''}>${d === 'solid' ? 'Сплошная' : d === 'dash' ? 'Штрих' : 'Точки'}</option>`).join('');
      dashHtml = `<div class="prop-group"><label>Стиль</label><select id="propDash">${dashOpts}</select></div>`;
    }

    // Заливка
    let fillHtml = '';
    if (isRect) {
      const fillOpts = [0, 12, 25, 40, 60].map(v => `<option value="${v/100}"${Math.abs(v/100 - shape.fill) < 0.001 ? ' selected' : ''}>${v}%</option>`).join('');
      fillHtml = `<div class="prop-group"><label>Заливка</label><select id="propFill">${fillOpts}</select></div>`;
    }

    // Текст
    let textHtml = '';
    if (isText) {
      textHtml = `<div class="prop-group" style="flex-basis:100%"><textarea id="propText" rows="2" placeholder="Текст"></textarea></div>`;
    }

    // Прозрачность линии
    const alphaPct = Math.round((shape.alpha != null ? shape.alpha : 1) * 100);
    const alphaHtml = `<div class="prop-group"><label>Прозрачность</label><input type="range" id="propAlpha" min="10" max="100" value="${alphaPct}" style="width:80px"><span id="propAlphaVal">${alphaPct}%</span></div>`;

    // Удалить
    const delHtml = `<div class="prop-group" style="margin-left:auto"><button class="icon-btn" id="propDel" title="Удалить" aria-label="Удалить"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></button></div>`;

    const labelHtml = isText ? '' : `<div class="prop-group" style="flex-basis:100%"><input id="propLabel" type="text" placeholder="Подпись" style="width:100%;font-size:11px;padding:2px 4px;border:1px solid var(--line,#ccc);border-radius:3px"></div>`;
    const copyHtml = `<div class="prop-group"><button class="icon-btn" id="propCopy" title="Копия (Ctrl+C, Ctrl+V)" aria-label="Копия"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg></button></div>`;
    el.innerHTML = colorHtml + widthHtml + dashHtml + fillHtml + textHtml + labelHtml + alphaHtml + copyHtml + delHtml;
    if (window.DrawTemplates) {
      const tplBox = document.createElement('div');
      tplBox.className = 'prop-group';
      tplBox.style.flexBasis = '100%';
      tplBox.dataset.tplBox = shape.kind;
      el.appendChild(tplBox);
      mountTemplatePicker(tplBox, shape.kind, shape);
    }
    el.style.display = 'flex';

    // Палитра
    const swatch = el.querySelector('#propColorSwatch');
    const palette = el.querySelector('#propPalette');
    let paletteOpen = false;

    function buildPalette() {
      palette.innerHTML = '';
      for (const c of TV_PALETTE) {
        const btn = document.createElement('button');
        btn.style.background = c;
        btn.title = c;
        btn.setAttribute('aria-label', c);
        if (c === '#ffffff') btn.style.border = '1px solid var(--line, #ccc)';
        btn.addEventListener('click', () => applyColor(c));
        palette.appendChild(btn);
      }
      const custom = document.createElement('div');
      custom.className = 'custom';
      custom.innerHTML = `<label style="font-size:11px">Свой:</label><input type="color" id="propCustomColor" value="${shape.color}">`;
      palette.appendChild(custom);
      const customInput = custom.querySelector('#propCustomColor');
      customInput.addEventListener('input', e => applyColor(e.target.value));
      customInput.addEventListener('change', e => applyColor(e.target.value));
    }

    function applyColor(c) {
      pushHistory();
      shape.color = c;
      ds.stylesByKind[shape.kind].color = c;
      saveStyles();
      saveShapes();
      swatch.style.background = c;
      paletteOpen = false;
      palette.style.display = 'none';
      window.requestPaint?.();
    }

    swatch.addEventListener('click', e => {
      e.stopPropagation();
      if (!paletteOpen) {
        buildPalette();
        palette.style.display = 'grid';
        // палитра лежит внутри панели — координаты от панели, не от графика
        const rect = swatch.getBoundingClientRect();
        const pRect = el.getBoundingClientRect();
        const wrapRect = getWrap().getBoundingClientRect();
        palette.style.left = (rect.left - pRect.left) + 'px';
        const below = rect.bottom - pRect.top + 4;
        const fitsBelow = rect.bottom + 4 + palette.offsetHeight <= wrapRect.bottom;
        palette.style.top = (fitsBelow ? below : rect.top - pRect.top - 4 - palette.offsetHeight) + 'px';
        paletteOpen = true;
      } else {
        palette.style.display = 'none';
        paletteOpen = false;
      }
    });

    if (ds.closePalette) document.removeEventListener('click', ds.closePalette);
    ds.closePalette = closePalette;
    document.addEventListener('click', closePalette);
    function closePalette(e) {
      if (paletteOpen && !palette.contains(e.target) && e.target !== swatch) {
        palette.style.display = 'none';
        paletteOpen = false;
      }
    }

    // Толщина / Размер
    const widthSel = el.querySelector('#propWidth');
    const sizeSel = el.querySelector('#propSize');
    const changeWidth = e => {
      pushHistory();
      const val = parseInt(e.target.value, 10);
      shape.w = val;
      ds.stylesByKind[shape.kind].w = val;
      saveStyles();
      saveShapes();
      window.requestPaint?.();
    };
    widthSel?.addEventListener('change', changeWidth);
    sizeSel?.addEventListener('change', changeWidth);

    // Стиль линии
    el.querySelector('#propDash')?.addEventListener('change', e => {
      pushHistory();
      shape.dash = e.target.value;
      ds.stylesByKind[shape.kind].dash = shape.dash;
      saveStyles();
      saveShapes();
      window.requestPaint?.();
    });

    // Заливка
    el.querySelector('#propFill')?.addEventListener('change', e => {
      pushHistory();
      shape.fill = parseFloat(e.target.value);
      ds.stylesByKind[shape.kind].fill = shape.fill;
      saveStyles();
      saveShapes();
      window.requestPaint?.();
    });

    // Текст
    const textArea = el.querySelector('#propText');
    if (textArea) textArea.value = shape.text || '';
    let textHistoryPushed = false;
    textArea?.addEventListener('focus', () => {
      textHistoryPushed = false;
      textArea.select();
    });
    textArea?.addEventListener('input', e => {
      if (!textHistoryPushed) {
        pushHistory();
        textHistoryPushed = true;
      }
      shape.text = e.target.value;
      saveShapes();
      window.requestPaint?.();
    });
    textArea?.addEventListener('blur', e => {
      if (shape.text === '') {
        removeShape(shape.id);
      }
    });

    // Подпись (у всех, кроме текста): снимок истории — один раз за фокус
    const labelIn = el.querySelector('#propLabel');
    if (labelIn) labelIn.value = shape.label || '';
    let labelHistoryPushed = false;
    labelIn?.addEventListener('focus', () => { labelHistoryPushed = false; });
    labelIn?.addEventListener('input', e => {
      if (!labelHistoryPushed) { pushHistory(); labelHistoryPushed = true; }
      shape.label = e.target.value;
      saveShapes();
      window.requestPaint?.();
    });
    el.querySelector('#propCopy')?.addEventListener('click', () => duplicateSelected());

    // Альфа
    const alphaIn = el.querySelector('#propAlpha');
    const alphaVal = el.querySelector('#propAlphaVal');
    alphaIn?.addEventListener('input', e => {
      alphaVal.textContent = e.target.value + '%';
    });
    alphaIn?.addEventListener('change', e => {
      pushHistory();
      shape.alpha = parseInt(e.target.value, 10) / 100;
      ds.stylesByKind[shape.kind].alpha = shape.alpha;
      saveStyles();
      saveShapes();
      window.requestPaint?.();
    });

    // Удалить
    el.querySelector('#propDel')?.addEventListener('click', () => {
      removeShape(shape.id);
      hideProps();
    });
  }

  function hideProps() {
    if (ds.propsEl) ds.propsEl.style.display = 'none';
  }

  function updatePropsPosition() {
    if (!ds.propsEl || ds.propsEl.style.display === 'none' || !ds.selectedId) return;
    const shape = shapes().find(s => s.id === ds.selectedId);
    if (!shape) return;
    const coords = getShapeCoords(shape);
    if (!coords) return;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    if (shape.kind === 'text') {
      const box = textBox(shape);
      if (box) {
        minX = box.x; minY = box.y; maxX = box.x + box.w; maxY = box.y + box.h;
      }
    } else {
      for (const c of coords) {
        minX = Math.min(minX, c.x); maxX = Math.max(maxX, c.x);
        minY = Math.min(minY, c.y); maxY = Math.max(maxY, c.y);
      }
    }
    const W = getPlotWidth();
    const H = getPlotHeight();
    const panel = ds.propsEl;
    const panelH = panel.offsetHeight || 44;
    let left = Math.min(maxX, W - panel.offsetWidth - 4);
    left = Math.max(4, left);
    let top = minY - panelH - 4;
    if (top < 4) top = maxY + 4;
    top = Math.min(top, H - panelH - 4);
    panel.style.left = left + 'px';
    panel.style.top = top + 'px';
  }

  function selectShape(id) {
    ds.selectedId = id;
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

  function isControlTarget(target) {
    return target.closest?.('#drawProps, button, input, select, textarea, a, [role="button"]');
  }

  // ---------- События мыши ----------
  function onMouseDown(e) {
    if (e.button !== 0) return;
    if (isControlTarget(e.target)) return;
    const wrap = getWrap();
    if (!wrap) return;
    const rect = wrap.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const W = getPlotWidth();
    const H = getPlotHeight();
    if (x < 0 || x > W || y < 0 || y > H) return;
    if (!getSeries() || !getChart() || !getCandles().length) return;

    if (ds.tool !== 'cursor') {
      // Режим рисования
      e.preventDefault();
      e.stopPropagation();
      const t = xToT(x);
      const p = yToP(y);
      if (t == null || p == null) return;

      const style = ds.stylesByKind[ds.tool] || DEFAULT_STYLES[ds.tool];
      if (ds.tool === 'brush' || ds.tool === 'marker') {
        ds.draft = {
          kind: ds.tool,
          pts: [{ t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        };
      } else if (ds.tool === 'arrow' || ds.tool === 'rect' || ds.tool === 'line' || ds.tool === 'ray' || ds.tool === 'fib') {
        ds.draft = {
          kind: ds.tool,
          pts: [{ t, p }, { t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        };
        if (ds.tool === 'fib') ds.draft.levels = JSON.parse(JSON.stringify(state.manualFib.levels));
      } else if (ds.tool === 'path') {
        if (!ds.pathPts) ds.pathPts = [];
        ds.pathPts.push({ t, p });
      } else if (ds.tool === 'hline') {
        // один клик — сразу фигура
        addShape({
          kind: 'hline',
          pts: [{ t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        });
        setTool('cursor');
      } else if (ds.tool === 'text') {
        // один клик — сразу фигура
        const newShape = {
          kind: 'text',
          pts: [{ t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          text: 'Текст',
          id: uid()
        };
        addShape(newShape);
        setTool('cursor');
        // фокус на textarea в панели свойств
        setTimeout(() => {
          const ta = document.getElementById('propText');
          if (ta) { ta.focus(); ta.select(); }
        }, 0);
      }
      ds.lastMouse = { x, y };
      window.requestPaint?.();
      return;
    }

    // Режим курсора: попадание в фигуру
    const arr = shapes();
    const hits = [];
    for (let i = arr.length - 1; i >= 0; i--) {
      const info = hitTestShape(arr[i], x, y);
      if (info) hits.push({ shape: arr[i], info });
    }
    const selectedHit = hits.find(hit => hit.shape.id === ds.selectedId);
    const hit = selectedHit || hits[0];
    const hitShape = hit?.shape, hitInfo = hit?.info;

    if (hitShape) {
      e.preventDefault();
      e.stopPropagation();
      if (hitInfo.type === 'handle') {
        // тянуть ручку
        pushHistory();
        if (hitShape.kind === 'rect') {
          const [a, b] = hitShape.pts;
          hitShape.pts = [{ t: Math.min(a.t, b.t), p: Math.max(a.p, b.p) }, { t: Math.max(a.t, b.t), p: Math.min(a.p, b.p) }];
        }
        const coords = getShapeCoords(hitShape);
        const handles = getHandles(hitShape, coords);
        const handle = handles[hitInfo.index];
        ds.drag = {
          mode: 'handle',
          shape: hitShape,
          handleIdx: hitInfo.index,
          handleCorner: handle.corner,
          start: { x, y },
          origPts: hitShape.pts.map((pt, i) => {
            const c = coords[i];
            return { t: pt.t, p: pt.p, x: c?.x, y: c?.y };
          })
        };
        selectShape(hitShape.id);
      } else {
        // тянуть фигуру целиком
        pushHistory();
        const coords = getShapeCoords(hitShape);
        ds.drag = {
          mode: 'move',
          shape: hitShape,
          start: { x, y },
          origPts: hitShape.pts.map((pt, i) => {
            const c = coords[i];
            return { t: pt.t, p: pt.p, x: c?.x, y: c?.y };
          })
        };
        selectShape(hitShape.id);
      }
      if (selectedHit && hits.length > 1) ds.drag.cycleIds = hits.map(hit => hit.shape.id);
      updateCursor();
    } else {
      // мимо — снять выделение, НЕ гасить событие (пусть уйдёт в график)
      if (ds.selectedId) {
        deselect();
      }
      // не preventDefault, не stopPropagation
    }
  }

  function onMouseMove(e) {
    const wrap = getWrap();
    if (!wrap) return;
    const rect = wrap.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const W = getPlotWidth();
    const H = getPlotHeight();
    if (x < 0 || x > W || y < 0 || y > H) {
      ds.lastMouse = null;
      if (ds.tool === 'cursor' && !ds.drag) updateCursor();
      window.requestPaint?.();
      return;
    }
    ds.lastMouse = { x, y };

    if (ds.tool !== 'cursor') {
      // Рисование
      if (!ds.draft && !ds.pathPts) return;
      if (!getSeries() || !getChart() || !getCandles().length) return;
      const t = xToT(x);
      const p = yToP(y);
      if (t == null || p == null) return;

      if (ds.tool === 'brush' || ds.tool === 'marker') {
        const last = ds.draft.pts[ds.draft.pts.length - 1];
        const lx = tToX(last.t), ly = pToY(last.p);
        if (lx != null && ly != null) {
          const dx = x - lx, dy = y - ly;
          if (dx * dx + dy * dy >= MIN_DRAG_PX * MIN_DRAG_PX) {
            ds.draft.pts.push({ t, p });
          }
        }
      } else if (ds.tool === 'arrow' || ds.tool === 'rect' || ds.tool === 'line' || ds.tool === 'ray' || ds.tool === 'fib') {
        ds.draft.pts[1] = { t, p };
      }
      window.requestPaint?.();
      return;
    }

    // Курсор: перетаскивание
    if (ds.drag) {
      e.preventDefault();
      e.stopPropagation();
      const dx = x - ds.drag.start.x;
      const dy = y - ds.drag.start.y;
      if (!dx && !dy) return;
      ds.drag.moved = true;
      const shape = ds.drag.shape;
      const s = getSeries();
      const cs = getChart();
      if (!s || !cs) return;

      if (ds.drag.mode === 'move') {
        // сдвиг всех точек
        const newPts = ds.drag.origPts.map(op => {
          const nx = op.x + dx;
          const ny = op.y + dy;
          return { t: xToT(nx), p: yToP(ny) };
        });
        // горизонтальная линия при переносе меняет только цену
        if (shape.kind === 'hline') {
          for (let i = 0; i < newPts.length; i++) {
            newPts[i].t = ds.drag.origPts[i].t;
          }
        }
        shape.pts = newPts;
      } else if (ds.drag.mode === 'handle') {
        const idx = ds.drag.handleIdx;
        const kind = shape.kind;
        const orig = ds.drag.origPts;
        if (kind === 'arrow' || kind === 'line' || kind === 'ray' || kind === 'path' || kind === 'fib') {
          const nx = orig[idx].x + dx;
          const ny = orig[idx].y + dy;
          shape.pts[idx] = { t: xToT(nx), p: yToP(ny) };
        } else if (kind === 'rect') {
          const corner = ds.drag.handleCorner;
          const p0 = orig[0], p1 = orig[1];
          let nt0 = p0.t, np0 = p0.p, nt1 = p1.t, np1 = p1.p;
          if (corner === 'tl') {
            nt0 = xToT(p0.x + dx); np0 = yToP(p0.y + dy);
          } else if (corner === 'tr') {
            nt1 = xToT(p1.x + dx); np0 = yToP(p0.y + dy);
          } else if (corner === 'bl') {
            nt0 = xToT(p0.x + dx); np1 = yToP(p1.y + dy);
          } else if (corner === 'br') {
            nt1 = xToT(p1.x + dx); np1 = yToP(p1.y + dy);
          }
          shape.pts[0] = { t: nt0, p: np0 };
          shape.pts[1] = { t: nt1, p: np1 };
        } else if (kind === 'hline') {
          // только цена
          const ny = orig[0].y + dy;
          shape.pts[0] = { t: orig[0].t, p: yToP(ny) };
        }
      }
      saveShapes();
      window.requestPaint?.();
      return;
    }

    // Наведение в режиме курсора
    const arr = shapes();
    let hoverHandle = false, hoverBody = false;
    for (let i = arr.length - 1; i >= 0; i--) {
      const info = hitTestShape(arr[i], x, y);
      if (info) {
        if (info.type === 'handle') { hoverHandle = true; break; }
        hoverBody = true;
      }
    }
    wrap.style.cursor = hoverHandle ? 'pointer' : (hoverBody ? 'move' : '');
  }

  function onMouseUp(e) {
    if (e.button !== 0) return;
    if (ds.tool !== 'cursor') {
      if (isControlTarget(e.target) && !ds.draft) return;
      const wrap = getWrap();
      if (!wrap) return;
      const rect = wrap.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const W = getPlotWidth();
      const H = getPlotHeight();
      if (x < 0 || x > W || y < 0 || y > H) {
        cancelDraft();
        return;
      }

      if (ds.tool === 'brush' || ds.tool === 'marker') {
        if (ds.draft && ds.draft.pts.length >= 2) {
          addShape(ds.draft);
        } else {
          ds.draft = null;
        }
        setTool('cursor');
      } else if (ds.tool === 'arrow' || ds.tool === 'rect' || ds.tool === 'line' || ds.tool === 'ray' || ds.tool === 'fib') {
        if (ds.draft) {
          const a = ds.draft.pts[0], b = ds.draft.pts[1];
          const xa = tToX(a.t), ya = pToY(a.p);
          const xb = tToX(b.t), yb = pToY(b.p);
          if (xa != null && ya != null && xb != null && yb != null) {
            const dx = xb - xa, dy = yb - ya;
            if (dx * dx + dy * dy >= MIN_SIZE_PX * MIN_SIZE_PX) {
              addShape(ds.draft);
            }
          }
        }
        ds.draft = null;
        setTool('cursor');
      }
      ds.lastMouse = null;
      window.requestPaint?.();
      return;
    }

    // Курсор: конец перетаскивания
    if (ds.drag) {
      if (!ds.drag.moved) {
        ds.histBySym[getSym()]?.pop();
        updateUndoButton();
        const ids = ds.drag.cycleIds;
        if (ids) selectShape(ids[(ids.indexOf(ds.drag.shape.id) + 1) % ids.length]);
      }
      ds.drag = null;
      updateCursor();
      window.requestPaint?.();
    }
  }

  function cancelDraft() {
    ds.draft = null;
    ds.pathPts = null;
    ds.lastMouse = null;
    setTool('cursor');
    window.requestPaint?.();
  }

  function finishPath() {
    if (ds.tool !== 'path' || !ds.pathPts || ds.pathPts.length < 2) {
      cancelDraft();
      return;
    }
    // убрать дубликаты по MIN_SIZE_PX
    ds.pathPts = ds.pathPts.filter((pt, i, arr) => {
      if (!i) return true;
      const q = arr[i - 1];
      const dx = tToX(pt.t) - tToX(q.t);
      const dy = pToY(pt.p) - pToY(q.p);
      return dx * dx + dy * dy >= MIN_SIZE_PX * MIN_SIZE_PX;
    });
    if (ds.pathPts.length >= 2) {
      const style = ds.stylesByKind.path || DEFAULT_STYLES.path;
      addShape({
        kind: 'path',
        pts: ds.pathPts,
        color: style.color,
        w: style.w,
        dash: style.dash,
        alpha: style.alpha,
        fill: style.fill,
        id: uid()
      });
    }
    ds.pathPts = null;
    ds.lastMouse = null;
    setTool('cursor');
    window.requestPaint?.();
  }

  function onKeyDown(e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT')) return;
    if (e.key === 'Escape') {
      if (ds.draft || ds.pathPts) {
        cancelDraft();
      } else if (ds.selectedId) {
        deselect();
      }
    } else if (e.key === 'Enter') {
      if (ds.tool === 'path') finishPath();
    } else if ((e.key === 'Delete' || e.key === 'Backspace') && ds.selectedId) {
      removeShape(ds.selectedId);
    } else if ((e.ctrlKey || e.metaKey) && e.code === 'KeyZ') {
      e.preventDefault();
      undo();
    } else if ((e.ctrlKey || e.metaKey) && e.code === 'KeyC' && ds.selectedId) {
      if (copySelected()) e.preventDefault();
    } else if ((e.ctrlKey || e.metaKey) && e.code === 'KeyV' && ds.clipboard) {
      e.preventDefault();
      pasteClipboard();
    }
  }

  function onDblClick(e) {
    if (isControlTarget(e.target)) return;
    if (ds.tool === 'path') {
      const wrap = getWrap();
      if (!wrap) return;
      const rect = wrap.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const W = getPlotWidth();
      const H = getPlotHeight();
      if (x >= 0 && x <= W && y >= 0 && y <= H) {
        finishPath();
      }
    }
    // Двойной клик по тексту в режиме курсора — фокус на textarea
    if (ds.tool === 'cursor' && ds.selectedId) {
      const shape = shapes().find(s => s.id === ds.selectedId);
      if (shape && shape.kind === 'text') {
        const info = hitTestShape(shape, e.clientX - getWrap().getBoundingClientRect().left, e.clientY - getWrap().getBoundingClientRect().top);
        if (info && info.type === 'body') {
          const ta = document.getElementById('propText');
          if (ta) { ta.focus(); ta.select(); }
        }
      }
    }
  }

  function bindEvents() {
    if (ds.listenersBound) return;
    const wrap = getWrap();
    if (!wrap) return;
    wrap.addEventListener('mousedown', onMouseDown, true);
    window.addEventListener('mousemove', onMouseMove, true);
    window.addEventListener('mouseup', onMouseUp, true);
    window.addEventListener('keydown', onKeyDown, true);
    wrap.addEventListener('dblclick', onDblClick, true);
    ds.listenersBound = true;
  }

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
