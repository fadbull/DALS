window.DashboardFactories.createIndicatorRenderer = function createIndicatorRenderer(core, canvas, structure, environment) {
const {window, document, RSI, MTFEMA} = environment;
const {state, cfg, on, chart, el, cur, candles, fmt, FAMILIES, COLORS, TF_COL,
  FIB_ALL, FIB_KEY, ROLE_LABEL, xOfTime, rsiTimeCoordinate, rsiConfigFor} = core;
const {lastX, hexA, plotWidth, rec, lbl, flushLabels,
  boxMid, boxEnd, yOf, FONT, resetLabels} = canvas;
const {pdLayout, xEnd, paintStructure, paintSess, TF_NAME} = structure;
const RECENT_BARS = core.BOX_GEOMETRY.recent;

function paint(){
  window.DRAWN = {};
  const cv = el('ov'), host = el('chartWrap'); if (!cv || !host) return;
  const ctx = cv.getContext('2d');
  const w = host.clientWidth, h = host.clientHeight, dpr = window.devicePixelRatio || 1;
  if (w < 2 || h < 2) return;
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)){
    cv.style.width = w + 'px'; cv.style.height = h + 'px';
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (!core.series || !cur()) return;
  const W = plotWidth(w), H = h - 26;
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.clip();
  ctx.font = FONT;
  ctx.textBaseline = 'middle';
  const T = cur().tools || {};
  resetLabels();
  if (on('poi')) paintPoi(ctx, T, W, H);
  if (on('fvg')) paintFvg(ctx, T, W, H);
  if (on('blocks')) paintBlocks(ctx, T, W, H);
  if (on('structure')) structure.paintStructure(ctx, T, W, H);
  if (on('liq')) paintLiq(ctx, T, W, H);
  if (on('fibdiv')) paintFib(ctx, T, W, H);
  if (on('sess')) structure.paintSess(ctx, T, W, H);
  if (on('dal')) paintDal(ctx, W, H);
  if (on('mtfema')) MTFEMA.paint(ctx, W, H, cfg('mtfema'), {
    candles: candles(), byTf: cur().candles, chartTf: String(state.tf),
    xOfIndex: i => chart.timeScale().logicalToCoordinate(i), yOfPrice: yOf,
    fmt: p => fmt(p, cur().precision), rec,
    tfName: tf => TF_NAME[tf || state.tf] || (tf || state.tf)});
  flushLabels(ctx, W, H);
  // тексты рисунков — под свечами, чтобы не перекрывать их; сами фигуры — поверх
  if (typeof window.paintDrawingTexts === 'function') window.paintDrawingTexts(ctx, W, H, state.manualFib);
  window.paintCandlesTop(ctx, W, H); // свечи поверх зон и подписей (индикатор «Свечи»)
  if (typeof window.paintDrawings === 'function') window.paintDrawings(ctx, W, H, state.manualFib);   // рисунки пользователя (draw.js) — поверх свечей
  if (on('rsi') && cfg('rsi').onChart){
    const c = cfg('rsi');
    const tfs = new Set([1, 2, 3].filter(n => c['tf' + n + 'On']).map(n => c['tf' + n]));
    tfs.forEach(tf => {
      const cd = cur().candles[tf] || [];
      RSI.paintPrice(ctx, rsiConfigFor(tf, cd, c), cd, rsiTimeCoordinate(tf), yOf, W, TF_NAME[tf] || tf, rec);
    });
  }
  ctx.restore();
  if (on('rsi')){
    const c = cfg('rsi'), tf = c.tf === 'chart' ? state.tf : c.tf;
    const cd = cur().candles[tf] || [];
    RSI.paintPane(el('rsiCanvas'), rsiConfigFor(tf, cd, c), cd, rsiTimeCoordinate(tf), w, W, rec, TF_NAME[tf] || tf);
  }
}

function paintDal(ctx, W, H){
  const d = cur(), c = cfg('dal'); if (!d) return;
  const pd = pdLayout(W);
  const x0 = Math.max(lastX(W) + 10, W - 118, pd ? pd.end + 4 : 0), x1 = W - 4;
  if (x1 - x0 < 16) return;
  FAMILIES.forEach(f => {
    const lv = d.levels[f]; if (!c.fam[f] || !lv || !lv.complete) return;
    ['VAH', 'POC', 'VAL'].forEach(k => {
      if (!c.ln[k] || lv[k] == null) return;
      const y = yOf(lv[k]); if (y == null || y < 0 || y > H) return;
      ctx.strokeStyle = COLORS[k]; ctx.lineWidth = k === 'POC' ? 1.6 : 1; ctx.globalAlpha = .9;
      ctx.beginPath(); ctx.moveTo(x0, Math.round(y) + .5); ctx.lineTo(x1, Math.round(y) + .5); ctx.stroke();
      ctx.globalAlpha = 1;
      rec('dal', {fam: f, ln: k, x0, x1});
      lbl(4, x0 + 2, y - 7, f + (k === 'POC' ? ' POC' : k === 'VAH' ? ' ▲' : ' ▼'), COLORS[k], {bg: 'rgba(255,255,255,.7)'});
    });
  });
}

const ROLE_SHORT = {main:'осн', against:'встр', with:'попут', fresh:'свеж'};
function fibGrids(){
  const T = (cur() && cur().tools) || {}, c = cfg('fibdiv');
  let tfs = c.tf;
  if (c.tfMode === 'auto'){
    const ladder = ['5m','15m','1h','4h','1D'], base = {'1':0,'3':0,'5':0,'15':1,'60':2,'240':3,'1440':4,'10080':4}[state.tf] || 0;
    tfs = Object.fromEntries(ladder.map((t, i) => [t, i >= base && i <= base + 2 && !!c.tf[t]]));
  }
  return (T.fibs || []).filter(g => tfs[g.tf] && c.role[g.role]);
}

function paintFib(ctx, T, W, H){
  const c = cfg('fibdiv'), d = cur();
  const keys = c.levels === 'key' ? FIB_KEY : FIB_ALL;
  const order = {'1D':0, '4h':1, '1h':2, '15m':3, '5m':4};
  const grids = fibGrids().sort((a, b) => order[a.tf] - order[b.tf]);
  const drawn = g => { const x1 = xOfTime(g.t1); return x1 != null && Math.max(0, x1) <= boxEnd(Math.max(0, x1), xEnd(W, 40), true) - 30; };
  const tfCount = {}; grids.forEach(g => { if (drawn(g)) tfCount[g.tf] = (tfCount[g.tf] || 0) + 1; });
  const usedY = [];
  grids.forEach(g => {
    const col = TF_COL[g.tf] || '#1565c0';
    const dash = g.role === 'main' ? [] : (g.role === 'against' ? [6, 4] : [2, 3]);
    const lw = g.role === 'main' ? 1.3 : 1;
    const rs = ROLE_SHORT[g.role] || g.role, showRole = (tfCount[g.tf] || 0) > 1;
    const tfLbl = g.tf + (showRole ? '·' + rs : '');
    let x1 = xOfTime(g.t1); if (x1 == null) return;
    const xs = Math.max(0, x1), x2 = boxEnd(xs, xEnd(W, 40), true);
    if (xs > x2 - 30) return;
    const L = g.levels;
    const band = (a, b, fill) => {
      const ya = yOf(L[a]), yb = yOf(L[b]); if (ya == null || yb == null) return;
      ctx.fillStyle = fill; ctx.fillRect(xs, Math.min(ya, yb), x2 - xs, Math.abs(yb - ya));
    };
    rec('fibdiv', {tf: g.tf, role: g.role, kind: 'grid', xs, x2, tfLbl});
    if (c.ote){ band('0.618', '0.786', hexA(col, .07)); rec('fibdiv', {tf: g.tf, role: g.role, kind: 'ote'}); }
    if (c.zone27){ band('-0.18', '-0.27', 'rgba(230,81,0,.08)'); rec('fibdiv', {tf: g.tf, role: g.role, kind: 'zone27'}); }

    keys.forEach(k => {
      const p = L[k]; if (p == null) return;
      const y = yOf(p); if (y == null || y < -2 || y > H + 2) return;
      const edge = k === '0' || k === '1', ext = k.startsWith('-');
      const lc = ext ? '#e65100' : col;
      ctx.strokeStyle = edge ? lc : hexA(ext ? '#e65100' : col, k === '0.5' || k === '0.618' || k === '0.705' || k === '0.786' || ext ? .85 : .45);
      ctx.lineWidth = edge ? lw + .3 : lw * .9;
      ctx.setLineDash(dash);
      ctx.beginPath(); ctx.moveTo(xs, Math.round(y) + .5); ctx.lineTo(x2, Math.round(y) + .5); ctx.stroke();
      ctx.setLineDash([]);
      rec('fibdiv', {tf: g.tf, role: g.role, kind: 'level', level: k});
      const major = k === '0.5' || k === '0.618' || k === '0.786' || k === '0' || k === '1' || ext;
      lbl(major ? 5 : 3, xs + 12, y - 7, k + ' ' + tfLbl + (c.prices ? '  ' + fmt(p, d.precision) : ''), lc, {bg: 'rgba(255,255,255,.75)'});
    });

    if (c.leg){
      const x0 = xOfTime(g.t0), ya = yOf(g.p1), yb = yOf(g.p0);
      if (x0 != null && ya != null && yb != null){
        ctx.strokeStyle = hexA(col, .7); ctx.lineWidth = 1; ctx.setLineDash([4, 4]);
        ctx.beginPath(); ctx.moveTo(x1, ya); ctx.lineTo(x0, yb); ctx.stroke(); ctx.setLineDash([]);
        rec('fibdiv', {tf: g.tf, role: g.role, kind: 'leg'});
        if (showRole) lbl(3, (x1 + x0) / 2, (ya + yb) / 2, g.tf + '·' + rs, col, {align: 'center'});
        ctx.fillStyle = col;
        [[x1, ya], [x0, yb]].forEach(([px, py]) => { ctx.beginPath(); ctx.arc(px, py, 2.5, 0, 6.3); ctx.fill(); });
      }
    }
    if (c.poc && g.poc != null && g.role === 'main'){
      const y = yOf(g.poc);
      if (y != null && y > 0 && y < H){
        rec('fibdiv', {tf: g.tf, role: g.role, kind: 'poc'});
        ctx.strokeStyle = '#d50000'; ctx.lineWidth = 1; ctx.setLineDash([8, 4]);
        ctx.beginPath(); ctx.moveTo(xs, y); ctx.lineTo(x2, y); ctx.stroke(); ctx.setLineDash([]);
        lbl(3, x2 - 2, y - 7, 'PoC ' + g.tf + ' ' + fmt(g.poc, d.precision), '#d50000', {align: 'right'});
      }
    }
  });
}



function paintPoi(ctx, T, W, H){
  const c = cfg('poi'), d = cur(), n = +c.n, price = (candles().slice(-1)[0] || {}).close;
  const byTf = {};
  (T.poi || []).forEach(z => { if (c.tf[z.tf]) (byTf[z.tf] = byTf[z.tf] || []).push(z); });
  Object.keys(byTf).forEach(tf => {
    const zs = byTf[tf];
    const up = zs.filter(z => z.lo > price).sort((a, b) => a.lo - b.lo).slice(0, n);
    const dn = zs.filter(z => z.hi < price).sort((a, b) => b.hi - a.hi).slice(0, n);
    const inn = zs.filter(z => z.lo <= price && price <= z.hi);
    inn.concat(up, dn).forEach(z => {
      let x1 = xOfTime(z.t); if (x1 == null) return;
      x1 = Math.max(-2, x1);
      const ya = yOf(z.hi), yb = yOf(z.lo); if (ya == null || yb == null) return;
      if (Math.max(ya, yb) < 0 || Math.min(ya, yb) > H) return;
      const top = Math.min(ya, yb), hh = Math.max(2, Math.abs(yb - ya)), x2 = xEnd(W, 36);
      if (x2 <= x1 + 4) return;
      rec('poi', {tf, kind: z.kind, weekly: !!z.weekly, x2, lo: z.lo, hi: z.hi, side: z.lo > price ? 'up' : z.hi < price ? 'dn' : 'in'});
      const big = tf === '1D' || tf === '1W';
      ctx.fillStyle = big ? 'rgba(255,235,59,.17)' : tf === '4h' ? 'rgba(255,235,59,.13)' : 'rgba(255,241,118,.10)';
      ctx.fillRect(x1, top, x2 - x1, hh);
      ctx.strokeStyle = big ? 'rgba(46,125,50,.65)' : tf === '4h' ? 'rgba(46,125,50,.4)' : 'rgba(46,125,50,.3)';
      ctx.lineWidth = 1; ctx.setLineDash(z.kind === 'предполагаемая' ? [5, 3] : []);   // предполагаемая — пунктир
      ctx.strokeRect(x1 + .5, top + .5, x2 - x1 - 1, hh - 1); ctx.setLineDash([]);
      if (hh >= 9) lbl(2, x1 + 5, top + 8, 'POI ' + tf + (z.weekly ? ' · 1W' : '') + (z.kind === 'предполагаемая' ? ' · предп.' : '') + (c.touches ? ' · ' + z.touches : ''), '#827717');
    });
  });
}


const BK_NAME = {OB:'OB', DS:'D/S', SCOB:'SCOB', BRK:'Breaker'};
function paintBlocks(ctx, T, W, H){
  const c = cfg('blocks'), n = +c.n, chartMin = +state.tf, price = (candles().slice(-1)[0] || {}).close;
  const live = {};
  (T.blocks || []).forEach(z => {
    if (!c.kind[z.kind] || !c.tf[z.tf]) return;
    if (c.notBelow && TF_MIN[z.tf] < chartMin) return;
    if (c.swept && !z.swept) return;
    if (z.t_end != null){
      const lt = (candles().slice(-1)[0] || {}).time || 0;
      const recent = lt - z.t_end <= RECENT_BARS * TF_MIN[z.tf] * 60;
      if (c.ended || recent) drawBlock(ctx, z, W, H, true);
      return;
    }
    const key = z.tf + z.kind + (z.lo > price ? 'u' : z.hi < price ? 'd' : 'i');
    (live[key] = live[key] || []).push(z);
  });
  Object.values(live).forEach(arr => {
    arr.sort((a, b) => Math.abs((a.lo + a.hi) / 2 - price) - Math.abs((b.lo + b.hi) / 2 - price));
    arr.slice(0, n).forEach(z => drawBlock(ctx, z, W, H, false));
  });
}
function drawBlock(ctx, z, W, H, ended){
  let x1 = xOfTime(z.t); if (x1 == null) return;
  x1 = Math.max(-2, x1);
  const x2 = ended ? xOfTime(z.t_end) : xEnd(W, 24); if (x2 == null || x2 <= x1) return;
  const ya = yOf(z.hi), yb = yOf(z.lo); if (ya == null || yb == null) return;
  if (Math.max(ya, yb) < 0 || Math.min(ya, yb) > H) return;
  const up = z.side === 'up', col = up ? '#2e7d32' : '#c62828';
  const top = Math.min(ya, yb), hh = Math.max(2, Math.abs(yb - ya));
  const xb = boxEnd(x1, x2, cfg('blocks').short);
  rec('blocks', {tf: z.tf, kind: z.kind, side: z.side, swept: z.swept, ended, t_end: z.t_end, x1, xb, x2, mid: hh >= 6});
  ctx.fillStyle = hexA(col, ended ? .04 : (z.kind === 'BRK' ? .09 : .13));
  ctx.fillRect(x1, top, xb - x1, hh);
  ctx.strokeStyle = hexA(col, ended ? .15 : .45); ctx.lineWidth = 1;
  ctx.setLineDash(z.kind === 'BRK' ? [4, 3] : []);
  ctx.strokeRect(x1 + .5, top + .5, xb - x1 - 1, hh - 1); ctx.setLineDash([]);
  if (hh >= 6) boxMid(ctx, x1, xb, top + hh / 2, col, ended);
  if (hh >= 9) lbl(ended ? 1 : 2, (x1 + xb) / 2, top + hh / 2, (up ? 'D' : 'S') + ' ' + BK_NAME[z.kind] + ' ' + z.tf + (z.swept ? ' $' : '') + (ended ? ' ✕' : ''),
                   hexA(col, ended ? .5 : .95), {align: 'center', bg: 'rgba(255,255,255,.55)'});
}

function paintLiq(ctx, T, W, H){
  const c = cfg('liq'), key = c.tf === 'chart' ? state.tf : c.tf;
  const L = (T.liquidity || {})[key]; if (!L || !L.pools) return;
  const price = (candles().slice(-1)[0] || {}).close || L.price;
  const pool = (p, kind) => {
    const x1 = xOfTime(p.t), y = yOf(p.p); if (x1 == null || y == null || y < 0 || y > H) return;
    const swept = p.t_swept != null, up = p.type === 'H';
    const x2 = swept ? xOfTime(p.t_swept) : xEnd(W, 20); if (x2 == null || x2 <= x1) return;
    const base = up ? '213,0,0' : '8,153,129';
    ctx.strokeStyle = swept ? 'rgba(120,123,134,.45)' : `rgba(${base},${kind === 'EQ' ? .85 : .6})`;
    ctx.lineWidth = 1;
    ctx.setLineDash(swept ? [2, 3] : kind === 'EQ' ? [6, 3] : []);
    ctx.beginPath(); ctx.moveTo(Math.max(0, x1), Math.round(y) + .5); ctx.lineTo(x2, Math.round(y) + .5); ctx.stroke(); ctx.setLineDash([]);
    rec('liq', {kind, type: p.type, swept, tf: key});
  };
  if (c.fractal || c.swept){
    const fr = L.pools.filter(p => p.kind === 'fractal');
    if (c.fractal){
      const up = fr.filter(p => !p.t_swept && p.type === 'H' && p.p > price).sort((a, b) => a.p - b.p).slice(0, +c.n);
      const dn = fr.filter(p => !p.t_swept && p.type === 'L' && p.p < price).sort((a, b) => b.p - a.p).slice(0, +c.n);
      up.concat(dn).forEach(p => pool(p, 'fractal'));
    }
    if (c.swept) fr.filter(p => p.t_swept).sort((a, b) => b.t_swept - a.t_swept).slice(0, +c.nSwept).forEach(p => pool(p, 'fractal'));
  }
  const shelf = e => {
    const ms = e.members && e.members.length ? e.members : [{t: e.t, p: e.p}, {t: e.t2, p: e.p}];
    const xs = xOfTime(ms[0].t), xe = xOfTime(ms[ms.length - 1].t), y = yOf(e.p);
    if (xs == null || xe == null || y == null || y < 0 || y > H || xe < 0 || xs > W) return;
    const up = e.type === 'H', swept = e.t_swept != null;
    const col = swept ? '#9598a1' : up ? '#d50000' : '#00897b';
    const x2 = Math.min(W - 4, xe + 10);
    ctx.strokeStyle = col; ctx.lineWidth = swept ? 1 : 1.5; ctx.setLineDash(swept ? [3, 3] : []);
    ctx.beginPath(); ctx.moveTo(Math.max(0, xs - 6), Math.round(y) + .5); ctx.lineTo(x2, Math.round(y) + .5); ctx.stroke(); ctx.setLineDash([]);
    ms.forEach(m => {
      const mx = xOfTime(m.t), my = yOf(m.p); if (mx == null || my == null) return;
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(mx, my, 2.4, 0, 6.3); ctx.fill();
    });
    rec('liq', {kind: 'EQ', type: e.type, swept, tf: key, x1: xs, x2, n: ms.length});
    lbl(3, (Math.max(0, xs) + Math.min(W - 4, xe)) / 2, y + (up ? -8 : 9), (up ? 'EQH' : 'EQL') + (ms.length > 2 ? ' ×' + ms.length : ''), col, {align: 'center'});
  };
  if (c.eq){
    const eq = L.eq || [];
    const up = eq.filter(e => !e.t_swept && e.type === 'H' && e.p > price).sort((a, b) => a.p - b.p).slice(0, +c.n);
    const dn = eq.filter(e => !e.t_swept && e.type === 'L' && e.p < price).sort((a, b) => b.p - a.p).slice(0, +c.n);
    up.concat(dn).forEach(shelf);
    if (c.swept) eq.filter(e => e.t_swept).sort((a, b) => b.t_swept - a.t_swept).slice(0, +c.nSwept).forEach(shelf);
  }
}

const TF_MIN = {'5m':5, '15m':15, '1h':60, '4h':240, '1D':1440};
function paintFvg(ctx, T, W, H){
  const c = cfg('fvg'), chartMin = +state.tf;
  (T.fvg || []).forEach(z => {
    if (!c.tf[z.tf] || !c.kind[z.kind]) return;
    if (c.notBelow && TF_MIN[z.tf] < chartMin) return;
    const ended = z.t_end != null;
    if (ended && !c.ended) return;
    let x1 = xOfTime(z.t); if (x1 == null) return;
    x1 = Math.max(-2, x1);
    let x2 = ended ? xOfTime(z.t_end) : xEnd(W, 24);
    if (x2 == null || x2 <= x1) return;
    const ya = yOf(z.hi), yb = yOf(z.lo); if (ya == null || yb == null) return;
    if (Math.max(ya, yb) < 0 || Math.min(ya, yb) > H) return;
    const up = z.side === 'up';
    const col = z.kind === 'BPR' ? (up ? '#00796b' : '#ad1457') : (up ? '#089981' : '#f23645');
    const top = Math.min(ya, yb), hh = Math.max(1, Math.abs(yb - ya));
    const xb = boxEnd(x1, x2, c.short);
    rec('fvg', {tf: z.tf, kind: z.kind, ended, x1, xb, x2, mid: hh >= 6});
    ctx.fillStyle = hexA(col, ended ? .05 : (z.kind === 'BPR' ? .16 : .12));
    ctx.fillRect(x1, top, xb - x1, hh);
    ctx.strokeStyle = hexA(col, ended ? .15 : .4); ctx.lineWidth = 1;
    ctx.setLineDash(z.kind === 'IFVG' ? [4, 3] : []);
    ctx.strokeRect(x1 + .5, top + .5, xb - x1 - 1, hh - 1);
    ctx.setLineDash([]);
    if (hh >= 6) boxMid(ctx, x1, xb, top + hh / 2, col, ended);
    if (!ended && hh >= 9){
      const name = z.kind === 'FVG' ? z.tf + ' FVG' : z.kind === 'IFVG' ? z.tf + ' iFVG' : 'BPR ' + z.tf;
      lbl(2, (x1 + xb) / 2, top + hh / 2, name, hexA(col, .95), {align: 'center', bg: 'rgba(255,255,255,.55)'});
    }
  });
}

return {paint, fibGrids, TF_MIN: {'5m':5, '15m':15, '1h':60, '4h':240, '1D':1440}};
};
