// Coordinate conversion, hit testing, and handles for drawing shapes.
'use strict';

window.createDrawGeometry = function ({
  getSelectedId, getCandles, getChart, getSeries, getPlotWidth, getPlotHeight,
  getFibLevels, HANDLE_R, HIT_EXTRA, TEXT_SIZE
}) {
  let textMeasureCtx = null;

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

  function positionBox(coords) {
    const xs = coords.map(c => c.x), ys = coords.map(c => c.y);
    const x = Math.min(...xs), y = Math.min(...ys);
    return { x, y, w: Math.max(...xs) - x, h: Math.max(...ys) - y };
  }

  function hitTestShape(shape, mx, my) {
    const coords = getShapeCoords(shape);
    if (!coords || coords.length === 0) return null;
    const w = shape.w || 1;
    const tol = Math.max(HANDLE_R, w / 2 + HIT_EXTRA);
    const W = getPlotWidth();
    const H = getPlotHeight();

    if (shape.id === getSelectedId()) {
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
      for (const level of shape.levels || getFibLevels()) {
        if (!level.enabled) continue;
        const price = shape.pts[1].p + (shape.pts[0].p - shape.pts[1].p) * level.value;
        const y = pToY(price);
        if (y != null && Math.abs(my - y) <= tol) return { type: 'body' };
      }
      return null;
    }
    if (kind === 'position') {
      const box = positionBox(coords);
      if (pointInRect(mx, my, box.x - tol, box.y - tol, box.w + 2 * tol, box.h + 2 * tol)) return { type: 'body' };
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
    } else if (kind === 'path' || kind === 'position') {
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
      const visibleLeft = Math.max(0, x0), visibleRight = Math.min(getPlotWidth(), x1);
      if (visibleLeft < visibleRight) {
        const x = (visibleLeft + visibleRight) / 2;
        handles.push({ x, y: y0, corner: 'top' }, { x, y: y1, corner: 'bottom' });
      }
    } else if (kind === 'hline') {
      const c = coords[0];
      handles.push({ x: c.x, y: c.y, idx: 0, t: c.t, p: c.p });
    }
    return handles;
  }

  function textBox(shape) {
    const coords = getShapeCoords(shape);
    if (!coords || !coords.length) return null;
    if (!textMeasureCtx) {
      const c = document.createElement('canvas');
      textMeasureCtx = c.getContext('2d');
    }
    const ctx = textMeasureCtx;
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

  return { tToX, xToT, pToY, yToP, getShapeCoords, rayEnd, positionBox, hitTestShape, getHandles, textBox };
};
