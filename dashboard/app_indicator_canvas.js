window.DashboardFactories = window.DashboardFactories || {};
window.DashboardFactories.createIndicatorCanvas = function createIndicatorCanvas(core, environment) {
  const {window} = environment;
  const {state, cfg, on, chart, candles, xOfTime, el} = core;
  const {min:BOX_MIN_PX, max:BOX_MAX_PX, bars:BOX_BARS} = core.BOX_GEOMETRY;

function lastX(W){
  const cd = candles(); let x = cd.length ? xOfTime(cd[cd.length - 1].time) : null;
  if (x == null) x = W - 4;
  return Math.min(x, W - 4);
}

function pill(ctx, x, y, text, color, align, bg){
  const tw = ctx.measureText(text).width;
  const left = align === 'right' ? x - tw : (align === 'center' ? x - tw / 2 : x);
  ctx.fillStyle = bg || 'rgba(255,255,255,.88)';
  ctx.fillRect(left - 3, y - 7, tw + 6, 14);
  ctx.fillStyle = color; ctx.textAlign = 'left';
  ctx.fillText(text, left, y);
  return [left - 3, left + tw + 3];
}

function hexA(hex, a){
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}

function candleOpts(){
  if (!on('candles')){
    return {upColor:'#ffffff', downColor:'#131722', borderUpColor:'#131722', borderDownColor:'#131722', wickUpColor:'#131722', wickDownColor:'#131722'};
  }
  const c = cfg('candles'), a = c.fill / 100;
  const border = c.border === 'color' ? c.up : '#131722';
  const borderDn = c.border === 'color' ? c.down : '#131722';
  return {
    upColor: hexA(c.up, a),
    downColor: hexA(c.down, a),
    borderUpColor: border,
    borderDownColor: borderDn,
    wickUpColor: border,
    wickDownColor: borderDn
  };
}

function paintCandlesTop(ctx, W, H){
  if (!on('candles') || !cfg('candles').onTop) return;
  if (!core.series) return;
  const cd = candles(); if (!cd.length) return;
  const r = chart.timeScale().getVisibleLogicalRange(); if (!r) return;
  const n = cd.length;
  const i0 = Math.max(0, Math.floor(r.from));
  const i1 = Math.min(n - 1, Math.ceil(r.to));
  const bs = chart.timeScale().options().barSpacing || 6;
  let bw = Math.max(1, Math.round(bs * 0.8));
  if (bw > 2) bw |= 1;
  const o = candleOpts();
  ctx.save();
  ctx.setLineDash([]);
  ctx.globalAlpha = 1;
  let drawn = 0;
  for (let i = i0; i <= i1; i++){
    const b = cd[i];
    const x = Math.round(xOfTime(b.time));
    if (x < -bw || x > W + bw) continue;
    const yo = yOf(b.open), yc = yOf(b.close), yh = yOf(b.high), yl = yOf(b.low);
    if (yo == null || yc == null || yh == null || yl == null) continue;
    const up = b.close >= b.open;
    const bodyColor = up ? o.upColor : o.downColor;
    const borderColor = up ? o.borderUpColor : o.borderDownColor;
    const wickColor = up ? o.wickUpColor : o.wickDownColor;
    const xc = x + 0.5;
    ctx.strokeStyle = wickColor;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(xc, yh);
    ctx.lineTo(xc, yl);
    ctx.stroke();
    const top = Math.round(Math.min(yo, yc));
    const h = Math.max(1, Math.round(Math.abs(yc - yo)));
    const left = x - (bw >> 1);
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(left, top, bw, h);
    ctx.fillStyle = bodyColor;
    ctx.fillRect(left, top, bw, h);
    if (bw >= 3){
      ctx.strokeStyle = borderColor;
      ctx.lineWidth = 1;
      ctx.strokeRect(left + 0.5, top + 0.5, bw - 1, h - 1);
    }
    drawn++;
  }
  rec('candles', {n: drawn, onTop: true});
  ctx.restore();
}

function plotWidth(w){
  let pw = w;
  try { const sw = chart.priceScale('right').width(); if (sw > 0) pw = w - sw; } catch(e){}
  return Math.max(40, pw);
}

// Что реально нарисовано на холсте в последней перерисовке (для автотестов UI).
window.DRAWN = {};
function rec(ind, item){ (window.DRAWN[ind] = window.DRAWN[ind] || []).push(item); }

let LBLQ = [], RESERVED = [];
const FONT = '500 10px -apple-system,BlinkMacSystemFont,Roboto,sans-serif';
function lbl(prio, x, y, text, col, o){ LBLQ.push({prio, x, y, text, col, o: o || {}}); }
function flushLabels(ctx, W, H){
  const placed = [], busy = RESERVED.slice();
  window.__reserved = busy;
  LBLQ.sort((a, b) => b.prio - a.prio).forEach(L => {
    ctx.font = L.o.font || FONT;
    const tw = ctx.measureText(L.text).width, al = L.o.align || 'left';
    let left = al === 'right' ? L.x - tw : al === 'center' ? L.x - tw / 2 : L.x;
    left = Math.max(2, Math.min(W - tw - 3, left));
    const step = al === 'right' ? -14 : 14;
    const tries = al === 'center'
      ? [[0, 0], [14, 0], [-14, 0], [28, 0], [-28, 0], [0, -12], [0, 12]]
      : [[0, 0], [step, 0], [2 * step, 0], [3 * step, 0], [0, -12], [0, 12]];
    const hit = r => placed.concat(busy).some(p => r[0] < p[2] && p[0] < r[2] && r[1] < p[3] && p[1] < r[3]);
    for (const [dx, dy] of tries){
      const y = L.y + dy; if (y < 7 || y > H - 7) continue;
      const lx = Math.max(2, Math.min(W - tw - 3, left + dx));
      const r = [lx - 2, y - 6, lx + tw + 2, y + 6];
      if (hit(r)) continue;
      left = lx;
      placed.push(r.concat([L.text]));
      ctx.fillStyle = L.o.bg || 'rgba(255,255,255,.82)';
      ctx.fillRect(r[0], r[1], r[2] - r[0], r[3] - r[1]);
      ctx.fillStyle = L.col; ctx.textAlign = 'left'; ctx.fillText(L.text, left, y);
      break;
    }
  });
  window.LABELS = placed;
  LBLQ = []; RESERVED = [];
  ctx.font = FONT;
}
function boxMid(ctx, x1, xb, y, col, ended){
  if (xb - x1 < 8) return;
  ctx.strokeStyle = hexA(col, ended ? .2 : .55); ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
  ctx.beginPath(); ctx.moveTo(x1 + 1, Math.round(y) + .5); ctx.lineTo(xb - 1, Math.round(y) + .5); ctx.stroke(); ctx.setLineDash([]);
}
function boxEnd(x1, x2, short){
  if (!short) return x2;
  let bs = 6; try { bs = chart.timeScale().options().barSpacing || 6; } catch(e){}
  return Math.min(x2, x1 + Math.max(BOX_MIN_PX, Math.min(BOX_MAX_PX, BOX_BARS * bs)));
}
const yOf = p => core.series ? core.series.priceToCoordinate(p) : null;

return {
  lastX, pill, hexA, candleOpts, paintCandlesTop, plotWidth, rec, lbl, flushLabels,
  boxMid, boxEnd, yOf, FONT,
  resetLabels(){ LBLQ = []; RESERVED = []; },
  reserve(...rects){ RESERVED.push(...rects); }
};
};
