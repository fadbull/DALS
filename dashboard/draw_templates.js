(function () {
  'use strict';

  const STORAGE_KEY = 'dalchart.drawtpl.v1';
  const KINDS_WITH_LEVELS = new Set(['fib']);

  function getStorage() {
    try { return root.localStorage; } catch (_) { return null; }
  }

  function readStore() {
    const ls = getStorage();
    if (!ls) return {};
    let raw;
    try { raw = ls.getItem(STORAGE_KEY); } catch (_) { return {}; }
    if (!raw) return {};
    let parsed;
    try { parsed = JSON.parse(raw); } catch (_) { return {}; }
    if (!parsed || typeof parsed !== 'object') return {};

    const store = {};
    for (const [kind, data] of Object.entries(parsed)) {
      if (!data || typeof data !== 'object') continue;
      const items = [];
      const seenNames = new Set();
      for (const t of (data.items || [])) {
        const v = validateTemplate(t, kind);
        if (!v) continue;
        const normName = normalizeName(v.name);
        if (seenNames.has(normName)) continue;
        seenNames.add(normName);
        items.push(v);
      }
      let activeId = data.activeId || null;
      if (activeId && !items.some(t => t.id === activeId)) activeId = null;
      store[kind] = { items, activeId };
    }
    return store;
  }

  function writeStore(store) {
    const ls = getStorage();
    if (!ls) return;
    try { ls.setItem(STORAGE_KEY, JSON.stringify(store)); } catch (_) {}
  }

  function normalizeName(name) {
    return String(name).trim().toLowerCase();
  }

  function validateStyle(s) {
    if (!s || typeof s !== 'object') return null;
    const color = typeof s.color === 'string' && s.color ? s.color : '#000000';
    const w = Number.isFinite(s.w) ? Math.max(0.5, Math.min(100, +s.w)) : 1;
    const dash = (s.dash === 'dash' || s.dash === 'dot') ? s.dash : 'solid';
    const alpha = Number.isFinite(s.alpha) ? Math.max(0, Math.min(1, +s.alpha)) : 1;
    const fill = Number.isFinite(s.fill) ? Math.max(0, Math.min(1, +s.fill)) : 0;
    return { color, w, dash, alpha, fill };
  }

  function validateLevels(levels, kind) {
    if (!KINDS_WITH_LEVELS.has(kind)) return undefined;
    if (!Array.isArray(levels)) return [];
    const out = [];
    const seen = new Set();
    for (const l of levels) {
      if (!l || typeof l !== 'object') continue;
      const v = Number(l.value);
      if (!Number.isFinite(v)) continue;
      if (seen.has(v)) continue;
      seen.add(v);
      out.push({ value: v, enabled: Boolean(l.enabled) });
    }
    return out;
  }

  function validateTemplate(t, kind) {
    if (!t || typeof t !== 'object') return null;
    if (typeof t.id !== 'string' || !t.id) return null;
    const id = t.id;
    const rawName = typeof t.name === 'string' ? t.name.trim() : '';
    if (!rawName || rawName.length > 40) return null;
    const style = validateStyle(t.style);
    if (!style) return null;
    const levels = validateLevels(t.levels, kind);
    return { id, name: rawName, style, levels };
  }

  function genId() {
    return 't' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }

  function getKindStore(kind) {
    const store = readStore();
    if (!store[kind]) store[kind] = { items: [], activeId: null };
    return store[kind];
  }

  function saveKindStore(kind, kstore) {
    const store = readStore();
    store[kind] = kstore;
    writeStore(store);
  }

  function cloneTemplate(t) {
    return t ? JSON.parse(JSON.stringify(t)) : null;
  }

  const API = {
    list(kind) {
      const ks = getKindStore(kind);
      return ks.items.map(cloneTemplate);
    },

    save(kind, name, payload) {
      const rawName = typeof name === 'string' ? name.trim() : '';
      if (!rawName || rawName.length > 40) return null;
      const style = validateStyle(payload?.style);
      if (!style) return null;
      const levels = validateLevels(payload?.levels, kind);
      const ks = getKindStore(kind);
      const norm = normalizeName(rawName);
      let existingIdx = ks.items.findIndex(t => normalizeName(t.name) === norm);
      let tpl;
      if (existingIdx >= 0) {
        tpl = { ...ks.items[existingIdx], name: rawName, style, levels };
        ks.items[existingIdx] = tpl;
      } else {
        tpl = { id: genId(), name: rawName, style, levels };
        ks.items.push(tpl);
      }
      ks.activeId = tpl.id;
      saveKindStore(kind, ks);
      return cloneTemplate(tpl);
    },

    remove(kind, id) {
      const ks = getKindStore(kind);
      ks.items = ks.items.filter(t => t.id !== id);
      if (ks.activeId === id) ks.activeId = null;
      saveKindStore(kind, ks);
    },

    active(kind) {
      const ks = getKindStore(kind);
      const t = ks.items.find(x => x.id === ks.activeId);
      return cloneTemplate(t || null);
    },

    setActive(kind, id) {
      const ks = getKindStore(kind);
      if (id === null || ks.items.some(t => t.id === id)) {
        ks.activeId = id;
        saveKindStore(kind, ks);
      }
    },

    mountPicker(container, kind, opts) {
      const { getSnapshot, onApply } = opts || {};
      const select = document.createElement('select');
      select.dataset.tpl = 'select';
      select.style.cssText = 'padding:2px 6px;font:inherit;background:var(--bg,#fff);color:var(--fg,#000);border:1px solid var(--line,#ccc);border-radius:3px;';

      const nameInput = document.createElement('input');
      nameInput.type = 'text';
      nameInput.dataset.tpl = 'name';
      nameInput.maxLength = 40;
      nameInput.placeholder = 'Имя шаблона';
      nameInput.setAttribute('aria-label', 'Имя шаблона');
      nameInput.style.cssText = 'padding:2px 6px;font:inherit;width:140px;border:1px solid var(--line,#ccc);border-radius:3px;';

      const saveBtn = document.createElement('button');
      saveBtn.type = 'button';
      saveBtn.dataset.tpl = 'save';
      saveBtn.textContent = 'Сохранить шаблон';
      saveBtn.style.cssText = 'padding:2px 8px;font:inherit;background:var(--btn-bg,#eee);color:var(--btn-fg,#000);border:1px solid var(--line,#ccc);border-radius:3px;cursor:pointer;';

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.dataset.tpl = 'delete';
      delBtn.textContent = 'Удалить шаблон';
      delBtn.disabled = true;
      delBtn.style.cssText = 'padding:2px 8px;font:inherit;background:var(--btn-bg,#eee);color:var(--btn-fg,#000);border:1px solid var(--line,#ccc);border-radius:3px;cursor:pointer;opacity:0.5;';

      const errDiv = document.createElement('div');
      errDiv.dataset.tpl = 'error';
      errDiv.setAttribute('role', 'alert');
      errDiv.style.cssText = 'color:#c00;font-size:0.85em;margin-top:2px;display:none;';

      const label = document.createElement('label');
      label.style.cssText = 'display:flex;align-items:center;gap:6px;flex-wrap:wrap;font:inherit;';
      label.appendChild(document.createTextNode('Шаблон'));
      label.appendChild(select);
      label.appendChild(nameInput);
      label.appendChild(saveBtn);
      label.appendChild(delBtn);

      container.textContent = '';
      container.appendChild(label);
      container.appendChild(errDiv);

      function rebuild() {
        const ks = getKindStore(kind);
        const activeId = ks.activeId;
        select.innerHTML = '';
        const opt0 = document.createElement('option');
        opt0.value = '';
        opt0.textContent = 'Без шаблона';
        select.appendChild(opt0);
        for (const t of ks.items) {
          const opt = document.createElement('option');
          opt.value = t.id;
          opt.textContent = t.name;
          select.appendChild(opt);
        }
        select.value = activeId || '';
        delBtn.disabled = !activeId;
        errDiv.style.display = 'none';
        errDiv.textContent = '';
      }

      function applySelection() {
        const id = select.value || null;
        API.setActive(kind, id);
        const tpl = id ? API.active(kind) : null;
        if (onApply) onApply(tpl);
        rebuild();
      }

      select.addEventListener('change', applySelection);

      saveBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const name = nameInput.value;
        const snap = getSnapshot ? getSnapshot() : { style: {}, levels: undefined };
        const res = API.save(kind, name, snap);
        if (res) {
          nameInput.value = '';
          rebuild();
        } else {
          errDiv.textContent = 'Введите имя шаблона.';
          errDiv.style.display = 'block';
        }
      });

      nameInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.stopPropagation();
          saveBtn.click();
        }
      });

      delBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const id = select.value || null;
        if (id) {
          API.remove(kind, id);
          if (onApply) onApply(null);
          rebuild();
        }
      });

      rebuild();

      return { refresh: rebuild };
    }
  };

  const root = typeof window !== 'undefined' ? window : globalThis;
  root.DrawTemplates = API;
})();
