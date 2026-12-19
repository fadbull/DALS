'use strict';

window.createDrawPropsPosition = function ({
  ds, shapes, getShapeCoords, textBox, getPlotWidth, getPlotHeight,
  getFibLevels, pToY, getWrap
}) {
  return function updatePropsPosition() {
    if (!ds.propsEl || ds.propsEl.style.display === 'none' || !ds.selectedId) return;
    const shape = shapes().find(s => s.id === ds.selectedId);
    if (!shape) return;
    ds.propsEl.style.position = 'absolute';
    const coords = getShapeCoords(shape);
    if (!coords) return;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    if (shape.kind === 'text') {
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
    const W = getPlotWidth();
    const H = getPlotHeight();
    const panel = ds.propsEl;
    const availableW = Math.max(0, W - 8);
    panel.style.minWidth = Math.min(220, availableW) + 'px';
    panel.style.maxWidth = Math.min(360, availableW) + 'px';
    panel.style.maxHeight = Math.max(0, H - 8) + 'px';
    panel.style.overflowY = 'auto';
    const panelW = panel.offsetWidth || 220;
    const panelH = panel.offsetHeight || 44;
    const anchor = ds.propsAnchor?.id === shape.id
      ? { x: ds.propsAnchor.x * W, y: ds.propsAnchor.y * H }
      : null;
    let avoidBounds = Number.isFinite(minX)
      ? { left: minX, top: minY, right: maxX, bottom: maxY }
      : null;
    if (shape.kind === 'fib') {
      for (const level of shape.levels || getFibLevels()) {
        if (!level.enabled) continue;
        const price = shape.pts[1].p + (shape.pts[0].p - shape.pts[1].p) * level.value;
        const y = pToY(price);
        if (y != null && Number.isFinite(y)) {
          avoidBounds.top = Math.min(avoidBounds.top, y);
          avoidBounds.bottom = Math.max(avoidBounds.bottom, y);
        }
      }
    }

    if (anchor) {
      const gap = 8;
      const maxLeft = Math.max(4, W - panelW - 4);
      const maxTop = Math.max(4, H - panelH - 4);
      const clamp = (value, min, max) => Math.max(min, Math.min(value, max));
      const verticalTop = anchor.y - panelH / 2;
      const horizontal = anchor.x < W / 2
        ? [anchor.x + gap, anchor.x - panelW - gap]
        : [anchor.x - panelW - gap, anchor.x + gap];
      const positions = avoidBounds ? [
        { left: anchor.x - panelW / 2, top: avoidBounds.top - panelH - gap },
        { left: anchor.x - panelW / 2, top: avoidBounds.bottom + gap },
        { left: avoidBounds.left - panelW - gap, top: anchor.y - panelH / 2 },
        { left: avoidBounds.right + gap, top: anchor.y - panelH / 2 }
      ] : [];
      positions.push(
        { left: horizontal[0], top: verticalTop },
        { left: horizontal[1], top: verticalTop },
        { left: anchor.x - panelW / 2, top: anchor.y - panelH - gap },
        { left: anchor.x - panelW / 2, top: anchor.y + gap }
      );

      let fallback = null;
      for (const position of positions) {
        const left = clamp(position.left, 4, maxLeft);
        const top = clamp(position.top, 4, maxTop);
        const coversAnchor = anchor.x >= left && anchor.x <= left + panelW &&
          anchor.y >= top && anchor.y <= top + panelH;
        if (coversAnchor) continue;
        const overlapsShape = avoidBounds && left < avoidBounds.right + gap &&
          left + panelW > avoidBounds.left - gap &&
          top < avoidBounds.bottom + gap && top + panelH > avoidBounds.top - gap;
        if (!overlapsShape) {
          panel.style.left = left + 'px';
          panel.style.top = top + 'px';
          return;
        }
        fallback ||= { left, top };
      }
      if (fallback) {
        panel.style.left = fallback.left + 'px';
        panel.style.top = fallback.top + 'px';
        return;
      }
    }

    const rect = getWrap()?.getBoundingClientRect();
    const below = rect ? rect.bottom + 4 : Infinity;
    const above = rect ? rect.top - panelH - 4 : -Infinity;
    const outsideTop = below + panelH <= window.innerHeight - 4 ? below : above >= 4 ? above : null;
    if (shape.kind === 'hline' && rect && outsideTop != null) {
      panel.style.position = 'fixed';
      panel.style.left = Math.max(4, Math.min(rect.left + 4, window.innerWidth - panelW - 4)) + 'px';
      panel.style.top = outsideTop + 'px';
      return;
    }
    if (shape.kind === 'hline' && rect) {
      const point = anchor
        ? { x: rect.left + anchor.x, y: rect.top + anchor.y }
        : { x: rect.left + minX, y: rect.top + minY };
      for (const left of [rect.left + 4, 4, window.innerWidth - panelW - 4]) {
        for (const top of [4, window.innerHeight - panelH - 4]) {
          if (left < 4 || left + panelW > window.innerWidth - 4 ||
              top < 4 || top + panelH > window.innerHeight - 4 ||
              point.x >= left && point.x <= left + panelW &&
              point.y >= top && point.y <= top + panelH) continue;
          panel.style.position = 'fixed';
          panel.style.left = left + 'px';
          panel.style.top = top + 'px';
          return;
        }
      }
      const availableAbove = point.y - 8;
      const availableBelow = window.innerHeight - point.y - 8;
      const maxHeight = Math.max(availableAbove, availableBelow);
      if (maxHeight >= 32) {
        panel.style.maxHeight = maxHeight + 'px';
        const height = panel.offsetHeight;
        const top = availableAbove >= availableBelow ? point.y - height - 4 : point.y + 4;
        panel.style.position = 'fixed';
        panel.style.left = Math.max(4, Math.min(rect.left + 4, window.innerWidth - panelW - 4)) + 'px';
        panel.style.top = top + 'px';
        return;
      }
    }

    let left = Math.min(maxX, W - panel.offsetWidth - 4);
    left = Math.max(4, left);
    let top = minY - panelH - 4;
    if (top < 4) top = maxY + 4;
    top = Math.min(top, H - panelH - 4);
    panel.style.left = left + 'px';
    panel.style.top = top + 'px';
  };
};
