'use strict';

window.createDrawEvents = function ({
  ds, getWrap, getPlotWidth, getPlotHeight, getSeries, getChart, getCandles,
  xToT, yToP, styleKind, DEFAULT_STYLES, uid, state, POS_SIDES, addShape,
  setTool, shownShapes, hitTestShape, pushHistory, getShapeCoords, getHandles,
  selectShape, deselect, updateCursor, tToX, pToY, MIN_DRAG_PX, saveShapes,
  MIN_SIZE_PX, makePropsAnchor, getSym, updateUndoButton, shapes, removeShape,
  undo, copySelected, pasteClipboard
}) {
  function isControlTarget(target) {
    return target.closest?.('#drawProps, button, input, select, textarea, a, [role="button"]');
  }

  // ---------- События мыши ----------
  function onMouseDown(e) {
    if (e.button !== 0) return;
    if (isControlTarget(e.target)) return;
    const wrap = getWrap();
    if (!wrap) return;
    const rect = wrap.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const W = getPlotWidth();
    const H = getPlotHeight();
    if (x < 0 || x > W || y < 0 || y > H) return;
    if (!getSeries() || !getChart() || !getCandles().length) return;

    if (ds.tool !== 'cursor') {
      // Режим рисования
      e.preventDefault();
      e.stopPropagation();
      const t = xToT(x);
      const p = yToP(y);
      if (t == null || p == null) return;

      const style = ds.stylesByKind[styleKind(ds.tool)] || DEFAULT_STYLES[styleKind(ds.tool)];
      if (ds.tool === 'brush' || ds.tool === 'marker') {
        ds.draft = {
          kind: ds.tool,
          pts: [{ t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        };
      } else if (ds.tool === 'arrow' || ds.tool === 'rect' || ds.tool === 'line' || ds.tool === 'ray' || ds.tool === 'fib') {
        ds.draft = {
          kind: ds.tool,
          pts: [{ t, p }, { t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        };
        if (ds.tool === 'fib') ds.draft.levels = JSON.parse(JSON.stringify(state.manualFib.levels));
      } else if (POS_SIDES.includes(ds.tool)) {
        ds.draft = {
          kind: 'position',
          side: ds.tool,
          pts: [{ t, p }, { t, p }, { t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        };
      } else if (ds.tool === 'path') {
        if (!ds.pathPts) ds.pathPts = [];
        ds.pathPts.push({ t, p });
      } else if (ds.tool === 'hline') {
        // один клик — сразу фигура
        addShape({
          kind: 'hline',
          pts: [{ t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          id: uid()
        });
        setTool('cursor');
      } else if (ds.tool === 'text') {
        // один клик — сразу фигура
        const newShape = {
          kind: 'text',
          pts: [{ t, p }],
          color: style.color,
          w: style.w,
          dash: style.dash,
          alpha: style.alpha,
          fill: style.fill,
          text: 'Текст',
          id: uid()
        };
        addShape(newShape);
        setTool('cursor');
        // фокус на textarea в панели свойств
        setTimeout(() => {
          const ta = document.getElementById('propText');
          if (ta) { ta.focus(); ta.select(); }
        }, 0);
      }
      ds.lastMouse = { x, y };
      window.requestPaint?.();
      return;
    }

    // Режим курсора: попадание в фигуру
    const arr = shownShapes();
    const hits = [];
    for (let i = arr.length - 1; i >= 0; i--) {
      const info = hitTestShape(arr[i], x, y);
      if (info) hits.push({ shape: arr[i], info });
    }
    const selectedHit = hits.find(hit => hit.shape.id === ds.selectedId);
    const hit = selectedHit || hits[0];
    const hitShape = hit?.shape, hitInfo = hit?.info;

    if (hitShape) {
      e.preventDefault();
      e.stopPropagation();
      if (hitInfo.type === 'handle') {
        // тянуть ручку
        pushHistory();
        if (hitShape.kind === 'rect') {
          const [a, b] = hitShape.pts;
          hitShape.pts = [{ t: Math.min(a.t, b.t), p: Math.max(a.p, b.p) }, { t: Math.max(a.t, b.t), p: Math.min(a.p, b.p) }];
        }
        const coords = getShapeCoords(hitShape);
        const handles = getHandles(hitShape, coords);
        const handle = handles[hitInfo.index];
        ds.drag = {
          mode: 'handle',
          shape: hitShape,
          handleIdx: hitInfo.index,
          handleCorner: handle.corner,
          start: { x, y },
          origPts: hitShape.pts.map((pt, i) => {
            const c = coords[i];
            return { t: pt.t, p: pt.p, x: c?.x, y: c?.y };
          })
        };
        selectShape(hitShape.id, { x, y });
      } else {
        // тянуть фигуру целиком
        pushHistory();
        const coords = getShapeCoords(hitShape);
        ds.drag = {
          mode: 'move',
          shape: hitShape,
          start: { x, y },
          origPts: hitShape.pts.map((pt, i) => {
            const c = coords[i];
            return { t: pt.t, p: pt.p, x: c?.x, y: c?.y };
          })
        };
        selectShape(hitShape.id, { x, y });
      }
      if (selectedHit && hits.length > 1) ds.drag.cycleIds = hits.map(hit => hit.shape.id);
      updateCursor();
    } else {
      // мимо — снять выделение, НЕ гасить событие (пусть уйдёт в график)
      if (ds.selectedId) {
        deselect();
      }
      // не preventDefault, не stopPropagation
    }
  }

  function onMouseMove(e) {
    const wrap = getWrap();
    if (!wrap) return;
    const rect = wrap.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const W = getPlotWidth();
    const H = getPlotHeight();
    if (x < 0 || x > W || y < 0 || y > H) {
      ds.lastMouse = null;
      if (ds.tool === 'cursor' && !ds.drag) updateCursor();
      window.requestPaint?.();
      return;
    }
    ds.lastMouse = { x, y };

    if (ds.tool !== 'cursor') {
      // Рисование
      if (!ds.draft && !ds.pathPts) return;
      if (!getSeries() || !getChart() || !getCandles().length) return;
      const t = xToT(x);
      const p = yToP(y);
      if (t == null || p == null) return;

      if (ds.tool === 'brush' || ds.tool === 'marker') {
        const last = ds.draft.pts[ds.draft.pts.length - 1];
        const lx = tToX(last.t), ly = pToY(last.p);
        if (lx != null && ly != null) {
          const dx = x - lx, dy = y - ly;
          if (dx * dx + dy * dy >= MIN_DRAG_PX * MIN_DRAG_PX) {
            ds.draft.pts.push({ t, p });
          }
        }
      } else if (ds.tool === 'arrow' || ds.tool === 'rect' || ds.tool === 'line' || ds.tool === 'ray' || ds.tool === 'fib') {
        ds.draft.pts[1] = { t, p };
      } else if (ds.draft && ds.draft.kind === 'position') {
        const entry = ds.draft.pts[0].p;
        const target = ds.draft.side === 'long' ? Math.max(p, entry) : Math.min(p, entry);
        ds.draft.pts[1] = { t, p: target };
        ds.draft.pts[2] = { t, p: 2 * entry - target };
      }
      window.requestPaint?.();
      return;
    }

    // Курсор: перетаскивание
    if (ds.drag) {
      e.preventDefault();
      e.stopPropagation();
      const dx = x - ds.drag.start.x;
      const dy = y - ds.drag.start.y;
      if (!dx && !dy) return;
      ds.drag.moved = true;
      const shape = ds.drag.shape;
      const s = getSeries();
      const cs = getChart();
      if (!s || !cs) return;

      if (ds.drag.mode === 'move') {
        // сдвиг всех точек
        const newPts = ds.drag.origPts.map(op => {
          const nx = op.x + dx;
          const ny = op.y + dy;
          return { t: xToT(nx), p: yToP(ny) };
        });
        // горизонтальная линия при переносе меняет только цену
        if (shape.kind === 'hline') {
          for (let i = 0; i < newPts.length; i++) {
            newPts[i].t = ds.drag.origPts[i].t;
          }
        }
        shape.pts = newPts;
      } else if (ds.drag.mode === 'handle') {
        const idx = ds.drag.handleIdx;
        const kind = shape.kind;
        const orig = ds.drag.origPts;
        if (kind === 'position') {
          const nx = orig[idx].x + dx;
          const ny = orig[idx].y + dy;
          let price = yToP(ny);
          const entry = orig[0].p;
          if (idx === 0 && (price <= Math.min(orig[1].p, orig[2].p) || price >= Math.max(orig[1].p, orig[2].p))) price = shape.pts[0].p;
          if (idx === 1) price = shape.side === 'short' ? Math.min(price, entry) : Math.max(price, entry);
          if (idx === 2) price = shape.side === 'short' ? Math.max(price, entry) : Math.min(price, entry);
          shape.pts[idx] = { t: xToT(nx), p: price };
        } else if (kind === 'arrow' || kind === 'line' || kind === 'ray' || kind === 'path' || kind === 'fib') {
          const nx = orig[idx].x + dx;
          const ny = orig[idx].y + dy;
          shape.pts[idx] = { t: xToT(nx), p: yToP(ny) };
        } else if (kind === 'rect') {
          const corner = ds.drag.handleCorner;
          const p0 = orig[0], p1 = orig[1];
          let nt0 = p0.t, np0 = p0.p, nt1 = p1.t, np1 = p1.p;
          if (corner === 'tl') {
            nt0 = xToT(p0.x + dx); np0 = yToP(p0.y + dy);
          } else if (corner === 'tr') {
            nt1 = xToT(p1.x + dx); np0 = yToP(p0.y + dy);
          } else if (corner === 'bl') {
            nt0 = xToT(p0.x + dx); np1 = yToP(p1.y + dy);
          } else if (corner === 'br') {
            nt1 = xToT(p1.x + dx); np1 = yToP(p1.y + dy);
          } else if (corner === 'top') {
            np0 = yToP(p0.y + dy);
          } else if (corner === 'bottom') {
            np1 = yToP(p1.y + dy);
          }
          shape.pts[0] = { t: nt0, p: np0 };
          shape.pts[1] = { t: nt1, p: np1 };
        } else if (kind === 'hline') {
          // только цена
          const ny = orig[0].y + dy;
          shape.pts[0] = { t: orig[0].t, p: yToP(ny) };
        }
      }
      saveShapes();
      window.requestPaint?.();
      return;
    }

    // Наведение в режиме курсора
    const arr = shownShapes();
    let hoverHandle = '', hoverBody = false;
    for (let i = arr.length - 1; i >= 0; i--) {
      const info = hitTestShape(arr[i], x, y);
      if (info) {
        if (info.type === 'handle') {
          hoverHandle = arr[i].kind === 'rect' && info.index >= 4 ? 'ns-resize' : 'pointer';
          break;
        }
        hoverBody = true;
      }
    }
    wrap.style.cursor = hoverHandle || (hoverBody ? 'move' : '');
  }

  function onMouseUp(e) {
    if (e.button !== 0) return;
    if (ds.tool !== 'cursor') {
      if (isControlTarget(e.target) && !ds.draft) return;
      const wrap = getWrap();
      if (!wrap) return;
      const rect = wrap.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const W = getPlotWidth();
      const H = getPlotHeight();
      if (x < 0 || x > W || y < 0 || y > H) {
        cancelDraft();
        return;
      }

      if (ds.tool === 'brush' || ds.tool === 'marker') {
        if (ds.draft && ds.draft.pts.length >= 2) {
          addShape(ds.draft);
        } else {
          ds.draft = null;
        }
        setTool('cursor');
      } else if (ds.tool === 'arrow' || ds.tool === 'rect' || ds.tool === 'line' || ds.tool === 'ray' || ds.tool === 'fib' || POS_SIDES.includes(ds.tool)) {
        if (ds.draft) {
          const a = ds.draft.pts[0], b = ds.draft.pts[1];
          const xa = tToX(a.t), ya = pToY(a.p);
          const xb = tToX(b.t), yb = pToY(b.p);
          if (xa != null && ya != null && xb != null && yb != null) {
            const dx = xb - xa, dy = yb - ya;
            const sized = ds.draft.kind === 'position'
              ? Math.abs(dx) >= MIN_SIZE_PX && Math.abs(dy) >= MIN_SIZE_PX
              : dx * dx + dy * dy >= MIN_SIZE_PX * MIN_SIZE_PX;
            if (sized) {
              addShape(ds.draft);
            }
          }
        }
        ds.draft = null;
        setTool('cursor');
      }
      ds.lastMouse = null;
      window.requestPaint?.();
      return;
    }

    // Курсор: конец перетаскивания
    if (ds.drag) {
      const wrap = getWrap();
      if (wrap && ds.selectedId) {
        const rect = wrap.getBoundingClientRect();
        ds.propsAnchor = makePropsAnchor(ds.selectedId, {
          x: e.clientX - rect.left,
          y: e.clientY - rect.top
        });
      }
      if (!ds.drag.moved) {
        ds.histBySym[getSym()]?.pop();
        updateUndoButton();
        const ids = ds.drag.cycleIds;
        if (ids) selectShape(ids[(ids.indexOf(ds.drag.shape.id) + 1) % ids.length]);
      }
      ds.drag = null;
      updateCursor();
      window.requestPaint?.();
    }
  }

  function cancelDraft() {
    ds.draft = null;
    ds.pathPts = null;
    ds.lastMouse = null;
    setTool('cursor');
    window.requestPaint?.();
  }

  function finishPath() {
    if (ds.tool !== 'path' || !ds.pathPts || ds.pathPts.length < 2) {
      cancelDraft();
      return;
    }
    // убрать дубликаты по MIN_SIZE_PX
    ds.pathPts = ds.pathPts.filter((pt, i, arr) => {
      if (!i) return true;
      const q = arr[i - 1];
      const dx = tToX(pt.t) - tToX(q.t);
      const dy = pToY(pt.p) - pToY(q.p);
      return dx * dx + dy * dy >= MIN_SIZE_PX * MIN_SIZE_PX;
    });
    if (ds.pathPts.length >= 2) {
      const style = ds.stylesByKind.path || DEFAULT_STYLES.path;
      addShape({
        kind: 'path',
        pts: ds.pathPts,
        color: style.color,
        w: style.w,
        dash: style.dash,
        alpha: style.alpha,
        fill: style.fill,
        id: uid()
      });
    }
    ds.pathPts = null;
    ds.lastMouse = null;
    setTool('cursor');
    window.requestPaint?.();
  }

  function onKeyDown(e) {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT')) return;
    if (e.key === 'Escape') {
      if (ds.draft || ds.pathPts) {
        cancelDraft();
      } else if (ds.selectedId) {
        deselect();
      }
    } else if (e.key === 'Enter') {
      if (ds.tool === 'path') finishPath();
    } else if ((e.key === 'Delete' || e.key === 'Backspace') && ds.selectedId) {
      removeShape(ds.selectedId);
    } else if ((e.ctrlKey || e.metaKey) && e.code === 'KeyZ') {
      e.preventDefault();
      undo();
    } else if ((e.ctrlKey || e.metaKey) && e.code === 'KeyC' && ds.selectedId) {
      if (copySelected()) e.preventDefault();
    } else if ((e.ctrlKey || e.metaKey) && e.code === 'KeyV' && ds.clipboard) {
      e.preventDefault();
      pasteClipboard();
    }
  }

  function onDblClick(e) {
    if (isControlTarget(e.target)) return;
    if (ds.tool === 'path') {
      const wrap = getWrap();
      if (!wrap) return;
      const rect = wrap.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const W = getPlotWidth();
      const H = getPlotHeight();
      if (x >= 0 && x <= W && y >= 0 && y <= H) {
        finishPath();
      }
    }
    // Двойной клик по тексту в режиме курсора — фокус на textarea
    if (ds.tool === 'cursor' && ds.selectedId) {
      const shape = shapes().find(s => s.id === ds.selectedId);
      if (shape && shape.kind === 'text') {
        const info = hitTestShape(shape, e.clientX - getWrap().getBoundingClientRect().left, e.clientY - getWrap().getBoundingClientRect().top);
        if (info && info.type === 'body') {
          const ta = document.getElementById('propText');
          if (ta) { ta.focus(); ta.select(); }
        }
      }
    }
  }

  function bindEvents() {
    if (ds.listenersBound) return;
    const wrap = getWrap();
    if (!wrap) return;
    wrap.addEventListener('mousedown', onMouseDown, true);
    window.addEventListener('mousemove', onMouseMove, true);
    window.addEventListener('mouseup', onMouseUp, true);
    window.addEventListener('keydown', onKeyDown, true);
    wrap.addEventListener('dblclick', onDblClick, true);
    ds.listenersBound = true;
  }

  return bindEvents;
};
