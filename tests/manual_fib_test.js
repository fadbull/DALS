const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const timeScale = {
  timeToCoordinate: time => time,
  logicalToCoordinate: index => index * 100
};
const sandbox = {
  document: {readyState: 'loading', addEventListener() {}},
  state: {sym: 'BTC'},
  candles: () => [{time: 0}, {time: 100}],
  chart: {timeScale: () => timeScale},
  series: {
    priceToCoordinate: price => 500 - price,
    priceFormatter: () => ({format: price => price.toFixed(2)})
  }
};
sandbox.window = sandbox;
for (const file of ['draw_geometry.js', 'draw_render.js', 'draw_props.js', 'draw_props_position.js', 'draw_events.js', 'draw_toolbar.js', 'draw.js']) {
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../dashboard', file), 'utf8'), sandbox);
}

const style = {color: '#2962ff', w: 1, dash: 'solid', alpha: 1, fill: 0};
const shape = (kind, id, first, second) => ({
  ...style, kind, id, pts: [{t: 0, p: first}, {t: 100, p: second}]
});
sandbox.DRAW.shapes().push(shape('fib', 'up', 100, 200));
sandbox.DRAW.shapes().push(shape('fib', 'down', 200, 100));
sandbox.DRAW.shapes().push(shape('line', 'line', 140, 160));

const lines = [], labels = [];
let current;
const ctx = {
  save() {}, restore() {}, setLineDash() {},
  measureText(text) { return {width: text.length * 6}; }, fillRect() {},
  beginPath() { current = []; },
  moveTo(x, y) { current.push([x, y]); },
  lineTo(x, y) { current.push([x, y]); },
  stroke() { lines.push(current); },
  fillText(text, x, y) { labels.push({text, x, y}); }
};
const settings = {levels: [
  {value: -0.27, enabled: true},
  {value: 0, enabled: true},
  {value: 0.382, enabled: false},
  {value: 0.5, enabled: true},
  {value: 1, enabled: true},
  {value: 1.5, enabled: true}
]};
sandbox.paintDrawings(ctx, 800, 600, settings);
sandbox.paintDrawingTexts(ctx, 800, 600, settings);

assert.deepStrictEqual(lines, [
  [[0, 273], [100, 273]], [[0, 300], [100, 300]],
  [[0, 350], [100, 350]], [[0, 400], [100, 400]],
  [[0, 450], [100, 450]], [[0, 427], [100, 427]],
  [[0, 400], [100, 400]], [[0, 350], [100, 350]],
  [[0, 300], [100, 300]], [[0, 250], [100, 250]],
  [[0, 360], [100, 340]]
]);
assert.deepStrictEqual(labels.map(label => label.text), [
  '-0.27 (227.00)', '0 (200.00)', '0.5 (150.00)', '1 (100.00)', '1.5 (50.00)',
  '-0.27 (73.00)', '0 (100.00)', '0.5 (150.00)', '1 (200.00)', '1.5 (250.00)'
]);
settings.levels[2].enabled = true;
lines.length = 0;
labels.length = 0;
sandbox.paintDrawings(ctx, 800, 600, settings);
sandbox.paintDrawingTexts(ctx, 800, 600, settings);
assert(lines.some(line => line[0][1] === 338.2 && line[1][1] === 338.2));
assert(labels.some(label => label.text === '0.382 (161.80)'));
sandbox.DRAW.shapes()[0].label = 'MyFibLabel';
labels.length = 0;
sandbox.paintDrawingTexts(ctx, 800, 600, settings);
assert(labels.some(label => label.text === 'MyFibLabel'), 'Fibonacci label is visible');
console.log('manual Fibonacci renderer checks passed');
