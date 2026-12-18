let DATA = {};
let markupRev = null;
const BOX_MIN_PX = 187, BOX_MAX_PX = 533, BOX_BARS = 37, RECENT_BARS = 24;
const el = id => document.getElementById(id);

const COLORS = {VAH: "#8800CC", POC: "#CC0000", VAL: "#1A1A1A"};
const FAMILIES = ["tW", "XWv", "pXWv", "2pXWv", "XDv", "eXDv"];
const TITLES = {tW:"текущая неделя", XWv:"прошлая неделя", pXWv:"неделя −2",
                "2pXWv":"неделя −3", XDv:"прошлый день", eXDv:"день −2"};
const TFLIST = [["1м","1"],["3м","3"],["5м","5"],["15м","15"],["1ч","60"],["4ч","240"],["Д","1440"],["Н","10080"]];
const TF_COL = {"1D":"#1565c0", "4h":"#00897b", "1h":"#ef6c00", "15m":"#c2185b", "5m":"#6d4c41"};
const FIB_ALL = ['1','0.86','0.786','0.705','0.618','0.5','0.382','0.236','0','-0.18','-0.27','-0.618'];
const FIB_KEY = ['1','0.786','0.705','0.618','0.5','0','-0.18','-0.27','-0.618'];

const ROLE_LABEL = {main:'основная', against:'встречная', with:'попутная', fresh:'свежая'};
const CATALOG = [
  {id:'candles', name:'Свечи — цвет, заливка, поверх разметки', short:'Свечи',
   defaults:{up:'#089981', down:'#f23645', fill:70, border:'color', onTop:true},
   schema:[
     {type:'color', key:'up', label:'Цвет растущей свечи'},
     {type:'color', key:'down', label:'Цвет падающей свечи'},
     {type:'range', key:'fill', label:'Заливка тела', min:0, max:100, step:5, unit:'%'},
     {type:'select', key:'border', label:'Окантовка и фитиль', options:[['color','цветом свечи'],['dark','тёмная #131722']]},
     {type:'bool', key:'onTop', label:'Свечи поверх разметки (подписи и зоны не закрывают свечи)'}
   ]},
  {id:'mtfema', name:'MTF EMA — скользящие старших таймфреймов', short:'MTF EMA',
   defaults:JSON.parse(JSON.stringify(MTFEMA.DEFAULTS)),
   schema:[{type:'mtfema'}]},
  {id:'rsi', name:'RSI с дивергенцией', short:'RSI',
   defaults:{tf:'chart', period:14, source:'close', left:3, right:3, minDistance:5, maxDistance:60,
     bull:true, hiddenBull:false, bear:true, hiddenBear:false, onChart:false,
     tf1On:true, tf1:'1', tf2On:true, tf2:'3', tf3On:false, tf3:'5',
     lineColor:'#2962ff', levelColor:'#aab1bf', backgroundColor:'#2962ff',
     bullColor:'#089981', hiddenBullColor:'#55a88a', bearColor:'#f23645', hiddenBearColor:'#d88790'},
   schema:[
     {type:'select', key:'tf', label:'Таймфрейм RSI', options:[['chart','как на графике'], ...TFLIST.map(([name, value]) => [value, name])]},
     {type:'number', key:'period', label:'Период RSI', min:2, max:500},
     {type:'select', key:'source', label:'Источник', options:[['close','Close'],['open','Open'],['high','High'],['low','Low'],['hl2','HL2'],['hlc3','HLC3'],['ohlc4','OHLC4']]},
     {type:'number', key:'right', label:'Свечей справа от разворота', min:1, max:50},
     {type:'number', key:'left', label:'Свечей слева от разворота', min:1, max:50},
     {type:'number', key:'maxDistance', label:'Наибольшее расстояние', min:1, max:500},
     {type:'number', key:'minDistance', label:'Наименьшее расстояние', min:1, max:500},
     {type:'bool', key:'bull', label:'Бычья дивергенция (Bull)'},
     {type:'bool', key:'hiddenBull', label:'Скрытая бычья (H Bull)'},
     {type:'bool', key:'bear', label:'Медвежья дивергенция (Bear)'},
     {type:'bool', key:'hiddenBear', label:'Скрытая медвежья (H Bear)'},
     {type:'bool', key:'onChart', label:'Дивергенции на графике цены'},
     ...[1, 2, 3].flatMap(n => [
       {type:'bool', key:'tf' + n + 'On', label:'Таймфрейм дивергенций ' + n},
       {type:'select', key:'tf' + n, label:'ТФ дивергенций ' + n, options:TFLIST.map(([name, value]) => [value, name])}]),
     {type:'color', key:'lineColor', label:'Цвет RSI'},
     {type:'color', key:'levelColor', label:'Цвет уровней 70 / 50 / 30'},
     {type:'color', key:'backgroundColor', label:'Цвет фона 70–30'},
     {type:'color', key:'bullColor', label:'Цвет бычьей'},
     {type:'color', key:'hiddenBullColor', label:'Цвет скрытой бычьей'},
     {type:'color', key:'bearColor', label:'Цвет медвежьей'},
     {type:'color', key:'hiddenBearColor', label:'Цвет скрытой медвежьей'}]},
  {id:'fibdiv', name:'FibDiv — сетка крупного капитала', short:'FibDiv',
   defaults:{tfMode:'auto', tf:{'1D':true,'4h':true,'1h':true,'15m':true,'5m':true},
             role:{main:true, against:false, with:false, fresh:false},
             levels:'key', prices:true, ote:true, zone27:true, leg:false, poc:false, table:false},
   schema:[
     {type:'select', key:'tfMode', label:'Какие ТФ', options:[['auto','авто: ТФ графика и две ступени старше'],['manual','вручную — по фишкам ниже']]},
     {type:'chips', key:'tf', label:'Таймфреймы сеток', hint:'Выключенный ТФ скрыт в любом режиме. В режиме «авто» из включённых показываются только ТФ графика и две ступени старше.'},
     {type:'chips', key:'role', label:'Какие сетки', names:ROLE_LABEL, hint:'основная — крупный живой импульс ТФ; встречная — вложенный в неё ход против её направления (коррекция); попутная — вложенный ход по её направлению. свежая — самый свежий живой импульс ТФ, если он не вошёл в роли выше (● в таблице сеток помечает его всегда). Подпись на графике: осн/встр/попут. Для одной сетки на ТФ оставьте только «основная»'},
     {type:'select', key:'levels', label:'Уровни', options:[['all','все'],['key','ключевые: 0.5–0.786, −0.18/−0.27']]},
     {type:'bool', key:'prices', label:'Цены в подписях уровней (иначе только «0.618 4h»)'},
     {type:'bool', key:'ote', label:'Полоса OTE 0.618–0.786'},
     {type:'bool', key:'zone27', label:'Зона фиксации −0.18 … −0.27'},
     {type:'bool', key:'leg', label:'Линия импульса 1 → 0'},
     {type:'bool', key:'poc', label:'PoC swing — POC объёма импульса'},
     {type:'bool', key:'table', label:'Таблица статусов справа сверху'}]},
  {id:'dal', name:'Уровни DAL (VAH / POC / VAL)', short:'DAL',
   defaults:{fam:Object.fromEntries(FAMILIES.map(f => [f, true])),
             ln:{VAH:true, POC:true, VAL:true}, axis:true},
   schema:[
     {type:'chips', key:'fam', label:'Периоды'},
     {type:'chips', key:'ln', label:'Линии'},
     {type:'bool', key:'axis', label:'Подписи на ценовой шкале'}]},
  {id:'structure', name:'Структура (HH/HL, BOS, Confirm, inBoS, SMS, Shift, премиум/дисконт)', short:'Структура',
   defaults:{tf:'chart', swing:'33', points:true, zigzag:true, breaks:true, levels:true, sms:true, shift:true,
             internal:false, tlGlobal:true, pd:true, table:false, inbos:true, shiftPoi:true},
   schema:[
     {type:'select', key:'tf', label:'Таймфрейм', options:[['chart','как на графике'],['5','5м'],['15','15м'],['60','1ч'],['240','4ч'],['1440','Д']]},
     {type:'select', key:'swing', label:'Длина свинга', options:[['2','2 — фрактал 5 свечей, как метки на скринах трейдера'],['5','5 — крупная структура'],['33','3 + 3 — структурные вершины по уроку «Структура» (3 свечи туда, 3 обратно)']]},
     {type:'bool', key:'points', label:'Точки структуры HH / HL / LH / LL'},
     {type:'bool', key:'zigzag', label:'Линии зигзага'},
     {type:'bool', key:'breaks', label:'Линии слома (Слом) и Confirm'},
     {type:'bool', key:'levels', label:'Текущие уровни BOS / Confirm'},
     {type:'bool', key:'sms', label:'SMS — слабая вершина (цель под снятие)'},
     {type:'bool', key:'shift', label:'Shift — ранний слом текущей ноги'},
     {type:'bool', key:'shiftPoi', label:'Shift только в зоне интереса старшего ТФ (урок 3: «не брать в воздухе»)'},
     {type:'bool', key:'inbos', label:'inBoS — внутренний слом коррекции (сигнал конца отката)'},
     {type:'bool', key:'internal', label:'Внутренняя структура — младший ТФ (Д из 4ч, 4ч из 1ч, 1ч из 15м, 15м из 5м, 5м из 1м)'},
     {type:'bool', key:'tlGlobal', label:'Трендовый канал: поддержка снизу, сопротивление сверху (пробой — вверх/вниз)'},
     {type:'bool', key:'pd', label:'Премиум / дисконт текущего импульса — столбик справа (0.5, OTE, Extreme)'},
     {type:'bool', key:'table', label:'Таблица ТФ: тренд и зона (премиум / дисконт)'}]},
  {id:'fvg', name:'FVG / iFVG / BPR', short:'FVG/iFVG',
   defaults:{tf:{'5m':false,'15m':true,'1h':true,'4h':true,'1D':false}, kind:{FVG:true, IFVG:true, BPR:true},
             notBelow:true, ended:false, short:true},
   schema:[
     {type:'chips', key:'tf', label:'Таймфреймы'},
     {type:'bool', key:'short', label:'Короткие блоки (фиксированная длина)'},
     {type:'chips', key:'kind', label:'Типы', hint:'FVG гасится только закрытием тела за дальней границей; iFVG — пробит до реакции и сменил полярность; BPR — пересечение пробитого и встречного FVG'},
     {type:'bool', key:'notBelow', label:'Не показывать ТФ мельче графика'},
     {type:'bool', key:'ended', label:'Показывать погашенные (бледно, до момента погашения)'}]},
  {id:'poi', name:'Зоны интереса (жёлтые)', short:'Зоны интереса',
   defaults:{tf:{'1W':false,'1D':true,'4h':false,'1h':false,'15m':false}, n:'1', touches:true},
   schema:[
     {type:'chips', key:'tf', label:'Таймфреймы', hint:'По методичке «Зоны интереса»: вершины «3 свечи + 2 обратно», зона по ТЕЛАМ свечей вершин; хай и лой одного коридора — одна зона. Пунктир — предполагаемая зона (1 вершина, по телу и тени разворотной свечи), сплошная — подтверждённая (2+ касания). 1D/1W — главные, 4h/1h/15m — локальные (на 1h и 15m нужны минимум 2 вершины). Метка «1W» — в зоне есть недельный ориентир.'},
     {type:'select', key:'n', label:'Сколько зон с каждой стороны', options:[['1','1'],['2','2'],['3','3']]},
     {type:'bool', key:'touches', label:'Показывать число касаний в подписи'}]},
  {id:'blocks', name:'Ордерблоки D / S (OB, Demand/Supply, SCOB, Breaker)', short:'Блоки D/S',
   defaults:{kind:{OB:true, DS:true, SCOB:true, BRK:true}, tf:{'5m':false,'15m':true,'1h':true,'4h':false,'1D':false},
             n:'1', notBelow:true, swept:false, ended:false, short:true},
   schema:[
     {type:'chips', key:'kind', label:'Типы', names:{OB:'OB', DS:'Demand/Supply', SCOB:'SCOB', BRK:'Breaker'},
      hint:'OB — две свечи, поглощение; Demand/Supply — поглощение несколькими свечами; SCOB — одна свеча со снятием ликвидности и FVG сразу за ней; Breaker — блок, давший реакцию и импульсно пробитый (сменил сторону). D — лонг, S — шорт.'},
     {type:'chips', key:'tf', label:'Таймфреймы'},
     {type:'select', key:'n', label:'Сколько блоков каждого типа с каждой стороны', options:[['1','1'],['2','2'],['3','3']]},
     {type:'bool', key:'short', label:'Короткие блоки (фиксированная длина)'},
     {type:'bool', key:'notBelow', label:'Не показывать ТФ мельче графика'},
     {type:'bool', key:'swept', label:'Только со снятием ликвидности слева (строго по методичке)'},
     {type:'bool', key:'ended', label:'Показывать все погашенные (погашенные за последние 24 свечи видны всегда — бледно, с «✕»)'}]},
  {id:'liq', name:'Ликвидность (фракталы, EQH/EQL)', short:'Ликвидность',
   defaults:{tf:'chart', fractal:true, n:'2', swept:false, nSwept:'3', eq:true},
   schema:[
     {type:'select', key:'tf', label:'Таймфрейм', options:[['chart','как на графике'],['5','5м'],['15','15м'],['60','1ч'],['240','4ч'],['1440','Д']]},
     {type:'bool', key:'fractal', label:'Фрактальные хаи / лои (линия идёт вправо, пока не снята)'},
     {type:'select', key:'n', label:'Сколько неснятых с каждой стороны', options:[['2','2'],['3','3'],['5','5']]},
     {type:'bool', key:'swept', label:'Снятая ликвидность: линия обрывается на свече снятия'},
     {type:'select', key:'nSwept', label:'Сколько последних снятых', options:[['1','1'],['3','3'],['5','5']]},
     {type:'bool', key:'eq', label:'Равные хаи / лои (EQH / EQL) — полки ликвидности'},
    ]},
  {id:'sess', name:'PDH/PDL · PWH/PWL · PMH/PML · открытия', short:'PDH/PDL',
   defaults:{keys:{'PDH':true,'PDL':true,'PWH':true,'PWL':true,'PMH':true,'PML':true,'D OPEN':true,'W OPEN':true}},
   schema:[{type:'chips', key:'keys', label:'Уровни', hint:'Снятый уровень обрывается на свече снятия и бледнеет, неснятый идёт вправо.'}]},
];
const SOON = ['Сессии и килл-зоны · AH/AL',
              'MTF EMA', 'CME Open · Sunday Open'];
const CAT = Object.fromEntries(CATALOG.map(c => [c.id, c]));
const clone = o => JSON.parse(JSON.stringify(o));

const LS_KEY = 'dalchart.v9';
const MANUAL_FIB_DEFAULTS = {levels:[-0.27, -0.18, 0, 0.5, 0.618, 0.786, 1, 1.5, 1.618].map(value => ({value, enabled:true}))};
const state = {
  sym: null, tf: '60', side: false, legendCollapsed: false,
  manualFib: clone(MANUAL_FIB_DEFAULTS),
  active: [{id:'poi', vis:true}, {id:'structure', vis:true}, {id:'liq', vis:true}, {id:'blocks', vis:false}, {id:'fvg', vis:true}, {id:'fibdiv', vis:true}, {id:'dal', vis:true}, {id:'sess', vis:true}, {id:'candles', vis:true}, {id:'mtfema', vis:true}],
  cfg: Object.fromEntries(CATALOG.map(c => [c.id, clone(c.defaults)]))
};
const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
function deepMerge(base, over){
  if (!isObj(over)) return base;
  Object.keys(over).forEach(k => {
    if (k === '__proto__' || k === 'constructor' || k === 'prototype') return;
    const b = base[k], o = over[k];
    if (isObj(b)) base[k] = deepMerge(b, o);
    else if (b == null || (o != null && typeof o === typeof b && Array.isArray(o) === Array.isArray(b))) base[k] = o;
  });
  return base;
}
(function restore(){
  try {
    const s = JSON.parse(localStorage.getItem(LS_KEY) || 'null');
    if (!s) return;
    ['sym','tf','side','legendCollapsed'].forEach(k => { if (s[k] !== undefined) state[k] = s[k]; });
    if (Array.isArray(s.active)){
      const act = s.active.filter(a => a && Object.hasOwn(CAT, a.id));
      state.active.forEach(d => { if (!act.some(a => a.id === d.id)) act.push({id:d.id, vis:d.vis}); });
      state.active = act;
    }
    if (s.cfg) CATALOG.forEach(c => {
      if (s.cfg[c.id]) state.cfg[c.id] = deepMerge(clone(c.defaults), s.cfg[c.id]);
    });
    if (s.manualFib && Array.isArray(s.manualFib.levels) &&
        s.manualFib.levels.every(l => l && Number.isFinite(l.value) && typeof l.enabled === 'boolean') &&
        new Set(s.manualFib.levels.map(l => l.value)).size === s.manualFib.levels.length)
      state.manualFib = clone(s.manualFib);
    const fr = state.cfg.fibdiv && state.cfg.fibdiv.role;
    if (fr){
      const ob = (o, n) => { if (typeof fr[o] === 'boolean' && typeof (s.cfg.fibdiv.role || {})[n] !== 'boolean') fr[n] = fr[o]; };
      ob('старшая', 'main'); ob('встречная', 'against');
      ['старшая', 'встречная', 'рабочая', 'прочая'].forEach(k => { delete fr[k]; });
    }
  } catch(e){}
})();
function save(){ try { localStorage.setItem(LS_KEY, JSON.stringify(state)); } catch(e){} }
const on = id => state.active.some(a => a.id === id && a.vis);
const cfg = id => state.cfg[id];

const chart = LightweightCharts.createChart(el('chart'), {
  layout:{background:{color:'#fff'}, textColor:'#131722', fontSize:11,
          fontFamily:'-apple-system,BlinkMacSystemFont,"Trebuchet MS",Roboto,sans-serif'},
  grid:{vertLines:{color:'#f3f4f8'}, horzLines:{color:'#f3f4f8'}},
  rightPriceScale:{borderColor:'#e0e3eb', scaleMargins:{top:.1, bottom:.08}},
  timeScale:{borderColor:'#e0e3eb', timeVisible:true, secondsVisible:false, rightOffset:45},
  crosshair:{mode:LightweightCharts.CrosshairMode.Normal,
             vertLine:{color:'#9598a1', style:2, labelBackgroundColor:'#131722'},
             horzLine:{color:'#9598a1', style:2, labelBackgroundColor:'#131722'}},
  localization:{locale:'ru-RU'}
});
let series = null, priceLines = [];
let priceView = null;

function fmt(v, d){ return v==null ? '—' : v.toLocaleString('ru-RU',{minimumFractionDigits:d, maximumFractionDigits:d}); }
const cur = () => DATA[state.sym];
const candles = () => (cur() && cur().candles[state.tf]) || [];

const VIEW_KEY = 'dalchart.view.v1';
let views = {};
try { views = JSON.parse(localStorage.getItem(VIEW_KEY) || '{}'); } catch(e){ views = null; }
if (!isObj(views)) views = {};
let viewKey = null;
let viewLock = true;
let viewTimer = null, viewUnlockTimer = null;
function saveCurrentView(force){
  if (!series || !viewKey || (viewLock && force !== true)) return;
  try {
    const r = chart.timeScale().getVisibleLogicalRange(), n = candles().length;
    if (!r || !n) return;
    const pv = manualScale() ? curRange() : priceView;
    views[viewKey] = {from: r.from - n, to: r.to - n, pv: pv ? {min:pv.min, max:pv.max} : null};
    localStorage.setItem(VIEW_KEY, JSON.stringify(views));
  } catch(e){}
}
function manualScale(){ try { return chart.priceScale('right').options().autoScale === false; } catch(e){ return false; } }
function saveViewSoon(){ clearTimeout(viewTimer); viewTimer = setTimeout(saveCurrentView, 250); }
function lockView(ms){
  viewLock = true; clearTimeout(viewUnlockTimer);
  viewUnlockTimer = setTimeout(() => { viewLock = false; }, ms);
}
chart.timeScale().subscribeVisibleLogicalRangeChange(() => {
  requestPaint();                         // оверлей следует за шкалой: иначе линии стоят по старой геометрии
  if (viewLock) return;
  clearTimeout(viewTimer); viewTimer = setTimeout(saveCurrentView, 300);
});
window.addEventListener('pagehide', () => { clearTimeout(viewTimer); saveCurrentView(true); });
document.addEventListener('visibilitychange', () => { if (document.hidden){ clearTimeout(viewTimer); saveCurrentView(true); } });

function buildSeries(){
  const newKey = state.sym + '|' + state.tf;
  const sv0 = views[newKey];
  const sv = isObj(sv0) && [sv0.from, sv0.to].every(Number.isFinite) && sv0.to > sv0.from && Math.abs(sv0.to) <= 1e5 && Math.abs(sv0.from) <= 1e5 ? sv0 : null;
  lockView(600);
  if (series) chart.removeSeries(series);
  const d = cur();
  series = chart.addCandlestickSeries({
    ...candleOpts(),                 // цвета свечей — индикатор «Свечи»
    priceFormat:{type:'price', precision:d.precision, minMove:d.minMove},
    // цвет по последней свече (у белой бычьей свечи метка иначе была бы белой и невидимой)
    lastValueVisible:true, priceLineVisible:true, priceLineWidth:1,
    priceLineStyle:LightweightCharts.LineStyle.Dotted,
    autoscaleInfoProvider: original => priceView ? {priceRange: inner(priceView)} : original()
  });
  series.setData(candles());
  syncLastColor();
  priceLines = [];
  drawLines();
  viewKey = newKey;
  const n = candles().length;
  let restored = false;
  if (sv && n){
    try {
      chart.timeScale().setVisibleLogicalRange({from:n + sv.from, to:n + sv.to});
      priceView = isObj(sv.pv) && Number.isFinite(sv.pv.min) && Number.isFinite(sv.pv.max) && sv.pv.max > sv.pv.min ? {min:sv.pv.min, max:sv.pv.max} : null;
      chart.priceScale('right').applyOptions({autoScale: true});
      applyScale(); restored = true;
    } catch(e){ restored = false; }
  }
  if (!restored){
    priceView = null; applyScale();
    chart.timeScale().fitContent();
    if (n > 220) chart.timeScale().setVisibleLogicalRange({from:n - 220, to:n + 45});
  }
  renderLegend(); renderFibTable(); renderSide();
  syncAutoBtn();
  requestPaint();
}

function drawLines(){
  priceLines.forEach(l => series.removePriceLine(l));
  priceLines = [];
  const d = cur(); if (!d || !on('dal')) return;
  const c = cfg('dal');
  FAMILIES.forEach(f => {
    const lv = d.levels[f];
    if (!c.fam[f] || !lv || !lv.complete) return;
    ['VAH','POC','VAL'].forEach(k => {
      if (!c.ln[k] || lv[k] == null) return;
      priceLines.push(series.createPriceLine({price:lv[k], color:COLORS[k], lineWidth:1, lineVisible:false,
        lineStyle:LightweightCharts.LineStyle.Solid, axisLabelVisible:c.axis, title:'',
        axisLabelColor:'#ffffff', axisLabelTextColor:COLORS[k]}));
    });
  });
}

let paintQueued = false;
function requestPaint(){ if (!paintQueued){ paintQueued = true; requestAnimationFrame(() => { paintQueued = false; paint(); }); } }

function xOfTime(t){
  const cd = candles(); if (!cd.length) return null;
  const ts = chart.timeScale();
  if (t <= cd[0].time) return ts.logicalToCoordinate(0) - 1e4 * (t < cd[0].time);
  let lo = 0, hi = cd.length - 1;
  while (lo < hi){ const m = (lo + hi + 1) >> 1; if (cd[m].time <= t) lo = m; else hi = m - 1; }
  // координата по времени баров самого графика, а не по индексу: индекс мог разъехаться с данными серии
  const x0 = ts.timeToCoordinate(cd[lo].time);
  if (x0 == null) return ts.logicalToCoordinate(lo);
  if (lo + 1 >= cd.length) return x0;
  const x1 = ts.timeToCoordinate(cd[lo + 1].time);
  if (x1 == null) return x0;
  return x0 + (t - cd[lo].time) / (cd[lo + 1].time - cd[lo].time) * (x1 - x0);
}

function rsiTimeCoordinate(tf){
  const last = candles().slice(-1)[0];
  return t => !last || t >= last.time + 60 * +state.tf ? null :
    xOfTime(+tf > +state.tf ? Math.min(t + 60 * (+tf - +state.tf), last.time) : t);
}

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
  if (!series) return;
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
function xEnd(W, extra){
  const pd = pdLayout(W);
  return Math.min(W - 4, lastX(W) + (extra == null ? 28 : extra), pd ? pd.colL - 4 : Infinity);
}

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
  if (!series || !cur()) return;
  const W = plotWidth(w), H = h - 26;
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.clip();
  ctx.font = FONT;
  ctx.textBaseline = 'middle';
  const T = cur().tools || {};
  LBLQ = []; RESERVED = [];
  if (on('poi')) paintPoi(ctx, T, W, H);
  if (on('fvg')) paintFvg(ctx, T, W, H);
  if (on('blocks')) paintBlocks(ctx, T, W, H);
  if (on('structure')) paintStructure(ctx, T, W, H);
  if (on('liq')) paintLiq(ctx, T, W, H);
  if (on('fibdiv')) paintFib(ctx, T, W, H);
  if (on('sess')) paintSess(ctx, T, W, H);
  if (on('dal')) paintDal(ctx, W, H);
  if (on('mtfema')) MTFEMA.paint(ctx, W, H, cfg('mtfema'), {
    candles: candles(), byTf: cur().candles, chartTf: String(state.tf),
    xOfIndex: i => chart.timeScale().logicalToCoordinate(i), yOfPrice: yOf,
    fmt: p => fmt(p, cur().precision), rec,
    tfName: tf => TF_NAME[tf || state.tf] || (tf || state.tf)});
  flushLabels(ctx, W, H);
  // тексты рисунков — под свечами, чтобы не перекрывать их; сами фигуры — поверх
  if (typeof paintDrawingTexts === 'function') paintDrawingTexts(ctx, W, H, state.manualFib);
  paintCandlesTop(ctx, W, H);        // свечи поверх зон и подписей (индикатор «Свечи»)
  if (typeof paintDrawings === 'function') paintDrawings(ctx, W, H, state.manualFib);   // рисунки пользователя (draw.js) — поверх свечей
  if (on('rsi') && cfg('rsi').onChart){
    const c = cfg('rsi');
    const tfs = new Set([1, 2, 3].filter(n => c['tf' + n + 'On']).map(n => c['tf' + n]));
    tfs.forEach(tf => RSI.paintPrice(ctx, c, cur().candles[tf] || [], rsiTimeCoordinate(tf), yOf, W, TF_NAME[tf] || tf, rec));
  }
  ctx.restore();
  if (on('rsi')){
    const c = cfg('rsi'), tf = c.tf === 'chart' ? state.tf : c.tf;
    RSI.paintPane(el('rsiCanvas'), c, cur().candles[tf] || [], rsiTimeCoordinate(tf), w, W, rec, TF_NAME[tf] || tf);
  }
}

const yOf = p => series.priceToCoordinate(p);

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
      RESERVED.push([x - tw / 2 - 2, ly - 6, x + tw / 2 + 2, ly + 6], [x - 4, y - 4, x + 4, y + 4]);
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

// перерисовка при любом изменении масштаба (в т.ч. перетаскивании шкалы цены)
let lastSig = '';
(function watch(){
  if (series && candles().length){
    const cd = candles(), ref = cd[cd.length - 1].close;
    const sig = [series.priceToCoordinate(ref), series.priceToCoordinate(ref * 1.01),
                 chart.timeScale().logicalToCoordinate(0), chart.timeScale().width()].join('|');
    if (sig !== lastSig){ lastSig = sig; paint(); if (!viewLock){ saveViewSoon(); syncAutoBtn(); } }
  }
  requestAnimationFrame(watch);
})();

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
  const bar = p && p.seriesData && series ? p.seriesData.get(series) : null;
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
  if (pane.hidden !== hidden){ pane.hidden = hidden; fit(); }
  save(); if (series) series.applyOptions(candleOpts()); drawLines(); renderLegend(); renderFibTable(); renderSide(); requestPaint();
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
  editing = 'manualFib'; fibTemplate = null;
  draft = clone(target?.levels ? {levels: target.levels} : state.manualFib);
  el('setTitle').textContent = 'Ручная сетка Фибоначчи';
  el('setModal').querySelector('[role=dialog]').setAttribute('aria-label', 'Ручная сетка Фибоначчи');
  renderSettings(); openModal('setModal', el('fibNewLevel'));
}
function renderSettings(){
  const box = el('setBody'); box.innerHTML = '';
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
  } else state.cfg[editing] = draft;
  closeModals(); changed();
};
el('setReset').title = 'сбрасывает поля в окне; применится после Ок';
el('setReset').onclick = () => { draft = clone(editing === 'manualFib' ? MANUAL_FIB_DEFAULTS : CAT[editing].defaults); renderSettings(); };
el('rsiSettings').onclick = () => openSettings('rsi');

function renderTop(){
  const d = cur();
  el('symBtn').textContent = d ? d.label : '—';
  const menu = el('symMenu'); menu.innerHTML = '';
  Object.keys(DATA).forEach(s => {
    const li = document.createElement('div'); li.className = 'li';
    li.innerHTML = `<b>${DATA[s].label}</b>`;
    li.onclick = () => { clearTimeout(viewTimer); saveCurrentView(true); state.sym = s; menu.classList.remove('open'); save(); renderTop(); buildSeries(); };
    keyAct(li, li.onclick);
    menu.appendChild(li);
  });
  const tw = el('tfs'); tw.innerHTML = '';
  TFLIST.forEach(([label, key]) => {
    const b = document.createElement('button');
    b.className = 'tb' + (key === state.tf ? ' on' : '');
    b.textContent = label;
    b.onclick = () => { clearTimeout(viewTimer); saveCurrentView(true); state.tf = key; save(); renderTop(); buildSeries(); };
    b.setAttribute('aria-label', 'Таймфрейм ' + label); b.setAttribute('aria-pressed', key === state.tf ? 'true' : 'false');
    tw.appendChild(b);
  });
}
el('symBtn').onclick = e => { e.stopPropagation(); el('symMenu').classList.toggle('open'); };
document.addEventListener('click', () => el('symMenu').classList.remove('open'));
el('sideBtn').onclick = () => { state.side = !state.side; save(); renderSide(); setTimeout(fit, 0); };

function paneH(){ let th = 26; try { th = chart.timeScale().height() || 26; } catch(e){} return Math.max(1, el('chart').clientHeight - th); }
function curRange(){
  if (!series) return null;
  const a = series.coordinateToPrice(0), b = series.coordinateToPrice(paneH());
  return (a == null || b == null) ? null : {min:Math.min(a, b), max:Math.max(a, b)};
}
// priceView — ВИДИМЫЙ диапазон (весь край-в-край). Шкала добавляет к диапазону автомасштаба
// поля сверху/снизу, поэтому отдаём ей диапазон, уже «ужатый» на эти поля — иначе после
// перезагрузки или каждого сдвига кнопками график слегка отъезжал/сжимался.
function inner(v){
  let m = {top: .2, bottom: .1};
  try { m = chart.priceScale('right').options().scaleMargins || m; } catch(e){}
  const h = v.max - v.min;
  return {minValue: v.min + h * m.bottom, maxValue: v.max - h * m.top};
}
function applyScale(){
  if (!series) return;
  const v = priceView;
  series.applyOptions({autoscaleInfoProvider: original => v ? {priceRange: inner(v)} : original()});
}
function nudge(dPx){
  const r = (manualScale() ? curRange() : priceView) || curRange(); if (!r) return;
  chart.priceScale('right').applyOptions({autoScale: true});
  const step = (r.max - r.min) / paneH() * dPx;
  priceView = {min:r.min + step, max:r.max + step};
  applyScale(); syncAutoBtn(); requestPaint(); saveViewSoon();
}
function resetView(){ priceView = null; chart.priceScale('right').applyOptions({autoScale: true}); applyScale(); syncAutoBtn(); requestPaint(); saveViewSoon(); }
function syncAutoBtn(){ el('autoBtn').classList.toggle('on', priceView === null && !manualScale()); }
(function bindVerticalPan(){
  const host = el('chartWrap');
  host.addEventListener('wheel', e => {
    if (!e.shiftKey) return;
    e.preventDefault(); e.stopPropagation(); nudge(e.deltaY * 0.6);
  }, {passive:false, capture:true});
  host.addEventListener('mousedown', e => {
    if (!e.shiftKey || e.button !== 0) return;
    e.preventDefault(); e.stopPropagation();
    let last = e.clientY; host.style.cursor = 'ns-resize';
    const up = () => { host.style.cursor = ''; window.removeEventListener('mousemove', mv); window.removeEventListener('mouseup', up); window.removeEventListener('blur', up); };
    const mv = ev => { if (ev.buttons === 0){ up(); return; } nudge(ev.clientY - last); last = ev.clientY; };
    window.addEventListener('mousemove', mv); window.addEventListener('mouseup', up); window.addEventListener('blur', up);
  }, true);
})();
el('upBtn').onclick = () => nudge(-paneH() * 0.12);
el('downBtn').onclick = () => nudge(paneH() * 0.12);
el('autoBtn').onclick = resetView;

function fit(){
  chart.applyOptions({width:el('chart').clientWidth, height:el('chart').clientHeight});
  requestPaint();
}
new ResizeObserver(fit).observe(el('chartWrap'));

const TICK_MS = 15000;
let lastOkTs = 0;
function setStatus(text, bad){ const s = el('stamp'); s.textContent = text; s.style.color = bad ? '#c62828' : 'var(--muted)'; }
async function api(path){
  const ac = new AbortController(), to = setTimeout(() => ac.abort(), 15000);
  try {
    const r = await fetch(path + (path.indexOf('?') < 0 ? '?' : '&') + '_=' + Date.now(), {cache:'no-store', signal:ac.signal});
    if (!r.ok) throw new Error(path + ' → HTTP ' + r.status);
    return await r.json();
  } finally { clearTimeout(to); }
}
function applySnapshot(snap){
  if (!snap || !snap.symbols || !Object.keys(snap.symbols).length){
    setStatus('нет данных', true);
    throw new Error('empty snapshot');
  }
  clearTimeout(viewTimer); saveCurrentView();
  DATA = snap.symbols; markupRev = snap.markupRev; RSI.invalidate();
  const c = snap.config || {};
  el('cfgVa').textContent = c.va != null ? c.va : '—';
  el('cfgRows').textContent = c.rows != null ? c.rows : '—';
  if (!state.sym || !DATA[state.sym]) state.sym = Object.keys(DATA)[0];
  if (!TFLIST.some(t => t[1] === state.tf)) state.tf = '60';
  el('rsiPane').hidden = !on('rsi');
  renderTop(); buildSeries(); fit();
}
function syncLastColor(){
  const b = candles().slice(-1)[0]; if (!series || !b) return;
  const col = b.close >= b.open ? '#089981' : '#f23645';
  if (series.options().priceLineColor !== col) series.applyOptions({priceLineColor: col});
}
function applyTick(tick){
  let touched = false, reset = false, rsiTouched = false, rsiCurrentTouched = false;
  Object.keys(tick.last || {}).forEach(sym => {
    const d = DATA[sym]; if (!d) return;
    Object.keys(tick.last[sym]).forEach(tf => {
      const arr = d.candles[tf]; if (!arr) return;
      tick.last[sym][tf].forEach(bar => {
        const i = arr.length - 1;
        const cur = sym === state.sym && tf === state.tf && series;
        if (i >= 0 && arr[i].time === bar.time){ arr[i] = bar; rsiTouched = true; if (sym === state.sym) rsiCurrentTouched = true; if (cur){ series.update(bar); touched = true; } }
        else if (i < 0 || bar.time > arr[i].time){ arr.push(bar); rsiTouched = true; if (sym === state.sym) rsiCurrentTouched = true; if (cur){ series.update(bar); touched = true; } }
        else if (i >= 1 && arr[i - 1].time === bar.time){
          // сервер сверил прошлую свечу с официальной минуткой биржи
          const o = arr[i - 1];
          if (o.open !== bar.open || o.high !== bar.high || o.low !== bar.low || o.close !== bar.close){
            arr[i - 1] = bar; rsiTouched = true; if (sym === state.sym) rsiCurrentTouched = true; if (cur) reset = true;
          }
        }
      });
    });
  });
  if (reset && series){ series.setData(candles()); touched = true; }
  if (rsiTouched) RSI.invalidate();
  if (rsiCurrentTouched && on('rsi')) requestPaint();
  if (touched){ syncLastColor(); renderOhlc(null); requestPaint(); }
  if (tick.live) LIVE.status = tick.live;
  lastDataTs = tick.ts || lastDataTs;
}

const MODE_TXT = {ws: 'WS', 'ws-alt': 'WS · запасной домен', rest: 'REST ~1 с', poll: 'опрос 15 с', start: 'подключение…'};
const LIVE = {es: null, lastMsg: 0, status: null};
let lastDataTs = 0;
function renderStatus(){
  const st = LIVE.status || {}, now = Date.now();
  const viaStream = now - LIVE.lastMsg < 5000;
  if (!viaStream && now - lastOkTs > 20000){
    const silent = Math.round((now - lastOkTs) / 1000);
    setStatus(lastOkTs ? 'нет связи с сервером · ' + silent + ' с' : 'сервер не отвечает', true);
    return;
  }
  const mode = MODE_TXT[st.mode] || st.mode || '';
  const age = lastDataTs ? Math.max(0, Math.round(now / 1000 - lastDataTs)) : null;
  const bad = st.mode === 'poll' || (age != null && age > 120);
  setStatus('live · ' + mode + (viaStream ? '' : ' · без потока') + (age != null && age > 3 ? ' · ' + age + ' с' : ''), bad);
  el('stamp').dataset.mode = st.mode || '';
  el('stamp').dataset.stream = viaStream ? '1' : '0';
}
let snapBusy = false, snapLastTry = 0;
function onStreamData(tick){
  LIVE.lastMsg = Date.now(); lastOkTs = Date.now();
  if (markupRev !== null && tick.markupRev !== markupRev){
    const now = Date.now();
    if (!snapBusy && now - snapLastTry > 10000){
      snapBusy = true; snapLastTry = now;
      api('/api/snapshot').then(applySnapshot).catch(() => {}).finally(() => { snapBusy = false; });
    }
    if (tick.live) LIVE.status = tick.live;
    return;
  }
  applyTick(tick);
}
function openStream(){
  if (!window.EventSource) return;
  try {
    const es = new EventSource('/api/stream');
    LIVE.es = es;
    es.onmessage = ev => { try { onStreamData(JSON.parse(ev.data)); } catch(e){} };
    es.onerror = () => {
      try { es.close(); } catch(e){}
      if (LIVE.es === es) LIVE.es = null;
      clearTimeout(LIVE.reopen);
      LIVE.reopen = setTimeout(openStream, 4000);
    };
  } catch(e){}
}
window.__onStreamData = onStreamData;   // для автотестов

let pulling = false;
async function pull(){
  if (pulling) return;
  if (Date.now() - LIVE.lastMsg < 5000) return;
  pulling = true;
  try {
    const tick = await api('/api/tick');
    if (markupRev !== null && tick.markupRev !== markupRev) applySnapshot(await api('/api/snapshot'));
    else applyTick(tick);
    lastOkTs = Date.now();
  } catch (e) {}
  finally { pulling = false; }
}
(async function boot(){
  let wait = 2;
  for (;;){
    try {
      applySnapshot(await api('/api/snapshot'));
      lastOkTs = Date.now(); setStatus('live');
      break;
    } catch (e) {
      for (let n = wait; n > 0; n--){
        setStatus('нет связи, повтор через ' + n + ' с', true);
        await new Promise(r => setTimeout(r, 1000));
      }
      wait = Math.min(wait * 2, 30);
    }
  }
  openStream();
  setInterval(pull, TICK_MS);
  setInterval(renderStatus, 1000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) pull(); });
})();

// для автотестов: текущие линии DAL
window.dalLines = () => priceLines.map(l => l.options());
