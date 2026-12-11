(function (root) {
  'use strict';

  var MTFEMA = {};

  // 1. Константы
  MTFEMA.TFS = [
    ['', 'Как на графике'],
    ['1', '1м'],
    ['3', '3м'],
    ['5', '5м'],
    ['15', '15м'],
    ['60', '1ч'],
    ['240', '4ч'],
    ['1440', 'Д'],
    ['10080', 'Н']
  ];

  MTFEMA.DEFAULTS = {
    labels: true,
    lines: [
      { on: true, tf: '60', len: 50, col: '#e8b84b' },
      { on: true, tf: '60', len: 200, col: '#b98a2f' },
      { on: true, tf: '240', len: 50, col: '#7ab8ff' },
      { on: true, tf: '240', len: 200, col: '#4f7ec2' },
      { on: false, tf: '1440', len: 50, col: '#3fb68b' },
      { on: false, tf: '', len: 21, col: '#e5484d' }
    ]
  };

  // 2. EMA
  MTFEMA.ema = function (closes, len) {
    if (!closes || !closes.length || len < 1) return [];
    var out = new Array(closes.length);
    var alpha = 2 / (len + 1);
    out[0] = closes[0];
    for (var i = 1; i < closes.length; i++) {
      out[i] = alpha * closes[i] + (1 - alpha) * out[i - 1];
    }
    return out;
  };

  // Вспомогательные
  function tfToMin(tf) {
    if (tf === '') return null; // будет заменен на chartTf
    return parseInt(tf, 10);
  }

  function lastClosedIndex(times, lineMinSec, chartBarEnd) {
    // times: массив time (сек) баров высшего/равного ТФ (начало бара)
    // ищем последний индекс h: h.time + lineMinSec <= chartBarEnd
    var lo = 0, hi = times.length - 1, ans = -1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      if (times[mid] + lineMinSec <= chartBarEnd) {
        ans = mid;
        lo = mid + 1;
      } else {
        hi = mid - 1;
      }
    }
    return ans;
  }

  function htfBarIndex(times, lineMinSec, chartBarTime) {
    // times: массив time (сек) баров высшего ТФ (начало бара)
    // ищем индекс j: times[j] <= chartBarTime < times[j] + lineMinSec
    var lo = 0, hi = times.length - 1, ans = -1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      if (times[mid] <= chartBarTime) {
        ans = mid;
        lo = mid + 1;
      } else {
        hi = mid - 1;
      }
    }
    if (ans !== -1 && chartBarTime < times[ans] + lineMinSec) return ans;
    return -1;
  }

  // Кэш для series
  var seriesCache = new Map();
  var MAX_CACHE = 30;

  function cacheKey(chartTf, lineTf, len, arrLen, lastTime, lastClose) {
    return chartTf + '|' + lineTf + '|' + len + '|' + arrLen + '|' + lastTime + '|' + lastClose;
  }

  // 3. series
  MTFEMA.series = function (byTf, chartTf, line) {
    var lineTf = line.tf === '' ? chartTf : line.tf;
    var candles = byTf[chartTf];
    var lineCandles = byTf[lineTf];
    if (!candles || !candles.length || !lineCandles || !lineCandles.length) {
      return new Array(candles ? candles.length : 0).fill(null);
    }
    var len = line.len;
    if (len < 1) return new Array(candles.length).fill(null);

    var chartMin = tfToMin(chartTf);
    var lineMin = tfToMin(lineTf);
    var chartMinSec = chartMin * 60;
    var lineMinSec = lineMin * 60;

    // Ключ кэша
    var lastCandle = candles[candles.length - 1];
    var lastLine = lineCandles[lineCandles.length - 1];
    var key = cacheKey(chartTf, lineTf, len, candles.length, lastCandle.time, lastCandle.close) +
      '|' + lineCandles.length + '|' + lastLine.time + '|' + lastLine.close;
    if (seriesCache.has(key)) return seriesCache.get(key);

    var out = new Array(candles.length).fill(null);

    if (lineMin <= chartMin) {
      // LTF или равный ТФ: EMA по закрытиям lineCandles, берем последний закрытый бар к концу свечи графика
      var lineCloses = lineCandles.map(function (c) { return c.close; });
      var lineTimes = lineCandles.map(function (c) { return c.time; });
      var lineEma = MTFEMA.ema(lineCloses, len);
      for (var i = 0; i < candles.length; i++) {
        var chartBarEnd = candles[i].time + chartMinSec;
        var idx = lastClosedIndex(lineTimes, lineMinSec, chartBarEnd);
        if (idx !== -1) out[i] = lineEma[idx];
      }
    } else {
      // HTF: lineMin > chartMin
      var htfCloses = lineCandles.map(function (c) { return c.close; });
      var htfTimes = lineCandles.map(function (c) { return c.time; });
      var htfEma = MTFEMA.ema(htfCloses, len);
      var alpha = 2 / (len + 1);
      for (var i = 0; i < candles.length; i++) {
        var ct = candles[i].time;
        var j = htfBarIndex(htfTimes, lineMinSec, ct);
        if (j === -1) continue; // до первого HTF-бара
        if (j === 0) {
          out[i] = null; // по правилу: для j=0 -> null
        } else {
          // live value внутри формирующегося HTF-бара
          out[i] = alpha * candles[i].close + (1 - alpha) * htfEma[j - 1];
        }
      }
    }

    // Сохраняем в кэш
    if (seriesCache.size >= MAX_CACHE) {
      var firstKey = seriesCache.keys().next().value;
      seriesCache.delete(firstKey);
    }
    seriesCache.set(key, out);
    return out;
  };

  // 4. paint
  MTFEMA.paint = function (ctx, W, H, cfg, env) {
    var candles = env.candles;
    if (!candles || !candles.length) return;
    var lines = cfg.lines || [];
    var labelsOn = cfg.labels;

    for (var li = 0; li < lines.length; li++) {
      var line = lines[li];
      if (!line.on || line.len < 1) {
        env.rec('mtfema', { kind: 'line', idx: li, tf: line.tf, len: line.len, pts: 0 });
        continue;
      }
      var series = MTFEMA.series(env.byTf, env.chartTf, line);
      var color = line.col || '#fff';
      var pts = 0;
      var lastVal = null;
      var lastX = null;
      var firstVisible = true;

      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([]);
      ctx.beginPath();

      for (var i = 0; i < candles.length; i++) {
        var val = series[i];
        var x = env.xOfIndex(i);
        if (x === null || x < -20 || x > W + 20) continue;
        if (val === null) {
          lastVal = null;
          lastX = null;
          continue;
        }
        var y = env.yOfPrice(val);
        if (y === null) {
          lastVal = null;
          lastX = null;
          continue;
        }
        pts++;
        if (firstVisible) {
          ctx.moveTo(x, y);
          firstVisible = false;
        } else if (lastVal !== null && lastX !== null) {
          // ступенчатая: горизонталь от lastX до x на уровне lastVal, затем вертикаль
          ctx.lineTo(x, lastVal);
          ctx.lineTo(x, y);
        } else {
          ctx.moveTo(x, y);
        }
        lastVal = y;
        lastX = x;
      }

      // подпись — только у последней свечи графика (ТФ, период, цена)
      var labels = 0;
      var n = candles.length - 1, lx = env.xOfIndex(n), lv = series[n];
      var ly = lv === null ? null : env.yOfPrice(lv);
      if (labelsOn && lx !== null && lx >= -20 && lx <= W + 20 && ly !== null) {
        ctx.save();
        ctx.font = '500 10px -apple-system,BlinkMacSystemFont,Roboto,sans-serif';
        ctx.fillStyle = color;
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        ctx.fillText(env.tfName(line.tf) + ' ' + line.len + ' ' + env.fmt(lv), lx + 6, ly);
        ctx.restore();
        labels = 1;
      }

      ctx.stroke();
      ctx.restore();

      env.rec('mtfema', { kind: 'line', idx: li, tf: line.tf, len: line.len, pts: pts, labels: labels });
    }
  };

  // 5. renderRows
  MTFEMA.renderRows = function (box, draft) {
    // Очистка
    while (box.firstChild) box.removeChild(box.firstChild);

    // Заголовок линий
    var cap = document.createElement('div');
    cap.className = 'cap';
    cap.textContent = 'Линии: таймфрейм, период, цвет';
    box.appendChild(cap);

    var lines = draft.lines || [];
    for (var i = 0; i < lines.length; i++) {
      (function (idx) {
        var line = lines[idx];
        var row = document.createElement('div');
        row.className = 'row';
        row.style.display = 'flex';
        row.style.alignItems = 'center';
        row.style.gap = '8px';
        row.style.marginBottom = '6px';

        // Чекбокс + текст "EMA N"
        var chk = document.createElement('input');
        chk.type = 'checkbox';
        chk.checked = !!line.on;
        chk.style.marginRight = '4px';
        chk.addEventListener('change', function () {
          line.on = chk.checked;
        });
        row.appendChild(chk);

        var label = document.createElement('span');
        label.textContent = 'EMA ' + (idx + 1);
        label.style.minWidth = '60px';
        row.appendChild(label);

        // Select TF
        var sel = document.createElement('select');
        MTFEMA.TFS.forEach(function (tf) {
          var opt = document.createElement('option');
          opt.value = tf[0];
          opt.textContent = tf[1];
          if (tf[0] === line.tf) opt.selected = true;
          sel.appendChild(opt);
        });
        sel.style.flex = '1';
        sel.addEventListener('change', function () {
          line.tf = sel.value;
        });
        row.appendChild(sel);

        // Input len
        var inpLen = document.createElement('input');
        inpLen.type = 'number';
        inpLen.min = '1';
        inpLen.max = '1000';
        inpLen.value = String(line.len);
        inpLen.style.width = '70px';
        inpLen.addEventListener('change', function () {
          var v = parseInt(inpLen.value, 10);
          if (!isNaN(v) && v >= 1 && v <= 1000) line.len = v;
          else inpLen.value = String(line.len);
        });
        row.appendChild(inpLen);

        // Input color
        var inpCol = document.createElement('input');
        inpCol.type = 'color';
        inpCol.value = line.col;
        inpCol.style.width = '40px';
        inpCol.style.height = '24px';
        inpCol.style.border = 'none';
        inpCol.addEventListener('input', function () {
          line.col = inpCol.value;
        });
        row.appendChild(inpCol);

        box.appendChild(row);
      })(i);
    }

    // Заголовок подписей
    var cap2 = document.createElement('div');
    cap2.className = 'cap';
    cap2.style.marginTop = '12px';
    cap2.textContent = 'Подписи';
    box.appendChild(cap2);

    // Чекбокс labels
    var rowLabels = document.createElement('div');
    rowLabels.style.display = 'flex';
    rowLabels.style.alignItems = 'center';
    rowLabels.style.gap = '8px';
    rowLabels.style.marginBottom = '6px';
    var chkLabels = document.createElement('input');
    chkLabels.type = 'checkbox';
    chkLabels.checked = !!draft.labels;
    chkLabels.style.marginRight = '4px';
    chkLabels.addEventListener('change', function () {
      draft.labels = chkLabels.checked;
    });
    rowLabels.appendChild(chkLabels);
    var lblLabels = document.createElement('span');
    lblLabels.textContent = 'Подпись у последней свечи (ТФ + период + цена)';
    rowLabels.appendChild(lblLabels);
    box.appendChild(rowLabels);
  };

  // Экспорт
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = MTFEMA;
  }
  if (typeof window !== 'undefined') {
    window.MTFEMA = MTFEMA;
  }
})(typeof self !== 'undefined' ? self : this);
