window.DashboardFactories.createStructureRenderer = function createStructureRenderer(core, canvas) {
const {state, cfg, on, cur, candles, xOfTime, fmt} = core;
const {rec, lbl, FONT, reserve, boxMid, hexA, lastX, boxEnd, yOf} = canvas;
const PD_W = 14, PD_LBL = 62;
function pdLayout(W){
  const T = (cur() && cur().tools) || {};
  if (!on('structure') || !cfg('structure').pd) return null;
  const [S] = structOf(); if (!S || !S.zone || !S.bos) return null;
  // столбик — посередине свободного поля между «хвостами» объектов (последняя свеча + 48 px)
  // и началом DAL (W−118), как в KandlView; если поля мало — сразу за свечами
  const free0 = lastX(W) + 48, dal0 = W - 118, wd = PD_W + PD_LBL;
  let colL = (free0 + dal0) / 2 - wd / 2;
  if (colL < free0) colL = Math.max(lastX(W) + 12, Math.min(free0, dal0 - wd - 4));
  if (colL + wd > W - 4) return null;
  return {colL, colR: colL + PD_W, end: colL + PD_W + PD_LBL};
}
function paintPdColumn(ctx, S, key, W, H){
  const L = pdLayout(W); if (!L) return 'Премиум/дисконт: справа от последней свечи нет места — сдвиньте график влево';
  const z = S.zone, up = S.trend > 0;
  let shown = 0;
  const at = f => up ? z.hi - (z.hi - z.lo) * f : z.lo + (z.hi - z.lo) * f;
  const segs = [[0, .5, up ? 'PREMIUM' : 'DISCOUNT', 'rgba(242,54,69,.24)'],
                [.5, .786, 'OTE', 'rgba(41,98,255,.24)'],
                [.786, 1, 'EXTREME', 'rgba(120,123,134,.3)']];
  segs.forEach(([a, b, name, fill]) => {
    const ya = yOf(at(a)), yb = yOf(at(b)); if (ya == null || yb == null) return;
    const top = Math.max(-2, Math.min(ya, yb)), bot = Math.min(H + 2, Math.max(ya, yb));
    if (bot <= top) return;
    shown++;
    ctx.fillStyle = fill; ctx.fillRect(L.colL, top, PD_W, bot - top);
    const mid = (top + bot) / 2;
    if (bot - top > 14) lbl(3, L.colR + 5, mid, name, '#787b86', {bg: 'rgba(255,255,255,0)'});
    if (name === 'OTE' && bot - top > 26){
      ctx.fillStyle = '#5d606b'; ctx.font = '600 13px -apple-system,Roboto,sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(up ? '↑' : '↓', L.colL + PD_W / 2, mid); ctx.font = FONT;
    }
  });
  if (!shown) return 'Премиум/дисконт: зона вне видимых цен';
  [0, .5, .786, 1].forEach(f => {
    const y = yOf(at(f)); if (y == null || y < 0 || y > H) return;
    lbl(4, L.colR + 5, y, f === 0 ? '0' : f === 1 ? '1' : String(f), '#5d606b', {bg: 'rgba(255,255,255,.6)'});
  });
  const p = (candles().slice(-1)[0] || {}).close, yp = p != null ? yOf(p) : null;
  if (yp != null && yp > 0 && yp < H){
    ctx.strokeStyle = '#131722'; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(L.colL - 3, yp); ctx.lineTo(L.colR + 3, yp); ctx.stroke();
  }
  rec('structure', {kind: 'pd', tf: key, colL: L.colL, colR: L.colR, end: L.end});
}

function xEnd(W, extra){
  const pd = pdLayout(W);
  return Math.min(W - 4, lastX(W) + (extra == null ? 28 : extra), pd ? pd.colL - 4 : Infinity);
}

function structOf(){
  const T = (cur() && cur().tools) || {}, c = cfg('structure');
  const key = c.tf === 'chart' ? state.tf : c.tf;
  const src = c.swing === '5' ? T.structure5 : c.swing === '33' ? T.structure33 : T.structure;
  return [(src || {})[key] || null, key];
}
const TF_NAME = {'1':'1м', '3':'3м', '5':'5м', '15':'15м', '60':'1ч', '240':'4ч', '1440':'Д', '10080':'Н'};
const UPC = '#089981', DNC = '#f23645';

function hline(ctx, x1, x2, y, col, dash, lw){
  ctx.strokeStyle = col; ctx.lineWidth = lw || 1; ctx.setLineDash(dash || []);
  ctx.beginPath(); ctx.moveTo(x1, Math.round(y) + .5); ctx.lineTo(x2, Math.round(y) + .5); ctx.stroke(); ctx.setLineDash([]);
}

function paintStructure(ctx, T, W, H){
  const [S, key] = structOf(); if (!S || !S.points) return;
  const c = cfg('structure'), d = cur(), tfn = TF_NAME[key];
  const P = (t, p) => [xOfTime(t), yOf(p)];

  const zz = (pts, col, lw, labels) => {
    if (c.zigzag || pts === S.internal){
      ctx.lineWidth = lw;
      for (let i = 1; i < pts.length; i++){
        const [xa, ya] = P(pts[i - 1].t, pts[i - 1].p), [xb, yb] = P(pts[i].t, pts[i].p);
        if (xa == null || xb == null || ya == null || yb == null || xb < 0) continue;
        rec('structure', {kind: pts === S.internal ? 'internal' : 'zigzag', tf: key});
        ctx.strokeStyle = col || hexA(yb < ya ? UPC : DNC, .5);
        ctx.beginPath(); ctx.moveTo(xa, ya); ctx.lineTo(xb, yb); ctx.stroke();
      }
    }
    if (!labels) return;
    pts.forEach(z => {
      const [x, y] = P(z.t, z.p); if (x == null || y == null || x < 0 || x > W) return;
      const good = z.label === 'HH' || z.label === 'HL';
      const col2 = good ? UPC : DNC;
      rec('structure', {kind: 'point', label: z.label, tf: key});
      ctx.fillStyle = col2; ctx.beginPath(); ctx.arc(x, y, 2.6, 0, 6.3); ctx.fill();
      ctx.textAlign = 'center';
      const ly = z.type === 'H' ? y - 10 : y + 11;
      ctx.fillText(z.label, x, ly);
      const tw = ctx.measureText(z.label).width;
      reserve([x - tw / 2 - 2, ly - 6, x + tw / 2 + 2, ly + 6], [x - 4, y - 4, x + 4, y + 4]);
    });
  };
  if (c.internal && S.internal) zz(S.internal, 'rgba(120,123,134,.45)', .8, false);
  if (c.points || c.zigzag) zz(S.points, null, 1, c.points);

  if (c.breaks) (S.events || []).slice(-8).forEach(e => {
    const xa = xOfTime(e.t0), xb = xOfTime(e.t1), y = yOf(e.p);
    if (xa == null || xb == null || y == null || xb < 0) return;
    // SMS — снята слабая вершина без пробоя BoS (возможный фейк, урок 2); init — тренд только определился
    const col = e.type === 'BOS' ? '#6a1b9a' : e.type === 'SMS' ? '#d50000' : '#5d606b';
    hline(ctx, Math.max(0, xa), xb, y, col, e.type === 'BOS' && !e.init ? [] : [4, 3]);
    rec('structure', {kind: 'break', type: e.type, tf: key});
    const label = e.type === 'BOS' ? (e.init ? 'Начало тренда' : 'Слом') : e.type === 'SMS' ? 'SMS?' : 'Confirm';
    lbl(3, (Math.max(0, xa) + xb) / 2, e.dir === 'up' ? y - 7 : y + 8, label, col, {align: 'center'});
  });

  const lvl = (o, name, col, dash) => {
    if (!o) return;
    const x = Math.max(0, xOfTime(o.t) || 0), y = yOf(o.p); if (y == null || y < 0 || y > H) return;
    const xe = xEnd(W, 24);
    hline(ctx, x, xe, y, col, dash, 1);
    rec('structure', {kind: 'level', name, tf: key});
    lbl(4, xe - 2, y - 7, name + ' ' + fmt(o.p, d.precision), col, {align: 'right'});
  };
  if (c.levels){ lvl(S.bos, 'BOS', '#6a1b9a', []); lvl(S.conf, 'Confirm', '#5d606b', [6, 3]); }
  const pdWhy = c.pd && (S.zone && S.bos ? paintPdColumn(ctx, S, key, W, H) : 'Премиум/дисконт: импульс не определён');
  if (c.sms && S.weak){
    const w = S.weak, hiSide = S.trend < 0;
    const taken = candles().some(b => b.time > w.t && (hiSide ? b.high > w.p : b.low < w.p));
    if (!taken) lvl(w, hiSide ? 'слабый хай' : 'слабый лой', '#d50000', [2, 3]);
  }

  if (c.inbos){
    lvl(S.inbos, 'inBoS', '#1565c0', [3, 3]);
    (S.in_breaks || []).forEach(e => {
      const xa = xOfTime(e.t0), xb = xOfTime(e.t1), y = yOf(e.p);
      if (xa == null || xb == null || y == null || xb < 0) return;
      hline(ctx, Math.max(0, xa), xb, y, '#1565c0', [3, 3]);
      rec('structure', {kind: 'inbreak', tf: key});
      lbl(3, (Math.max(0, xa) + xb) / 2, e.dir === 'up' ? y - 7 : y + 8, 'Слом inBoS', '#1565c0', {align: 'center'});
    });
  }

  // урок 3, 5.3: Shift только в POI старшего ТФ
  const POI_MIN = {'15m':15, '1h':60, '4h':240, '1D':1440, '1W':10080};
  const shInPoi = sh => sh.p_ext == null || (T.poi || []).some(z => (POI_MIN[z.tf] || 0) > +key && z.lo <= sh.p_ext && sh.p_ext <= z.hi);
  if (c.shift && S.shift && (!c.shiftPoi || shInPoi(S.shift))){
    const sh = S.shift, x = Math.max(0, xOfTime(sh.t) || 0), y = yOf(sh.p);
    if (y != null){
      const xe = sh.t_break ? xOfTime(sh.t_break) : xEnd(W, 24);
      hline(ctx, x, xe, y, '#ff6d00', [5, 3], 1);
      rec('structure', {kind: 'shift', tf: key});
      lbl(3, xe - 2, y - 7, (sh.t_break ? 'Shift ✓ ' : 'Shift ') + fmt(sh.p, d.precision), '#ff6d00', {align: 'right'});
    }
  }

  if (c.tlGlobal) (S.channel || []).forEach(tl => {
    const [xa, ya] = P(tl.t0, tl.p0), [xb, yb] = P(tl.t1, tl.p1);
    if (xa == null || xb == null || ya == null || yb == null || xb === xa) return;
    const broke = !!tl.t_break;
    const xe = broke ? xOfTime(tl.t_break) : xEnd(W, 24);
    if (xe == null) return;
    const ye = ya + (yb - ya) * (xe - xa) / (xb - xa);
    const lower = tl.kind === 'lower';
    const col = lower ? '#089981' : '#f23645';
    ctx.strokeStyle = broke ? hexA(col, .5) : col; ctx.lineWidth = 1.3; ctx.setLineDash(broke ? [5, 3] : []);
    ctx.beginPath(); ctx.moveTo(xa, ya); ctx.lineTo(xe, ye); ctx.stroke(); ctx.setLineDash([]);
    rec('structure', {kind: 'trendline', tl: 'channel', side: tl.kind, broken: broke, tf: key});
    [[xa, ya], [xb, yb]].forEach(([px, py]) => { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(px, py, 2.4, 0, 6.3); ctx.fill(); });
    if (broke){
      ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(xe, ye, 4.5, 0, 6.3); ctx.stroke();
      lbl(4, xe + 6, ye + (lower ? 13 : -13), lower ? 'пробой вниз' : 'пробой вверх', col);
    } else lbl(2, xe - 2, ye + (lower ? 9 : -8), lower ? 'поддержка' : 'сопротивление', col, {align: 'right'});
  });

  // включено, но сейчас рисовать нечего — пишем почему, чтобы галочка не выглядела сломанной
  const hiSide = S.trend < 0, w = S.weak;
  const why = [
    c.breaks && !(S.events || []).length && ['breaks', 'Слом: сломов ещё не было'],
    c.levels && !S.bos && ['levels', 'BOS: тренд не определён'],
    c.sms && (!w ? ['sms', 'SMS: слабой вершины нет'] : candles().some(b => b.time > w.t && (hiSide ? b.high > w.p : b.low < w.p)) && ['sms', 'SMS: слабая вершина уже снята']),
    c.shift && (!S.shift ? ['shift', 'Shift: раннего слома нет'] : c.shiftPoi && !shInPoi(S.shift) && ['shift', 'Shift: вне зоны интереса старшего ТФ']),
    c.inbos && !S.inbos && !(S.in_breaks || []).length && ['inbos', 'inBoS: коррекция не развернулась внутри'],
    pdWhy && ['pd', pdWhy]
  ].filter(Boolean);
  why.forEach(([k, text]) => rec('structure', {kind: 'absent', key: k, why: text, tf: key}));
  if (why.length){
    const msg = `Структура ${tfn || key}, сейчас нет — ` + why.map(x => x[1]).join(' · ');
    ctx.font = FONT; ctx.textAlign = 'left';
    ctx.fillStyle = 'rgba(255,255,255,.85)'; ctx.fillRect(4, H - 52, ctx.measureText(msg).width + 8, 14);
    ctx.fillStyle = '#787b86'; ctx.fillText(msg, 8, H - 44);
  }
}

function paintSess(ctx, T, W, H){
  const c = cfg('sess');
  Object.keys(T.sessions || {}).forEach(key => {
    if (!c.keys[key]) return;
    const it = T.sessions[key], y = yOf(it.price); if (y == null || y < 6 || y > H - 6) return;
    let xs = xOfTime(it.t); if (xs == null) xs = 0;
    xs = Math.max(0, xs);
    const open = key.indexOf('OPEN') >= 0, swept = !open && 't_swept' in it && it.t_swept;
    let xe = swept ? xOfTime(it.t_swept) : xEnd(W, 20);
    if (xe == null || xe <= xs + 4) return;
    const col = open ? '#6a1b9a' : '#2962ff';
    rec('sess', {key, swept: !!swept, xs});
    ctx.strokeStyle = swept ? 'rgba(41,98,255,.3)' : col; ctx.globalAlpha = swept ? 1 : .8;
    ctx.lineWidth = 1; ctx.setLineDash(open ? [4, 3] : []);
    ctx.beginPath(); ctx.moveTo(xs, Math.round(y) + .5); ctx.lineTo(xe, Math.round(y) + .5); ctx.stroke();
    ctx.setLineDash([]); ctx.globalAlpha = 1;
    lbl(swept ? 2 : 4, xs + 14, y + (key.endsWith('L') ? 8 : -7), key, swept ? '#8aa0d8' : col);
  });
}

return {pdLayout, xEnd, structOf, paintStructure, paintSess, TF_NAME, UPC, DNC};
};
