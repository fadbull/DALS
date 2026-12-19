(function startDashboard(window) {
  const core = window.AppCore;
  const {createIndicatorCanvas, createStructureRenderer, createIndicatorRenderer,
    createSettingsModule, createLiveModule} = window.DashboardFactories;
  const canvas = createIndicatorCanvas(core, {window, document: window.document});
  const structure = createStructureRenderer(core, canvas);
  const indicators = createIndicatorRenderer(core, canvas, structure, {
    window, document: window.document, RSI: window.RSI, MTFEMA: window.MTFEMA
  });
  const settings = createSettingsModule(core, indicators, structure, canvas, {
    window, document: window.document, MTFEMA: window.MTFEMA
  });

  core.connect({
    settings,
    painter: () => indicators.paint(),
    candleOptions: canvas.candleOpts
  });

  const live = createLiveModule(core, settings, {
    window, document: window.document, RSI: window.RSI
  });
  Object.assign(window, {
    changed: settings.changed,
    closeModals: settings.closeModals,
    openSettings: settings.openSettings,
    openManualFibSettings: settings.openManualFibSettings,
    openPositionSettings: settings.openPositionSettings,
    setManualFibLevels: settings.setManualFibLevels,
    paint: indicators.paint,
    rec: canvas.rec,
    paintCandlesTop: canvas.paintCandlesTop,
    lastX: canvas.lastX,
    plotWidth: canvas.plotWidth,
    yOf: canvas.yOf,
    xEnd: structure.xEnd,
    structOf: structure.structOf,
    LIVE: live.LIVE,
    __onStreamData: live.onStreamData,
    applyTick: live.applyTick,
    applySnapshot: live.applySnapshot,
    renderStatus: live.renderStatus
  });
  Object.defineProperty(window, 'lastOkTs', {
    configurable: true,
    get: () => live.lastOkTs,
    set: value => { live.lastOkTs = value; }
  });
  live.boot();
})(window);
