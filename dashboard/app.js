(function initializeDashboardCore(window, document, LightweightCharts, MTFEMA) {
const localStorage = window.localStorage;
const requestAnimationFrame = window.requestAnimationFrame.bind(window);
const ResizeObserver = window.ResizeObserver;
const setTimeout = (...args) => window.setTimeout(...args);
const clearTimeout = (...args) => window.clearTimeout(...args);
let DATA = {};
let markupRev = null;
const BOX_MIN_PX = 187, BOX_MAX_PX = 533, BOX_BARS = 37, RECENT_BARS = 24;
const appIntegrations = {settings: null, painter: () => {}, candleOptions: () => ({})};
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
    ...appIntegrations.candleOptions(), // цвета свечей — индикатор «Свечи»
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
  appIntegrations.settings?.renderLegend();
  appIntegrations.settings?.renderFibTable();
  appIntegrations.settings?.renderSide();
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
function requestPaint(){ if (!paintQueued){ paintQueued = true; requestAnimationFrame(() => { paintQueued = false; appIntegrations.painter(); }); } }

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
function rsiConfigFor(tf, data, config){
  const last = data[data.length - 1];
  const duration = Number(tf) * 60;
  return {...config, lastCandleClosed: !!last && Number.isFinite(last.time) &&
    Number.isFinite(duration) && last.time + duration <= Date.now() / 1000};
}

function renderTop(){
  const d = cur();
  el('symBtn').textContent = d ? d.label : '—';
  const menu = el('symMenu'); menu.innerHTML = '';
  Object.keys(DATA).forEach(s => {
    const li = document.createElement('div'); li.className = 'li';
    li.innerHTML = `<b>${DATA[s].label}</b>`;
    li.onclick = () => { clearTimeout(viewTimer); saveCurrentView(true); state.sym = s; menu.classList.remove('open'); save(); renderTop(); buildSeries(); };
    appIntegrations.settings?.keyAct(li, li.onclick);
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
el('sideBtn').onclick = () => { state.side = !state.side; save(); appIntegrations.settings?.renderSide(); setTimeout(fit, 0); };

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

// для автотестов: текущие линии DAL
window.dalLines = () => priceLines.map(l => l.options());

let lastSig = '';

function syncLastColor(){
const b = candles().slice(-1)[0]; if (!series || !b) return;
const col = b.close >= b.open ? '#089981' : '#f23645';
if (series.options().priceLineColor !== col) series.applyOptions({priceLineColor: col});
}
(function watch(){
if (series && candles().length){
  const cd = candles(), ref = cd[cd.length - 1].close;
  const sig = [series.priceToCoordinate(ref), series.priceToCoordinate(ref * 1.01),
               chart.timeScale().logicalToCoordinate(0), chart.timeScale().width()].join('|');
  if (sig !== lastSig){ lastSig = sig; requestPaint(); if (!viewLock) { saveViewSoon(); syncAutoBtn(); } }
}
requestAnimationFrame(watch);
})();

window.AppCore = Object.freeze({
state, CATALOG, CAT, COLORS, FAMILIES, TITLES, TFLIST, TF_COL, FIB_ALL, FIB_KEY, ROLE_LABEL, SOON,
MANUAL_FIB_DEFAULTS, LS_KEY, VIEW_KEY,
BOX_GEOMETRY: {min:BOX_MIN_PX, max:BOX_MAX_PX, bars:BOX_BARS, recent:RECENT_BARS},
get DATA(){ return DATA; },
get markupRev(){ return markupRev; },
get chart(){ return chart; },
get series(){ return series; },
get views(){ return views; },
set views(value){ views = value; },
get priceLines(){ return priceLines; },
get priceView(){ return priceView; },
clone, el, cfg, on, save, fmt, cur, candles, isObj, deepMerge,
buildSeries, drawLines, requestPaint, xOfTime, rsiTimeCoordinate, rsiConfigFor,
renderTop, fit, manualScale, curRange, saveCurrentView, saveViewSoon, lockView,
flushView(){ clearTimeout(viewTimer); saveCurrentView(); },
nudge, resetView, syncAutoBtn, syncLastColor,
setData(data, revision){ DATA = data; markupRev = revision; },
connect({settings, painter, candleOptions}){
  appIntegrations.settings = settings;
  appIntegrations.painter = painter;
  appIntegrations.candleOptions = candleOptions;
}
});

Object.assign(window, {
CATALOG, CAT, MANUAL_FIB_DEFAULTS, TFLIST, VIEW_KEY, LS_KEY,
el, cfg, save, clone, candles, buildSeries, renderTop, requestPaint, paneH, xOfTime
});
Object.defineProperties(window, {
state: {configurable:true, get:() => state},
DATA: {configurable:true, get:() => DATA, set:value => { DATA = value; }},
markupRev: {configurable:true, get:() => markupRev, set:value => { markupRev = value; }},
chart: {configurable:true, get:() => chart},
series: {configurable:true, get:() => series},
views: {configurable:true, get:() => views, set:value => { views = value; }}
});
})(window, document, LightweightCharts, MTFEMA);
