window.DashboardFactories.createLiveModule = function createLiveModule(core, settings, environment) {
const {window, document, RSI} = environment;
const {el, state, TFLIST, on, candles} = core;
const TICK_MS = 15000;
let lastOkTs = 0;
const Date = window.Date, AbortController = window.AbortController;
const setTimeout = (...args) => window.setTimeout(...args);
const clearTimeout = (...args) => window.clearTimeout(...args);
const setInterval = (...args) => window.setInterval(...args);
const fetch = (...args) => window.fetch(...args);
const MAX_VERSIONED_EVENTS = 128, MAX_VERSIONED_BYTES = 2 * 1024 * 1024, MAX_RETIRED_INSTANCES = 32;
let markupStatus = null;
let position = null, versionPending = null, versionGeneration = 0, statusSerial = 0;
const retiredInstances = [];
function versionOf(payload){
  const keys = ['instanceId', 'stateVersion', 'baseVersion'];
  if (!keys.some(key => Object.prototype.hasOwnProperty.call(payload, key))) return null;
  const {instanceId, stateVersion, baseVersion} = payload;
  if (typeof instanceId !== 'string' || !instanceId || !Number.isSafeInteger(stateVersion) || stateVersion < 0 ||
      !(baseVersion === null || (Number.isSafeInteger(baseVersion) && baseVersion >= 0 && baseVersion <= stateVersion))){
    throw new Error('invalid version metadata');
  }
  return {instanceId, stateVersion, baseVersion};
}
function retireInstance(instanceId){
  if (!instanceId || retiredInstances.includes(instanceId)) return;
  retiredInstances.push(instanceId);
  if (retiredInstances.length > MAX_RETIRED_INSTANCES) retiredInstances.shift();
}
function setStatus(text, bad){
  const freshness = markupStatus && markupStatus[state.sym];
  const stale = freshness && freshness.stale === true;
  const warnings = [];
  if (stale && freshness.error != null) warnings.push('ошибка расчёта разметки');
  if (stale && Array.isArray(freshness.historyMissing) && freshness.historyMissing.length) warnings.push('неполная история');
  if (stale && !warnings.length) warnings.push('разметка устарела');
  const s = el('stamp'); s.textContent = [text, ...warnings].join(' · '); s.style.color = bad || stale ? '#c62828' : 'var(--muted)';
}
function updateMarkupStatus(payload, replace = false){
  if (Object.prototype.hasOwnProperty.call(payload, 'markupStatus')){
    markupStatus = payload.markupStatus;
    return true;
  }
  if (replace) markupStatus = null;
  return false;
}
async function api(path){
  const ac = new AbortController(), to = setTimeout(() => ac.abort(), 15000);
  try {
    const r = await fetch(path + (path.indexOf('?') < 0 ? '?' : '&') + '_=' + Date.now(), {cache:'no-store', signal:ac.signal});
    if (!r.ok) throw new Error(path + ' → HTTP ' + r.status);
    return await r.json();
  } finally { clearTimeout(to); }
}
function applySnapshot(snap, preserveStatus = false){
  if (!snap || !snap.symbols || !Object.keys(snap.symbols).length){
    setStatus('нет данных', true);
    throw new Error('empty snapshot');
  }
  const version = versionOf(snap);
  if (version && version.baseVersion !== null) throw new Error('snapshot is not full');
  core.flushView();
  core.setData(snap.symbols, snap.markupRev); RSI.invalidate();
  position = version;
  const c = snap.config || {};
  el('cfgVa').textContent = c.va != null ? c.va : '—';
  el('cfgRows').textContent = c.rows != null ? c.rows : '—';
  if (!state.sym || !core.DATA[state.sym]) state.sym = Object.keys(core.DATA)[0];
  if (!preserveStatus) updateMarkupStatus(snap, true);
  if (!TFLIST.some(t => t[1] === state.tf)) state.tf = '60';
  el('rsiPane').hidden = !on('rsi');
  core.renderTop(); core.buildSeries(); core.fit();
  renderStatus();
}
function applyTick(tick){
  let touched = false, reset = false, rsiTouched = false, rsiCurrentTouched = false;
  Object.keys(tick.last || {}).forEach(sym => {
    const d = core.DATA[sym]; if (!d) return;
    Object.keys(tick.last[sym]).forEach(tf => {
      const arr = d.candles[tf]; if (!arr) return;
      tick.last[sym][tf].forEach(bar => {
        const i = arr.length - 1;
        const cur = sym === state.sym && tf === state.tf && core.series;
        if (i >= 0 && arr[i].time === bar.time){ arr[i] = bar; rsiTouched = true; if (sym === state.sym) rsiCurrentTouched = true; if (cur){ core.series.update(bar); touched = true; } }
        else if (i < 0 || bar.time > arr[i].time){ arr.push(bar); rsiTouched = true; if (sym === state.sym) rsiCurrentTouched = true; if (cur){ core.series.update(bar); touched = true; } }
        else if (i >= 1 && arr[i - 1].time === bar.time){
          // сервер сверил прошлую свечу с официальной минуткой биржи
          const o = arr[i - 1];
          if (o.open !== bar.open || o.high !== bar.high || o.low !== bar.low || o.close !== bar.close || o.volume !== bar.volume){
            arr[i - 1] = bar; rsiTouched = true; if (sym === state.sym) rsiCurrentTouched = true; if (cur) reset = true;
          }
        }
      });
    });
  });
  if (reset && core.series){ core.series.setData(candles()); touched = true; }
  if (rsiTouched) RSI.invalidate();
  if (rsiCurrentTouched && on('rsi')) core.requestPaint();
  if (touched){ core.syncLastColor(); settings.renderOhlc(null); core.requestPaint(); }
}

const MODE_TXT = {ws: 'WS', 'ws-alt': 'WS · запасной домен', rest: 'REST ~1 с', poll: 'опрос 15 с', start: 'подключение…'};
const LIVE = {es: null, lastMsg: 0, status: null};
let lastDataTs = 0;
function renderStatus(){
  if (syncError || liveError){
    setStatus(syncError ? 'ошибка синхронизации · повтор через 10 с' : liveError, true);
    return;
  }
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
let syncBusy = false, syncRetry = null, syncError = null, liveError = null, streamSerial = 0, streamOpened = false;
let legacyAllowed = false, legacyEvidence = false;

function startVersionSync(instanceId){
  if (!versionPending || versionPending.instanceId !== instanceId){
    if (versionPending) retireInstance(versionPending.instanceId);
    if (position && position.instanceId !== instanceId) retireInstance(position.instanceId);
    versionPending = {instanceId, generation: ++versionGeneration, events: [], bytes: 0, droppedThrough: -1};
  }
  if (!syncBusy && syncRetry === null) synchronizeVersioned();
}

function bufferVersioned(tick, version){
  const pending = versionPending;
  const data = {markupRev: tick.markupRev, last: tick.last};
  const size = JSON.stringify(data).length * 2;
  if (pending.events.length >= MAX_VERSIONED_EVENTS || pending.bytes + size > MAX_VERSIONED_BYTES){
    pending.droppedThrough = Math.max(pending.droppedThrough, version.stateVersion,
      ...pending.events.map(event => event.version.stateVersion));
    pending.events = [];
    pending.bytes = 0;
    return;
  }
  pending.events.push({tick: data, version});
  pending.bytes += size;
}

async function synchronizeVersioned(){
  syncBusy = true;
  let legacyHandoff = false;
  try {
    for (let attempt = 0; attempt < 3 && versionPending; attempt++){
      const generation = versionPending.generation, statusAtRequest = statusSerial;
      let snapshot;
      try {
        snapshot = await api('/api/snapshot');
      } catch (e) {
        if (versionPending && generation !== versionPending.generation) continue;
        throw e;
      }
      if (!versionPending || generation !== versionPending.generation) continue;
      const version = versionOf(snapshot), pending = versionPending;
      if (!version && legacyAllowed && legacyEvidence){
        if (position) retireInstance(position.instanceId);
        position = null; versionPending = null; legacyAllowed = false; legacyEvidence = false;
        legacyHandoff = true;
        return;
      }
      if (!version || version.baseVersion !== null || version.instanceId !== pending.instanceId ||
          (position && position.instanceId === version.instanceId && version.stateVersion < position.stateVersion) ||
          version.stateVersion < pending.droppedThrough) continue;
      let nextVersion = version.stateVersion;
      const replay = [];
      let compatible = true;
      for (const event of pending.events){
        if (event.version.stateVersion <= nextVersion) continue;
        if (event.version.baseVersion !== nextVersion || event.tick.markupRev !== snapshot.markupRev){
          compatible = false;
          break;
        }
        replay.push(event);
        nextVersion = event.version.stateVersion;
      }
      if (!compatible) continue;
      if (position && position.instanceId !== version.instanceId) retireInstance(position.instanceId);
      applySnapshot(snapshot, statusAtRequest !== statusSerial);
      for (const event of replay){
        applyTick(event.tick);
        position = event.version;
      }
      versionPending = null;
      lastOkTs = Date.now(); syncError = null; liveError = null;
      renderStatus();
      return;
    }
    if (versionPending) throw new Error('versioned snapshot did not converge');
  } catch (e) {
    syncError = e; renderStatus();
    syncRetry = setTimeout(() => { syncRetry = null; synchronizeVersioned(); }, 10000);
  } finally {
    syncBusy = false;
    if (legacyHandoff) synchronize();
  }
}

async function synchronize(){
  syncBusy = true;
  try {
    for (let snapshotTry = 0; snapshotTry < 3; snapshotTry++){
      const snapshot = await api('/api/snapshot');
      if (versionPending) return;
      const version = versionOf(snapshot);
      if (version){ startVersionSync(version.instanceId); return; }
      for (let tickTry = 0; tickTry < 3; tickTry++){
        const serial = streamSerial;
        const tick = await api('/api/tick');
        if (versionPending) return;
        const tickVersion = versionOf(tick);
        if (tickVersion){ startVersionSync(tickVersion.instanceId); return; }
        if (serial !== streamSerial) continue;
        if (tick.markupRev !== snapshot.markupRev) break;
        applySnapshot(snapshot);
        observeStatus(tick);
        applyTick(tick);
        lastOkTs = Date.now();
        syncError = null;
        liveError = null;
        renderStatus();
        return;
      }
    }
    throw new Error('snapshot and tick did not converge');
  } catch (e) {
    if (versionPending) return;
    syncError = e;
    renderStatus();
    syncRetry = setTimeout(() => {
      syncRetry = null;
      if (versionPending) synchronizeVersioned(); else synchronize();
    }, 10000);
  } finally {
    syncBusy = false;
    if (versionPending && syncRetry === null) synchronizeVersioned();
  }
}

function observeStatus(tick){
  if (tick.live) LIVE.status = tick.live;
  if (tick.ts) lastDataTs = tick.ts;
  const changed = updateMarkupStatus(tick);
  if (tick.live || changed) renderStatus();
}

function receiveTick(tick, acceptStatus = true){
  const version = versionOf(tick);
  if (version && retiredInstances.includes(version.instanceId)) return;
  if (acceptStatus) observeStatus(tick);
  if (version){
    if (versionPending){
      if (versionPending.instanceId !== version.instanceId) startVersionSync(version.instanceId);
      bufferVersioned(tick, version);
      return;
    }
    if (!position || position.instanceId !== version.instanceId){
      startVersionSync(version.instanceId);
      bufferVersioned(tick, version);
      return;
    }
    if (version.stateVersion <= position.stateVersion) return;
    if (version.baseVersion === position.stateVersion && tick.markupRev === core.markupRev){
      applyTick(tick);
      position = version;
      return;
    }
    startVersionSync(version.instanceId);
    bufferVersioned(tick, version);
    return;
  }
  if (position || versionPending) return;
  if (syncBusy || syncRetry !== null) return;
  if (core.markupRev !== null && tick.markupRev !== core.markupRev){
    synchronize();
    return;
  }
  applyTick(tick);
}

function onStreamData(tick){
  const version = versionOf(tick);
  if (version && retiredInstances.includes(version.instanceId)) return;
  LIVE.lastMsg = Date.now(); lastOkTs = Date.now();
  liveError = null;
  streamSerial++;
  if (tick.live || Object.prototype.hasOwnProperty.call(tick, 'markupStatus')) statusSerial++;
  receiveTick(tick);
}
function openStream(){
  if (!window.EventSource) return;
  try {
    const es = new window.EventSource('/api/stream');
    LIVE.es = es;
    es.onopen = () => {
      liveError = null;
      legacyAllowed = streamOpened && !!position;
      legacyEvidence = false;
      if (streamOpened && versionPending) versionPending.generation = ++versionGeneration;
      if (streamOpened && !syncBusy && syncRetry === null){
        if (position) startVersionSync(position.instanceId); else synchronize();
      }
      streamOpened = true;
    };
    es.onmessage = ev => {
      if (LIVE.es !== es) return;
      try {
        const tick = JSON.parse(ev.data);
        const version = versionOf(tick);
        if (version && retiredInstances.includes(version.instanceId)) return;
        if (legacyAllowed){
          legacyEvidence = version === null;
          if (legacyEvidence && versionPending && syncRetry !== null){
            clearTimeout(syncRetry); syncRetry = null; synchronizeVersioned();
          }
        }
        onStreamData(tick);
      }
      catch(e){ liveError = 'ошибка данных потока'; renderStatus(); }
    };
    es.onerror = () => {
      es.close();
      if (LIVE.es === es) LIVE.es = null;
      clearTimeout(LIVE.reopen);
      liveError = 'ошибка потока · переподключение'; renderStatus();
      LIVE.reopen = setTimeout(openStream, 4000);
    };
  } catch(e){
    liveError = 'ошибка подключения к потоку'; renderStatus();
    clearTimeout(LIVE.reopen);
    LIVE.reopen = setTimeout(openStream, 4000);
  }
}
let pulling = false;
async function pull(force = false){
  if (pulling || syncBusy || syncRetry !== null) return;
  if (!force && Date.now() - LIVE.lastMsg < 5000) return;
  pulling = true;
  const serial = streamSerial, generation = versionGeneration, instance = position && position.instanceId;
  try {
    const tick = await api('/api/tick');
    if (generation !== versionGeneration || instance !== (position && position.instanceId)) return;
    const version = versionOf(tick);
    if (version && retiredInstances.includes(version.instanceId)) return;
    if (!version && serial !== streamSerial) return;
    receiveTick(tick, serial === streamSerial);
    if (serial === streamSerial){ lastOkTs = Date.now(); liveError = null; }
    renderStatus();
  } catch (e) {
    if (serial === streamSerial && generation === versionGeneration && instance === (position && position.instanceId)){
      liveError = 'ошибка опроса'; renderStatus();
    }
  }
  finally { pulling = false; }
}
async function boot(){
  let wait = 2;
  for (;;){
    try {
      applySnapshot(await api('/api/snapshot'));
      lastOkTs = Date.now(); setStatus('live');
      break;
    } catch (e) {
      for (let n = wait; n > 0; n--){
        setStatus('нет связи, повтор через ' + n + ' с', true);
        await new window.Promise(r => setTimeout(r, 1000));
      }
      wait = Math.min(wait * 2, 30);
    }
  }
  openStream();
  setInterval(() => pull(true), TICK_MS);
  setInterval(renderStatus, 1000);
  el('symMenu').addEventListener('click', renderStatus);
  el('symMenu').addEventListener('keydown', renderStatus);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) pull(); });
}

return {
  LIVE, boot, onStreamData, pull, renderStatus, applySnapshot,
  applyTick(tick){ observeStatus(tick); applyTick(tick); },
  get lastOkTs(){ return lastOkTs; },
  set lastOkTs(value){ lastOkTs = value; }
};
};

