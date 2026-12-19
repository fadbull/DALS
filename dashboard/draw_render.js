'use strict';

window.createDrawRenderer = function ({
  getSeries, pToY, textBox, getShapeCoords, rayEnd, getHandles,
  TEXT_SIZE, POS_PROFIT, POS_LOSS, POS_FILL
}) {
  function setLineDash(ctx, dash, w) {
    if (dash === 'dash') ctx.setLineDash([3 * w + 4, 2 * w + 3]);
    else if (dash === 'dot') ctx.setLineDash([w, 2 * w + 2]);
    else ctx.setLineDash([]);
  }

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

  function positionRR(pts) {
    const risk = Math.abs(pts[2].p - pts[0].p);
    return risk > 0 ? Math.abs(pts[1].p - pts[0].p) / risk : 0;
  }

  function drawPosition(ctx, shape, coords, phase) {
    const [e, t, st] = coords;
    const x0 = e.x;
    const zones = [[t, POS_PROFIT, 'Цель'], [st, POS_LOSS, 'Стоп']];
    const fill = shape.fill != null ? shape.fill : POS_FILL;
    const fmt = p => getSeries()?.priceFormatter?.().format(p) ?? p.toFixed(2);
    const base = ctx.globalAlpha;
    for (const [c, color] of zones) {
      ctx.fillStyle = color;
      ctx.globalAlpha = fill * base;
      ctx.fillRect(Math.min(x0, c.x), Math.min(e.y, c.y), Math.abs(c.x - x0), Math.abs(c.y - e.y));
    }
    ctx.globalAlpha = base;
    for (const [c, color] of [[e, shape.color], ...zones.map(([c, color]) => [c, color])]) {
      const endX = c === e ? Math.max(t.x, st.x) : c.x;
      ctx.strokeStyle = color;
      ctx.beginPath();
      ctx.moveTo(Math.min(x0, endX), c.y);
      ctx.lineTo(Math.max(x0, endX), c.y);
      ctx.stroke();
    }
    const rr = positionRR(shape.pts);
    const side = shape.side === 'short' ? 'Short' : 'Long';
    ctx.font = '11px system-ui, sans-serif';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'bottom';
    const left = Math.min(x0, t.x, st.x) + 4;
    const lines = [[e, shape.color, `${side} · Вход ${fmt(e.p)} · R:R ${rr.toFixed(2)}`], [t, POS_PROFIT, `Цель ${fmt(t.p)}`], [st, POS_LOSS, `Стоп ${fmt(st.p)}`]];
    for (const [c, color, text] of lines) {
      const above = c === e ? true : (c.y <= e.y);
      ctx.fillStyle = color;
      ctx.textBaseline = above ? 'bottom' : 'top';
      ctx.fillText(text, left, c.y + (above ? -2 : 2));
    }
    if (phase === 'shapes') {
      window.rec?.('position', { id: shape.id, side: shape.side, rr, entry: e.p, target: t.p, stop: st.p });
    }
  }

  // Text and shapes are painted in separate phases around the candle layer.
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
    } else if (kind === 'position') {
      drawPosition(ctx, shape, coords, phase);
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
    const th = 15;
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
      case 'position':
        lx = Math.min(...coords.map(c => c.x)) + 6;
        ly = Math.max(th + pad, Math.min(...coords.map(c => c.y)) - 6);
        align = 'left';
        baseline = 'bottom';
        break;
      case 'brush':
      case 'marker':
      case 'path': {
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
    const bx = align === 'center' ? lx - tw / 2 - pad : lx - pad;
    const by = baseline === 'top' ? ly - pad : ly - th - pad;
    ctx.fillStyle = 'rgba(255,255,255,0.8)';
    ctx.fillRect(bx, by, tw + pad * 2, th + pad * 2);
    ctx.fillStyle = color;
    ctx.fillText(label, lx, ly);
    ctx.restore();
  }

  return drawShape;
};
