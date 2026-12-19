(function (root) {
  'use strict';

  const RSI = {};
  let cache = new WeakMap();

  RSI.invalidate = () => { cache = new WeakMap(); };

  RSI.values = function (candles, period, source) {
    const values = Array(candles.length).fill(null);
    if (candles.length <= period) return values;
    const price = bar => {
      if (source === 'hl2') return (bar.high + bar.low) / 2;
      if (source === 'hlc3') return (bar.high + bar.low + bar.close) / 3;
      if (source === 'ohlc4') return (bar.open + bar.high + bar.low + bar.close) / 4;
      return bar[source];
    };
    let gain = 0, loss = 0;
    for (let i = 1; i <= period; i++) {
      const change = price(candles[i]) - price(candles[i - 1]);
      gain += Math.max(change, 0);
      loss += Math.max(-change, 0);
    }
    gain /= period;
    loss /= period;
    const value = () => gain === 0 && loss === 0 ? 50 : loss === 0 ? 100 : 100 - 100 / (1 + gain / loss);
    values[period] = value();
    for (let i = period + 1; i < candles.length; i++) {
      const change = price(candles[i]) - price(candles[i - 1]);
      gain = (gain * (period - 1) + Math.max(change, 0)) / period;
      loss = (loss * (period - 1) + Math.max(-change, 0)) / period;
      values[i] = value();
    }
    return values;
  };

  RSI.divergences = function (candles, values, config) {
    const found = [], previous = {low: null, high: null};
    const lastClosed = config.lastCandleClosed === true ? candles.length - 1 : candles.length - 2;
    for (let i = config.left; i + config.right <= lastClosed; i++) {
      const value = values[i];
      if (value == null) continue;
      for (const kind of ['low', 'high']) {
        let pivot = true;
        for (let j = i - config.left; j <= i + config.right; j++) {
          if (j === i) continue;
          if (values[j] == null || (kind === 'low' ? values[j] <= value : values[j] >= value)) {
            pivot = false;
            break;
          }
        }
        if (!pivot) continue;
        const prior = previous[kind], price = candles[i][kind];
        if (prior && i - prior.index >= config.minDistance && i - prior.index <= config.maxDistance) {
          const regular = kind === 'low'
            ? price < prior.price && value > prior.value
            : price > prior.price && value < prior.value;
          const hidden = kind === 'low'
            ? price > prior.price && value < prior.value
            : price < prior.price && value > prior.value;
          if (regular || hidden) {
            found.push({type: kind === 'low' ? (regular ? 'bull' : 'hiddenBull') : (regular ? 'bear' : 'hiddenBear'),
              from: prior.index, to: i});
          }
        }
        previous[kind] = {index: i, value, price};
      }
    }
    return found;
  };

  RSI.calculate = function (candles, config) {
    const key = [config.period, config.source, config.left, config.right, config.minDistance,
      config.maxDistance, config.lastCandleClosed === true].join('|');
    let entry = cache.get(candles);
    if (!entry || entry.key !== key) {
      const values = RSI.values(candles, config.period, config.source);
      entry = {key, values, divergences: RSI.divergences(candles, values, config)};
      cache.set(candles, entry);
    }
    return entry;
  };

  const names = {bull:'Bull', hiddenBull:'H Bull', bear:'Bear', hiddenBear:'H Bear'};
  const colorKey = {bull:'bullColor', hiddenBull:'hiddenBullColor', bear:'bearColor', hiddenBear:'hiddenBearColor'};

  function line(ctx, x1, y1, x2, y2, color, label) {
    if (![x1, y1, x2, y2].every(Number.isFinite)) return false;
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.font = '10px sans-serif';
    ctx.fillText(label, x2 + 3, y2 - 4);
    return true;
  }

  RSI.paintPane = function (canvas, config, candles, xOfTime, width, plotWidth, rec, tfName) {
    const height = canvas.parentElement.clientHeight, dpr = window.devicePixelRatio || 1;
    if (width < 2 || height < 2) return;
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);
    const top = 14, bottom = height - 12, y = value => bottom - value * (bottom - top) / 100;
    ctx.fillStyle = config.backgroundColor;
    ctx.globalAlpha = 0.12;
    ctx.fillRect(0, y(70), plotWidth, y(30) - y(70));
    ctx.globalAlpha = 1;
    ctx.strokeStyle = config.levelColor;
    ctx.lineWidth = 1;
    ctx.setLineDash([2, 3]);
    ctx.fillStyle = '#787b86';
    ctx.font = '10px sans-serif';
    [70, 50, 30].forEach(level => {
      ctx.beginPath(); ctx.moveTo(0, y(level)); ctx.lineTo(plotWidth, y(level)); ctx.stroke();
      ctx.fillText(String(level), plotWidth + 4, y(level) + 3);
    });
    ctx.setLineDash([]);
    if (!candles.length || candles.length <= config.period) {
      ctx.fillStyle = '#787b86';
      ctx.fillText(!candles.length ? 'Нет данных для ТФ ' + tfName : 'Недостаточно свечей для RSI', 10, height / 2);
      rec('rsi', {kind:'absent', why:!candles.length ? 'no-data' : 'insufficient-data', tf:tfName});
      return;
    }
    const result = RSI.calculate(candles, config);
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, plotWidth, height); ctx.clip();
    ctx.strokeStyle = config.lineColor;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    let started = false, points = 0;
    result.values.forEach((value, i) => {
      if (value == null) return;
      const x = xOfTime(candles[i].time);
      if (!Number.isFinite(x)) return;
      if (!started) { ctx.moveTo(x, y(value)); started = true; }
      else ctx.lineTo(x, y(value));
      if (x >= 0 && x <= plotWidth) points++;
    });
    ctx.stroke();
    rec('rsi', {kind:'line', tf:tfName, points});
    result.divergences.forEach(div => {
      if (!config[div.type]) return;
      const x1 = xOfTime(candles[div.from].time), x2 = xOfTime(candles[div.to].time);
      if ((x1 < 0 && x2 < 0) || (x1 > plotWidth && x2 > plotWidth)) return;
      if (line(ctx, x1, y(result.values[div.from]), x2, y(result.values[div.to]), config[colorKey[div.type]], names[div.type]))
        rec('rsi', {kind:'divergence', type:div.type, tf:tfName});
    });
    ctx.restore();
  };

  RSI.paintPrice = function (ctx, config, candles, xOfTime, yOfPrice, width, tfName, rec) {
    if (!candles.length) {
      rec('rsi', {kind:'absent', why:'no-data', tf:tfName});
      return;
    }
    const result = RSI.calculate(candles, config);
    result.divergences.forEach(div => {
      if (!config[div.type]) return;
      const x1 = xOfTime(candles[div.from].time), x2 = xOfTime(candles[div.to].time);
      if ((x1 < 0 && x2 < 0) || (x1 > width && x2 > width)) return;
      const price = div.type === 'bull' || div.type === 'hiddenBull' ? 'low' : 'high';
      if (line(ctx, x1, yOfPrice(candles[div.from][price]), x2, yOfPrice(candles[div.to][price]),
        config[colorKey[div.type]], names[div.type] + ' ' + tfName))
        rec('rsi', {kind:'price-divergence', type:div.type, tf:tfName});
    });
  };

  root.RSI = RSI;
  if (typeof module !== 'undefined') module.exports = RSI;
})(typeof globalThis !== 'undefined' ? globalThis : this);
