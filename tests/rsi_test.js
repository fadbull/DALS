'use strict';

const assert = require('node:assert/strict');
const RSI = require('../dashboard/rsi.js');

const closes = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08,
  45.89, 46.03, 45.61, 46.28, 46.28, 46.00, 46.03];
const bars = prices => prices.map((close, time) => ({time, open:close, high:close, low:close, close}));
const values = RSI.values(bars(closes), 14, 'close');
assert.equal(values[13], null);
assert.ok(Math.abs(values[14] - 70.464135) < 0.00001);
assert.ok(Math.abs(values[15] - 66.249619) < 0.00001);
assert.equal(RSI.values(bars([1, 1, 1, 1]), 2, 'close')[2], 50);
assert.equal(RSI.values(bars([1, 2, 3, 4]), 2, 'close')[2], 100);
assert.equal(RSI.values(bars([4, 3, 2, 1]), 2, 'close')[2], 0);

const cfg = {left:1, right:1, minDistance:2, maxDistance:5};
function detect(values, first, second, side) {
  const candles = values.map((value, time) => ({time, low:100, high:100}));
  candles[1][side] = first;
  candles[4][side] = second;
  return RSI.divergences(candles, values, cfg);
}
assert.ok(detect([50, 20, 50, 45, 25, 48, 50, 50], 90, 80, 'low')
  .some(d => d.type === 'bull' && d.from === 1 && d.to === 4));
assert.ok(detect([50, 25, 50, 45, 20, 48, 50, 50], 80, 90, 'low')
  .some(d => d.type === 'hiddenBull'));
assert.ok(detect([50, 80, 50, 55, 75, 52, 50, 50], 110, 120, 'high')
  .some(d => d.type === 'bear'));
assert.ok(detect([50, 75, 50, 55, 80, 52, 50, 50], 120, 110, 'high')
  .some(d => d.type === 'hiddenBear'));
assert.equal(detect([50, 20, 50, 45, 25, 48], 90, 80, 'low').length, 0,
  'the unfinished candle must not confirm a pivot');
assert.equal(RSI.divergences(
  [{low:100}, {low:90}, {low:100}, {low:100}, {low:80}, {low:100}, {low:100}],
  [50, 20, 50, 45, 25, 48, 50], {...cfg, minDistance:4}).length, 0);

console.log('RSI calculation and divergence tests passed');
