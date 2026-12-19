'use strict';

window.createDrawProps = function ({
  ds, getWrap, DEFAULT_STYLES, saveStyles, pushHistory, saveShapes,
  state, TV_PALETTE, duplicateSelected, removeShape
}) {
  // ---------- Панель свойств ----------
  function injectPropsStyles() {
    if (document.getElementById('drawPropsCss')) return;
    const style = document.createElement('style');
    style.id = 'drawPropsCss';
    style.textContent = `
      #drawProps {
        position: absolute;
        z-index: 9;
        box-sizing: border-box;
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
    const isRect = shape.kind === 'rect' || shape.kind === 'position';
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
      const fillOpts = [0, 12, 18, 25, 40, 60].map(v => `<option value="${v/100}"${Math.abs(v/100 - shape.fill) < 0.001 ? ' selected' : ''}>${v}%</option>`).join('');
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
    ds.propsAnchor = null;
    if (ds.propsEl) ds.propsEl.style.display = 'none';
  }

  return { applyTemplate, showToolTemplates, showProps, hideProps };
};
