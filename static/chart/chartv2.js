// chart/static/chart/chart.js

// 1) Check library availability
console.log('LightweightCharts →', !!window.LightweightCharts);

// 2) Theme management
let dark = false;
function applyTheme() {
  dark = !dark;
  const bg = dark ? '#1f2937' : '#ffffff';
  const txt = dark ? '#d1d5db' : '#1f2937';
  const gridColor = dark ? 'rgba(75,85,99,0.3)' : 'rgba(229,231,235,0.3)';

  chartv2.applyOptions({
    layout: { background: { color: bg }, textColor: txt, fontSize: 12 },
    grid: { vertLines: { color: gridColor }, horzLines: { color: gridColor } },
    crosshair: { vertLine: { color: txt }, horzLine: { color: txt } }
  });
  rsiChart.applyOptions({
    layout: { background: { color: bg }, textColor: txt, fontSize: 12 },
    grid: { vertLines: { color: gridColor }, horzLines: { color: gridColor } },
    crosshair: { vertLine: { color: txt }, horzLine: { color: txt } }
  });
  volumeChart.applyOptions({
    layout: { background: { color: bg }, textColor: txt, fontSize: 12 },
    grid: { vertLines: { color: gridColor }, horzLines: { color: gridColor } },
    crosshair: { vertLine: { color: txt }, horzLine: { color: txt } }
  });
  tooltip.style.background = dark ? 'rgba(31, 41, 55, 0.9)' : '#ffffff';
  tooltip.style.color = dark ? '#e5e7eb' : '#1f2937';
}

// 3) Create charts
const chartv2 = LightweightCharts.createChart(document.getElementById('chart'), {
  layout: { background: { color: '#ffffff' }, textColor: '#000000', fontSize: 12 },
  grid: { vertLines: { color: '#e5e7eb' }, horzLines: { color: '#e5e7eb' } },
  timeScale: { timeVisible: true, secondsVisible: false, borderColor: '#6b7280' },
  rightPriceScale: { borderColor: '#6b7280', scaleMargins: { top: 0.1, bottom: 0.3 } },
  crosshair: { mode: LightweightCharts.CrosshairMode.Magnet },
  handleScroll: true,
  handleScale: true
});
const candleSeries = chartv2.addCandlestickSeries({
  upColor: '#22c55e', downColor: '#ef4444',
  borderVisible: false, wickVisible: true,
  wickUpColor: '#22c55e', wickDownColor: '#ef4444'
});

const rsiChart = LightweightCharts.createChart(document.getElementById('rsiChart'), {
  layout: { background: { color: '#ffffff' }, textColor: '#000000', fontSize: 12 },
  grid: { vertLines: { color: '#e5e7eb' }, horzLines: { color: '#e5e7eb' } },
  timeScale: { timeVisible: false, borderColor: '#6b7280' },
  rightPriceScale: { borderColor: '#6b7280', scaleMargins: { top: 0.1, bottom: 0.1 } },
  crosshair: { mode: LightweightCharts.CrosshairMode.Magnet }
});
const rsiSeries = [];

// Yeni: Hacim grafiği
const volumeChart = LightweightCharts.createChart(document.getElementById('volumeChart'), {
  layout: { background: { color: '#ffffff' }, textColor: '#000000', fontSize: 12 },
  grid: { vertLines: { color: '#e5e7eb' }, horzLines: { color: '#e5e7eb' } },
  timeScale: { timeVisible: false, borderColor: '#6b7280' },
  rightPriceScale: { borderColor: '#6b7280', scaleMargins: { top: 0.1, bottom: 0.1 } },
  crosshair: { mode: LightweightCharts.CrosshairMode.Magnet }
});
const volumeSeries = volumeChart.addHistogramSeries({
  color: '#4b5563',
  priceFormat: { type: 'volume' },
  priceScaleId: ''
});
volumeChart.priceScale('').applyOptions({ scaleMargins: { top: 0.1, bottom: 0.1 } });

// 4) Fetch and process data
let chartData = [], closePrices = [], volumeData = [], dataLoaded = false;

async function fetchData() {
  try {
    const response = await fetch('/chart/data/?symbol=EURUSD=X&interval=1h&period=100d');
    if (!response.ok) throw new Error(`HTTP error ${response.status}`);
    const raw = await response.json();

    chartData = raw.map(bar => ({
      time: Date.parse(bar.time) / 1000,
      open: +bar.open, high: +bar.high,
      low: +bar.low, close: +bar.close,
      volume: bar.volume ? +bar.volume : Math.random() * 10000 // Volume yoksa rastgele
    }));

    if (chartData.length === 0) throw new Error('Gelen veri boş.');
    closePrices = chartData.map(d => d.close);
    volumeData = chartData.map(d => ({ time: d.time, value: d.volume }));
    dataLoaded = true;

    candleSeries.setData(chartData);
    volumeSeries.setData(volumeData);
    chartv2.timeScale().fitContent();
  } catch (e) {
    console.error('Fetch/data error', e);
    alert('Veri yüklenemedi, test verisiyle devam ediliyor.');
    chartData = Array.from({ length: 100 }, (_, i) => ({
      time: Date.now() / 1000 - (99 - i) * 3600,
      open: 1.05 + Math.random() * 0.1,
      high: 1.06 + Math.random() * 0.1,
      low: 1.04 - Math.random() * 0.1,
      close: 1.05 + Math.random() * 0.1,
      volume: Math.random() * 10000
    }));
    closePrices = chartData.map(d => d.close);
    volumeData = chartData.map(d => ({ time: d.time, value: d.volume }));
    dataLoaded = true;

    candleSeries.setData(chartData);
    volumeSeries.setData(volumeData);
    chartv2.timeScale().fitContent();
  }
}
fetchData();

// 5) Custom indicator calculations
function calculateSMA(prices, period) {
  const sma = [];
  for (let i = 0; i < prices.length; i++) {
    if (i < period - 1) sma.push(null);
    else {
      const sum = prices.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
      sma.push(sum / period);
    }
  }
  return sma;
}

function calculateEMA(prices, period, initialSMA = null) {
  const ema = [];
  const multiplier = 2 / (period + 1);
  let prevEma = initialSMA || calculateSMA(prices.slice(0, period), period)[period - 1];

  for (let i = 0; i < prices.length; i++) {
    if (i < period - 1) ema.push(null);
    else if (i === period - 1) ema.push(prevEma);
    else {
      const currentEma = (prices[i] * multiplier) + (prevEma * (1 - multiplier));
      ema.push(currentEma);
      prevEma = currentEma;
    }
  }
  return ema;
}

function calculateRSI(prices, period) {
  const rsi = [];
  let gains = 0, losses = 0, gainCount = 0, lossCount = 0;

  for (let i = 1; i < prices.length; i++) {
    const diff = prices[i] - prices[i - 1];
    if (i < period) {
      if (diff > 0) { gains += diff; gainCount++; }
      else if (diff < 0) { losses -= diff; lossCount++; }
      rsi.push(null);
    } else {
      if (diff > 0) { gains = (gains * (period - 1) + diff) / period; gainCount = period; }
      else if (diff < 0) { losses = (losses * (period - 1) - diff) / period; lossCount = period; }
      const rs = gainCount > 0 ? gains / (lossCount > 0 ? losses : 1) : 0;
      rsi.push(100 - (100 / (1 + rs)));
    }
  }
  return rsi;
}

function calculateMACD(prices, fastPeriod, slowPeriod, signalPeriod) {
  const fastEma = calculateEMA(prices, fastPeriod);
  const slowEma = calculateEMA(prices, slowPeriod);
  const macdLine = [];
  const signalLine = [];

  for (let i = 0; i < prices.length; i++) {
    if (i < slowPeriod - 1) {
      macdLine.push(null);
      signalLine.push(null);
    } else {
      const macd = fastEma[i] - slowEma[i];
      macdLine.push(macd);
      if (i >= slowPeriod - 1 + signalPeriod - 1) {
        const signal = calculateEMA(macdLine.slice(slowPeriod - 1), signalPeriod)[i - (slowPeriod - 1)];
        signalLine.push(signal);
      } else {
        signalLine.push(null);
      }
    }
  }
  return { macd: macdLine, signal: signalLine };
}

function calculateBollingerBands(prices, period, stdDev) {
  const middle = calculateSMA(prices, period);
  const bands = { middle: [], upper: [], lower: [] };

  for (let i = 0; i < prices.length; i++) {
    if (i < period - 1) {
      bands.middle.push(null);
      bands.upper.push(null);
      bands.lower.push(null);
    } else {
      const slice = prices.slice(i - period + 1, i + 1);
      const mean = middle[i];
      const variance = slice.reduce((sum, price) => sum + Math.pow(price - mean, 2), 0) / period;
      const std = Math.sqrt(variance);
      bands.middle.push(mean);
      bands.upper.push(mean + stdDev * std);
      bands.lower.push(mean - stdDev * std);
    }
  }
  return bands;
}

// Yeni İndikatörler
function calculateIchimoku(data, tenkanPeriod = 9, kijunPeriod = 26, senkouSpanBPeriod = 52) {
  const ichimoku = { tenkan: [], kijun: [], senkouSpanA: [], senkouSpanB: [], chikou: [] };
  for (let i = 0; i < data.length; i++) {
    // Tenkan-sen
    if (i < tenkanPeriod - 1) ichimoku.tenkan.push(null);
    else {
      const highs = data.slice(i - tenkanPeriod + 1, i + 1).map(d => d.high);
      const lows = data.slice(i - tenkanPeriod + 1, i + 1).map(d => d.low);
      ichimoku.tenkan.push((Math.max(...highs) + Math.min(...lows)) / 2);
    }
    // Kijun-sen
    if (i < kijunPeriod - 1) ichimoku.kijun.push(null);
    else {
      const highs = data.slice(i - kijunPeriod + 1, i + 1).map(d => d.high);
      const lows = data.slice(i - kijunPeriod + 1, i + 1).map(d => d.low);
      ichimoku.kijun.push((Math.max(...highs) + Math.min(...lows)) / 2);
    }
    // Senkou Span A (gelecekteki değerler için)
    if (i < kijunPeriod - 1) ichimoku.senkouSpanA.push(null);
    else {
      const tenkan = ichimoku.tenkan[i];
      const kijun = ichimoku.kijun[i];
      ichimoku.senkouSpanA.push((tenkan + kijun) / 2);
    }
    // Senkou Span B
    if (i < senkouSpanBPeriod - 1) ichimoku.senkouSpanB.push(null);
    else {
      const highs = data.slice(i - senkouSpanBPeriod + 1, i + 1).map(d => d.high);
      const lows = data.slice(i - senkouSpanBPeriod + 1, i + 1).map(d => d.low);
      ichimoku.senkouSpanB.push((Math.max(...highs) + Math.min(...lows)) / 2);
    }
    // Chikou Span (26 dönem geri)
    if (i < data.length - kijunPeriod) ichimoku.chikou.push(data[i + kijunPeriod]?.close || null);
    else ichimoku.chikou.push(null);
  }
  return ichimoku;
}

function calculateStochastic(data, period = 14, smoothK = 3, smoothD = 3) {
  const stoch = { k: [], d: [] };
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) stoch.k.push(null);
    else {
      const highs = data.slice(i - period + 1, i + 1).map(d => d.high);
      const lows = data.slice(i - period + 1, i + 1).map(d => d.low);
      const highest = Math.max(...highs);
      const lowest = Math.min(...lows);
      const k = ((data[i].close - lowest) / (highest - lowest)) * 100;
      stoch.k.push(k);
    }
  }
  const smoothedK = calculateSMA(stoch.k, smoothK);
  stoch.d = calculateSMA(smoothedK, smoothD);
  return stoch;
}

function calculateATR(data, period = 14) {
  const atr = [];
  for (let i = 0; i < data.length; i++) {
    if (i === 0) atr.push(null);
    else {
      const tr = Math.max(
        data[i].high - data[i].low,
        Math.abs(data[i].high - data[i - 1].close),
        Math.abs(data[i].low - data[i - 1].close)
      );
      if (i < period) atr.push(null);
      else {
        const prevATR = atr[i - 1] || tr;
        atr.push((prevATR * (period - 1) + tr) / period);
      }
    }
  }
  return atr;
}

function calculateADX(data, period = 14) {
  const adx = [], plusDI = [], minusDI = [];
  let trSum = 0, plusDMSum = 0, minusDMSum = 0;

  for (let i = 1; i < data.length; i++) {
    const tr = Math.max(
      data[i].high - data[i].low,
      Math.abs(data[i].high - data[i - 1].close),
      Math.abs(data[i].low - data[i - 1].close)
    );
    const plusDM = data[i].high - data[i - 1].high > data[i - 1].low - data[i].low ? Math.max(data[i].high - data[i - 1].high, 0) : 0;
    const minusDM = data[i - 1].low - data[i].low > data[i].high - data[i - 1].high ? Math.max(data[i - 1].low - data[i].low, 0) : 0;

    if (i < period) {
      trSum += tr;
      plusDMSum += plusDM;
      minusDMSum += minusDM;
      plusDI.push(null);
      minusDI.push(null);
      adx.push(null);
    } else {
      trSum = trSum * (period - 1) / period + tr;
      plusDMSum = plusDMSum * (period - 1) / period + plusDM;
      minusDMSum = minusDMSum * (period - 1) / period + minusDM;

      const plus = (plusDMSum / trSum) * 100;
      const minus = (minusDMSum / trSum) * 100;
      plusDI.push(plus);
      minusDI.push(minus);

      const dx = Math.abs(plus - minus) / (plus + minus) * 100;
      if (i < period * 2 - 1) adx.push(null);
      else adx.push(calculateSMA([adx[i - 1] || dx, dx], 2)[1]);
    }
  }
  return { adx, plusDI, minusDI };
}

function calculateCCI(data, period = 20) {
  const cci = [];
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) cci.push(null);
    else {
      const typicalPrices = data.slice(i - period + 1, i + 1).map(d => (d.high + d.low + d.close) / 3);
      const mean = typicalPrices.reduce((a, b) => a + b, 0) / period;
      const meanDeviation = typicalPrices.reduce((sum, price) => sum + Math.abs(price - mean), 0) / period;
      const currentTypicalPrice = (data[i].high + data[i].low + data[i].close) / 3;
      cci.push((currentTypicalPrice - mean) / (0.015 * meanDeviation));
    }
  }
  return cci;
}

// Yeni: Hareketli Ortalama Crossover Sinyalleri
function calculateMACrossover(prices, shortPeriod = 10, longPeriod = 20) {
  const shortMA = calculateEMA(prices, shortPeriod);
  const longMA = calculateEMA(prices, longPeriod);
  const signals = [];
  for (let i = 1; i < prices.length; i++) {
    if (i < longPeriod) signals.push(null);
    else {
      const prevShort = shortMA[i - 1], prevLong = longMA[i - 1];
      const currShort = shortMA[i], currLong = longMA[i];
      if (prevShort < prevLong && currShort > currLong) signals.push('buy');
      else if (prevShort > prevLong && currShort < currLong) signals.push('sell');
      else signals.push(null);
    }
  }
  return signals;
}

// 6) Indicator management
const indicators = {
  sma: { period: 14, color: '#eab308', offset: 13, name: 'SMA 14' },
  ema: { period: 50, color: '#06b6d4', offset: 49, name: 'EMA 50' },
  rsi: { period: 14, color: '#f59e0b', offset: 13, name: 'RSI 14' },
  macd: { fast: 12, slow: 26, signal: 9, color: '#8b5cf6', signalColor: '#ec4899', name: 'MACD' },
  bb: { period: 20, stdDev: 2, color: '#3b82f6', name: 'Bollinger Bands' },
  ichimoku: { tenkan: 9, kijun: 26, senkouB: 52, color: '#10b981', name: 'Ichimoku Cloud' },
  stochastic: { period: 14, smoothK: 3, smoothD: 3, color: '#f97316', name: 'Stochastic' },
  atr: { period: 14, color: '#a855f7', name: 'ATR 14' },
  adx: { period: 14, color: '#ef4444', name: 'ADX 14' },
  cci: { period: 20, color: '#3b82f6', name: 'CCI 20' }
};

const activeIndicators = new Map();

document.getElementById('indicatorSelector').addEventListener('change', e => {
  if (!dataLoaded || !chartData || !closePrices) {
    alert('Data is not yet loaded. Please wait a moment and try again.');
    return;
  }

  // Clear existing indicators
  activeIndicators.forEach(ind => {
    if (ind.series) chartv2.removeSeries(ind.series);
    if (ind.macdSignal) chartv2.removeSeries(ind.macdSignal);
    if (ind.bbUpper) chartv2.removeSeries(ind.bbUpper);
    if (ind.bbLower) chartv2.removeSeries(ind.bbLower);
    if (ind.rsiSeries) {
      const index = rsiSeries.indexOf(ind.rsiSeries);
      if (index !== -1) rsiSeries.splice(index, 1);
      rsiChart.removeSeries(ind.rsiSeries);
    }
    if (ind.ichimokuTenkan) chartv2.removeSeries(ind.ichimokuTenkan);
    if (ind.ichimokuKijun) chartv2.removeSeries(ind.ichimokuKijun);
    if (ind.ichimokuSenkouA) chartv2.removeSeries(ind.ichimokuSenkouA);
    if (ind.ichimokuSenkouB) chartv2.removeSeries(ind.ichimokuSenkouB);
    if (ind.ichimokuChikou) chartv2.removeSeries(ind.ichimokuChikou);
    if (ind.stochK) rsiChart.removeSeries(ind.stochK);
    if (ind.stochD) rsiChart.removeSeries(ind.stochD);
    if (ind.atrSeries) rsiChart.removeSeries(ind.atrSeries);
    if (ind.adxSeries) rsiChart.removeSeries(ind.adxSeries);
    if (ind.plusDI) rsiChart.removeSeries(ind.plusDI);
    if (ind.minusDI) rsiChart.removeSeries(ind.minusDI);
    if (ind.cciSeries) rsiChart.removeSeries(ind.cciSeries);
    if (ind.maCrossover) ind.maCrossover.forEach(marker => candleSeries.setMarkers(candleSeries.markers().filter(m => m.id !== marker.id)));
  });
  activeIndicators.clear();

  const selected = Array.from(e.target.selectedOptions).map(opt => opt.value);
  selected.forEach(sel => {
    if (!sel) return;

    let vals, offset, series;
    const config = indicators[sel];
    const indData = {};

    if (sel === 'sma') {
      vals = calculateSMA(closePrices, config.period);
      offset = config.offset;
      series = chartv2.addLineSeries({ color: config.color, lineWidth: 2, title: config.name });
      indData.series = series;
    } else if (sel === 'ema') {
      vals = calculateEMA(closePrices, config.period);
      offset = config.offset;
      series = chartv2.addLineSeries({ color: config.color, lineWidth: 2, title: config.name });
      indData.series = series;
    } else if (sel === 'rsi') {
      vals = calculateRSI(closePrices, config.period);
      offset = config.offset;
      series = rsiChart.addLineSeries({ color: config.color, lineWidth: 2, title: config.name });
      indData.rsiSeries = series;
      rsiSeries.push(series);
    } else if (sel === 'macd') {
      const macdData = calculateMACD(closePrices, config.fast, config.slow, config.signal);
      vals = macdData.macd;
      offset = config.slow - 1;
      series = chartv2.addLineSeries({ color: config.color, lineWidth: 2, title: 'MACD' });
      indData.series = series;
      indData.macdSignal = chartv2.addLineSeries({ color: config.signalColor, lineWidth: 2, title: 'Signal' });
      const signalPts = macdData.signal.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      indData.macdSignal.setData(signalPts);
    } else if (sel === 'bb') {
      const bbData = calculateBollingerBands(closePrices, config.period, config.stdDev);
      offset = config.period - 1;
      series = chartv2.addLineSeries({ color: config.color, lineWidth: 2, title: 'BB Middle' });
      indData.series = series;
      indData.bbUpper = chartv2.addLineSeries({ color: config.color, lineWidth: 1, title: 'BB Upper' });
      indData.bbLower = chartv2.addLineSeries({ color: config.color, lineWidth: 1, title: 'BB Lower' });
      const upperPts = bbData.upper.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      const lowerPts = bbData.lower.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      indData.bbUpper.setData(upperPts);
      indData.bbLower.setData(lowerPts);
      vals = bbData.middle;
    } else if (sel === 'ichimoku') {
      const ichimokuData = calculateIchimoku(chartData, config.tenkan, config.kijun, config.senkouB);
      offset = config.kijun - 1;
      indData.ichimokuTenkan = chartv2.addLineSeries({ color: config.color, lineWidth: 1, title: 'Tenkan-sen' });
      indData.ichimokuKijun = chartv2.addLineSeries({ color: '#ef4444', lineWidth: 1, title: 'Kijun-sen' });
      indData.ichimokuSenkouA = chartv2.addLineSeries({ color: '#10b981', lineWidth: 1, title: 'Senkou Span A' });
      indData.ichimokuSenkouB = chartv2.addLineSeries({ color: '#f97316', lineWidth: 1, title: 'Senkou Span B' });
      indData.ichimokuChikou = chartv2.addLineSeries({ color: '#a855f7', lineWidth: 1, title: 'Chikou Span' });

      const tenkanPts = ichimokuData.tenkan.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      const kijunPts = ichimokuData.kijun.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      const senkouAPts = ichimokuData.senkouSpanA.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time + config.kijun * 3600, value: v };
      }).filter(pt => pt !== null);
      const senkouBPts = ichimokuData.senkouSpanB.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time + config.kijun * 3600, value: v };
      }).filter(pt => pt !== null);
      const chikouPts = ichimokuData.chikou.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);

      indData.ichimokuTenkan.setData(tenkanPts);
      indData.ichimokuKijun.setData(kijunPts);
      indData.ichimokuSenkouA.setData(senkouAPts);
      indData.ichimokuSenkouB.setData(senkouBPts);
      indData.ichimokuChikou.setData(chikouPts);
    } else if (sel === 'stochastic') {
      const stochData = calculateStochastic(chartData, config.period, config.smoothK, config.smoothD);
      offset = config.period - 1;
      indData.stochK = rsiChart.addLineSeries({ color: config.color, lineWidth: 2, title: 'Stochastic %K' });
      indData.stochD = rsiChart.addLineSeries({ color: '#ef4444', lineWidth: 2, title: 'Stochastic %D' });

      const kPts = stochData.k.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      const dPts = stochData.d.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);

      indData.stochK.setData(kPts);
      indData.stochD.setData(dPts);
    } else if (sel === 'atr') {
      vals = calculateATR(chartData, config.period);
      offset = config.period - 1;
      series = rsiChart.addLineSeries({ color: config.color, lineWidth: 2, title: config.name });
      indData.atrSeries = series;
    } else if (sel === 'adx') {
      const adxData = calculateADX(chartData, config.period);
      offset = config.period * 2 - 1;
      indData.adxSeries = rsiChart.addLineSeries({ color: config.color, lineWidth: 2, title: 'ADX' });
      indData.plusDI = rsiChart.addLineSeries({ color: '#10b981', lineWidth: 1, title: '+DI' });
      indData.minusDI = rsiChart.addLineSeries({ color: '#f97316', lineWidth: 1, title: '-DI' });

      const adxPts = adxData.adx.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      const plusDIPts = adxData.plusDI.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      const minusDIPts = adxData.minusDI.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);

      indData.adxSeries.setData(adxPts);
      indData.plusDI.setData(plusDIPts);
      indData.minusDI.setData(minusDIPts);
    } else if (sel === 'cci') {
      vals = calculateCCI(chartData, config.period);
      offset = config.period - 1;
      series = rsiChart.addLineSeries({ color: config.color, lineWidth: 2, title: config.name });
      indData.cciSeries = series;
    }

    if (series && vals) {
      const pts = vals.map((v, i) => {
        if (i + offset >= chartData.length || v === null) return null;
        return { time: chartData[i + offset].time, value: v };
      }).filter(pt => pt !== null);
      series.setData(pts);
    }

    // MA Crossover Sinyalleri
    const signals = calculateMACrossover(closePrices, 10, 20);
    const markers = signals.map((signal, i) => {
      if (signal === 'buy') {
        return { time: chartData[i].time, position: 'belowBar', color: '#22c55e', shape: 'arrowUp', text: 'Buy', id: `buy_${i}` };
      } else if (signal === 'sell') {
        return { time: chartData[i].time, position: 'aboveBar', color: '#ef4444', shape: 'arrowDown', text: 'Sell', id: `sell_${i}` };
      }
      return null;
    }).filter(m => m !== null);
    candleSeries.setMarkers(markers);
    indData.maCrossover = markers;

    activeIndicators.set(sel, indData);
  });
});

// 7) Drawing tools
let drawingMode = null, startPoint = null, drawings = [], tempSeries = null;
const drawingToolSelector = document.getElementById('drawingToolSelector');
const lineColorPicker = document.getElementById('lineColorPicker');
const lineWidthPicker = document.getElementById('lineWidthPicker');
const drawingStatus = document.createElement('div');
drawingStatus.style = `position: absolute; top: 10px; left: 10px; color: #e5e7eb; background: rgba(31, 41, 55, 0.8); padding: 5px; border-radius: 4px; z-index: 1000; display: none;`;
document.body.appendChild(drawingStatus);

drawingToolSelector.addEventListener('change', e => {
  drawingMode = e.target.value;
  startPoint = null;
  if (tempSeries) {
    chartv2.removeSeries(tempSeries);
    tempSeries = null;
  }
  if (drawingMode) {
    drawingStatus.style.display = 'block';
    drawingStatus.innerHTML = `Drawing ${drawingMode}: Click to set start point (Esc to cancel)`;
  } else {
    drawingStatus.style.display = 'none';
  }
});

function getFibLevels(startPrice, endPrice) {
  const diff = endPrice - startPrice;
  return [
    { level: 0.0, price: startPrice },
    { level: 0.236, price: startPrice + diff * 0.236 },
    { level: 0.382, price: startPrice + diff * 0.382 },
    { level: 0.5, price: startPrice + diff * 0.5 },
    { level: 0.618, price: startPrice + diff * 0.618 },
    { level: 0.786, price: startPrice + diff * 0.786 },
    { level: 1.0, price: endPrice }
  ];
}

chartv2.subscribeClick(param => {
  if (!param.time || !param.point || !dataLoaded || !drawingMode) return;

  const priceScale = chartv2.priceScale('right');
  const price = priceScale.coordinateToPrice(param.point.y);

  if (!startPoint) {
    startPoint = { time: param.time, price: price };
    drawingStatus.innerHTML = `Drawing ${drawingMode}: Click to set end point (Esc to cancel)`;
    return;
  }

  const endPoint = { time: param.time, price: price };
  const color = lineColorPicker.value;
  const lineWidth = parseInt(lineWidthPicker.value);

  if (tempSeries) {
    chartv2.removeSeries(tempSeries);
    tempSeries = null;
  }

  const drawSeries = (data, title, style = LightweightCharts.LineStyle.Solid) => {
    const series = chartv2.addLineSeries({
      color: color,
      lineStyle: style,
      lineWidth: lineWidth,
      title: title
    });
    series.setData(data);
    return series;
  };

  let newDrawing = { type: drawingMode, series: [], label: '' };
  if (drawingMode === 'trendLine') {
    const line = drawSeries([
      { time: startPoint.time, value: startPoint.price },
      { time: endPoint.time, value: endPoint.price }
    ], `Trend Line ${drawings.length + 1}`);
    newDrawing.series = [line];
    newDrawing.label = `Trend Line ${drawings.length + 1}`;
  } else if (drawingMode === 'horizontalLine') {
    const line = drawSeries([
      { time: chartData[0].time, value: startPoint.price },
      { time: chartData[chartData.length - 1].time, value: startPoint.price }
    ], `Horizontal Line ${drawings.length + 1}`);
    newDrawing.series = [line];
    newDrawing.label = `Horizontal Line ${drawings.length + 1}`;
  } else if (drawingMode === 'verticalLine') {
    const priceRange = candleSeries.priceScale().priceRange();
    const minPrice = priceRange.minValue();
    const maxPrice = priceRange.maxValue();
    const line = drawSeries([
      { time: startPoint.time, value: minPrice },
      { time: startPoint.time, value: maxPrice }
    ], `Vertical Line ${drawings.length + 1}`);
    newDrawing.series = [line];
    newDrawing.label = `Vertical Line ${drawings.length + 1}`;
  } else if (drawingMode === 'dashedLine') {
    const line = drawSeries([
      { time: startPoint.time, value: startPoint.price },
      { time: endPoint.time, value: endPoint.price }
    ], `Dashed Line ${drawings.length + 1}`, LightweightCharts.LineStyle.Dashed);
    newDrawing.series = [line];
    newDrawing.label = `Dashed Line ${drawings.length + 1}`;
  } else if (drawingMode === 'parallelChannel') {
    const slope = (endPoint.price - startPoint.price) / (endPoint.time - startPoint.time);
    const offset = (endPoint.price - startPoint.price) / 2;
    const mainLine = drawSeries([
      { time: startPoint.time, value: startPoint.price },
      { time: endPoint.time, value: endPoint.price }
    ], `Channel Main ${drawings.length + 1}`);
    const upperLine = drawSeries([
      { time: startPoint.time, value: startPoint.price + offset },
      { time: endPoint.time, value: endPoint.price + offset }
    ], `Channel Upper ${drawings.length + 1}`);
    const lowerLine = drawSeries([
      { time: startPoint.time, value: startPoint.price - offset },
      { time: endPoint.time, value: endPoint.price - offset }
    ], `Channel Lower ${drawings.length + 1}`);
    newDrawing.series = [mainLine, upperLine, lowerLine];
    newDrawing.label = `Parallel Channel ${drawings.length + 1}`;
  } else if (drawingMode === 'fibRetracement') {
    const fibLevels = getFibLevels(startPoint.price, endPoint.price);
    const fibSeries = fibLevels.map(level => {
      return drawSeries([
        { time: startPoint.time, value: level.price },
        { time: endPoint.time, value: level.price }
      ], `Fib ${level.level}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Retracement ${drawings.length + 1}`;
  } else if (drawingMode === 'fibChannel') {
    const fibLevels = getFibLevels(startPoint.price, endPoint.price);
    const fibSeries = fibLevels.map(level => {
      return drawSeries([
        { time: startPoint.time, value: level.price },
        { time: endPoint.time, value: level.price }
      ], `Fib Channel ${level.level}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Channel ${drawings.length + 1}`;
  } else if (drawingMode === 'fibTimeZones') {
    const timeDiff = endPoint.time - startPoint.time;
    const fibRatios = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0];
    const priceRange = candleSeries.priceScale().priceRange();
    const minPrice = priceRange.minValue();
    const maxPrice = priceRange.maxValue();
    const fibSeries = fibRatios.map(ratio => {
      const time = startPoint.time + timeDiff * ratio;
      return drawSeries([
        { time: time, value: minPrice },
        { time: time, value: maxPrice }
      ], `Fib Time ${ratio}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Time Zones ${drawings.length + 1}`;
  } else if (drawingMode === 'fibSpeedFan') {
    const fibRatios = [0.236, 0.382, 0.5, 0.618, 0.786];
    const timeDiff = endPoint.time - startPoint.time;
    const priceDiff = endPoint.price - startPoint.price;
    const fibSeries = fibRatios.map(ratio => {
      const priceAtEnd = startPoint.price + priceDiff * ratio;
      return drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: endPoint.time, value: priceAtEnd }
      ], `Fib Fan ${ratio}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Speed Fan ${drawings.length + 1}`;
  } else if (drawingMode === 'fibCircles') {
    const fibLevels = getFibLevels(startPoint.price, endPoint.price);
    const fibSeries = fibLevels.map(level => {
      return drawSeries([
        { time: chartData[0].time, value: level.price },
        { time: chartData[chartData.length - 1].time, value: level.price }
      ], `Fib Circle ${level.level}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Circles ${drawings.length + 1}`;
  } else if (drawingMode === 'fibSpiral') {
    const fibLevels = getFibLevels(startPoint.price, endPoint.price);
    const fibSeries = fibLevels.map(level => {
      return drawSeries([
        { time: startPoint.time, value: level.price },
        { time: endPoint.time, value: level.price }
      ], `Fib Spiral ${level.level}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Spiral ${drawings.length + 1}`;
  } else if (drawingMode === 'fibExtension') {
    const fibLevels = [1.618, 2.618, 4.236];
    const priceDiff = endPoint.price - startPoint.price;
    const fibSeries = fibLevels.map(level => {
      const price = startPoint.price + priceDiff * level;
      return drawSeries([
        { time: startPoint.time, value: price },
        { time: endPoint.time, value: price }
      ], `Fib Ext ${level}`);
    });
    newDrawing.series = fibSeries;
    newDrawing.label = `Fibonacci Extension ${drawings.length + 1}`;
  } else if (drawingMode === 'gannBox') {
    const midTime = (startPoint.time + endPoint.time) / 2;
    const midPrice = (startPoint.price + endPoint.price) / 2;
    const boxSeries = [
      drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: endPoint.time, value: startPoint.price }
      ], `Gann Box 1`),
      drawSeries([
        { time: startPoint.time, value: endPoint.price },
        { time: endPoint.time, value: endPoint.price }
      ], `Gann Box 2`),
      drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: startPoint.time, value: endPoint.price }
      ], `Gann Box 3`),
      drawSeries([
        { time: endPoint.time, value: startPoint.price },
        { time: endPoint.time, value: endPoint.price }
      ], `Gann Box 4`),
      drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: endPoint.time, value: endPoint.price }
      ], `Gann Box Diagonal 1`),
      drawSeries([
        { time: startPoint.time, value: endPoint.price },
        { time: endPoint.time, value: startPoint.price }
      ], `Gann Box Diagonal 2`)
    ];
    newDrawing.series = boxSeries;
    newDrawing.label = `Gann Box ${drawings.length + 1}`;
  } else if (drawingMode === 'gannSquare') {
    const timeDiff = endPoint.time - startPoint.time;
    const priceDiff = endPoint.price - startPoint.price;
    const squareSeries = [
      drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: startPoint.time + priceDiff, value: startPoint.price }
      ], `Gann Square 1`),
      drawSeries([
        { time: startPoint.time, value: startPoint.price + priceDiff },
        { time: startPoint.time + priceDiff, value: startPoint.price + priceDiff }
      ], `Gann Square 2`),
      drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: startPoint.time, value: startPoint.price + priceDiff }
      ], `Gann Square 3`),
      drawSeries([
        { time: startPoint.time + priceDiff, value: startPoint.price },
        { time: startPoint.time + priceDiff, value: startPoint.price + priceDiff }
      ], `Gann Square 4`)
    ];
    newDrawing.series = squareSeries;
    newDrawing.label = `Gann Square ${drawings.length + 1}`;
  } else if (drawingMode === 'gannFan') {
    const angles = [1/8, 1/4, 1/3, 1/2, 1, 2, 3, 4, 8];
    const timeDiff = endPoint.time - startPoint.time;
    const priceDiff = endPoint.price - startPoint.price;
    const fanSeries = angles.map(angle => {
      const priceAtEnd = startPoint.price + (timeDiff * angle);
      return drawSeries([
        { time: startPoint.time, value: startPoint.price },
        { time: endPoint.time, value: priceAtEnd }
      ], `Gann Fan ${angle}`);
    });
    newDrawing.series = fanSeries;
    newDrawing.label = `Gann Fan ${drawings.length + 1}`;
  }

  drawings.push(newDrawing);
  saveDrawings(); // Çizimleri kaydet
  startPoint = null;
  drawingToolSelector.value = '';
  drawingMode = null;
  drawingStatus.style.display = 'none';
});

// Yeni: Çizim modunu iptal etme (Escape tuşu)
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && drawingMode) {
    drawingMode = null;
    startPoint = null;
    if (tempSeries) {
      chartv2.removeSeries(tempSeries);
      tempSeries = null;
    }
    drawingToolSelector.value = '';
    drawingStatus.style.display = 'none';
  }
});

// Delete last drawing
document.getElementById('deleteLastDrawing').addEventListener('click', () => {
  if (drawings.length) {
    const lastDrawing = drawings.pop();
    lastDrawing.series.forEach(series => chartv2.removeSeries(series));
    saveDrawings();
  }
});

// Yeni: Çizimleri kaydetme ve yükleme
function saveDrawings() {
  const drawingData = drawings.map(d => ({
    type: d.type,
    series: d.series.map(s => ({
      data: s.data(),
      options: s.options()
    })),
    label: d.label
  }));
  localStorage.setItem('chartDrawings', JSON.stringify(drawingData));
}

function loadDrawings() {
  const saved = localStorage.getItem('chartDrawings');
  if (saved) {
    const drawingData = JSON.parse(saved);
    drawings.length = 0;
    drawingData.forEach(d => {
      const newSeries = d.series.map(s => {
        const series = chartv2.addLineSeries(s.options);
        series.setData(s.data);
        return series;
      });
      drawings.push({ type: d.type, series: newSeries, label: d.label });
    });
  }
}
loadDrawings();

// 8) Sync crosshair between charts
chartv2.subscribeCrosshairMove(param => {
  if (param.time) {
    rsiChart.timeScale().scrollToPosition(param.time, false);
    volumeChart.timeScale().scrollToPosition(param.time, false);
  }
});
rsiChart.subscribeCrosshairMove(param => {
  if (param.time) {
    chartv2.timeScale().scrollToPosition(param.time, false);
    volumeChart.timeScale().scrollToPosition(param.time, false);
  }
});
volumeChart.subscribeCrosshairMove(param => {
  if (param.time) {
    chartv2.timeScale().scrollToPosition(param.time, false);
    rsiChart.timeScale().scrollToPosition(param.time, false);
  }
});

// 9) Theme toggle
document.getElementById('themeToggle').addEventListener('click', applyTheme);

// 10) Resize handling
function resizeCharts() {
  chartv2.resize(
    document.getElementById('chart').clientWidth,
    Math.max(300, window.innerHeight * 0.6)
  );
  rsiChart.resize(
    document.getElementById('rsiChart').clientWidth,
    Math.max(100, window.innerHeight * 0.2)
  );
  volumeChart.resize(
    document.getElementById('volumeChart').clientWidth,
    Math.max(100, window.innerHeight * 0.2)
  );
}
window.addEventListener('resize', resizeCharts);
resizeCharts();

// 11) Tooltip (Geliştirilmiş)
const tooltip = document.createElement('div');
tooltip.style = `position: absolute; background: ${dark ? '#1f2937' : '#ffffff'}; color: ${dark ? '#d1d5db' : '#1f2937'};
  padding: 8px; border: 1px solid #6b7280; border-radius: 4px; pointer-events: none; z-index: 1000; display: none;`;
document.body.appendChild(tooltip);

chartv2.subscribeCrosshairMove(param => {
  if (!param.time || !param.seriesPrices) return;
  const price = param.seriesPrices.get(candleSeries);
  if (!price) return;

  const volume = chartData.find(d => d.time === param.time)?.volume || 0;
  const activeInds = Array.from(activeIndicators.entries()).map(([key, ind]) => {
    let value = '';
    if (ind.series) {
      const data = ind.series.data();
      const point = data.find(d => d.time === param.time);
      value = point ? point.value.toFixed(2) : 'N/A';
    } else if (ind.rsiSeries) {
      const data = ind.rsiSeries.data();
      const point = data.find(d => d.time === param.time);
      value = point ? point.value.toFixed(2) : 'N/A';
    }
    return `${indicators[key].name}: ${value}`;
  }).join('<br>');

  tooltip.style.display = 'block';
  tooltip.innerHTML = `
    Time: ${new Date(param.time * 1000).toLocaleString()}<br>
    Open: ${price.open.toFixed(4)}<br>
    High: ${price.high.toFixed(4)}<br>
    Low: ${price.low.toFixed(4)}<br>
    Close: ${price.close.toFixed(4)}<br>
    Volume: ${volume.toFixed(0)}<br>
    ${activeInds}
  `;
  tooltip.style.left = `${param.point.x + 10}px`;
  tooltip.style.top = `${param.point.y + 10}px`;
});

chartv2.subscribeCrosshairMove(param => {
  if (!param.time) tooltip.style.display = 'none';
});

// Yeni: Zoom Butonları
document.getElementById('zoomIn').addEventListener('click', () => {
  const visibleRange = chartv2.timeScale().getVisibleLogicalRange();
  if (visibleRange) {
    const delta = (visibleRange.to - visibleRange.from) * 0.1;
    chartv2.timeScale().setVisibleLogicalRange({
      from: visibleRange.from + delta,
      to: visibleRange.to - delta
    });
  }
});

document.getElementById('zoomOut').addEventListener('click', () => {
  const visibleRange = chartv2.timeScale().getVisibleLogicalRange();
  if (visibleRange) {
    const delta = (visibleRange.to - visibleRange.from) * 0.1;
    chartv2.timeScale().setVisibleLogicalRange({
      from: visibleRange.from - delta,
      to: visibleRange.to + delta
    });
  }
});

// Yeni: Fiyat ölçeği otomatik ayarlama
document.getElementById('autoScale').addEventListener('click', () => {
  chartv2.priceScale('right').applyOptions({ autoScale: true });
  chartv2.timeScale().fitContent();
});

// Yeni: Grafik Snapshot
document.getElementById('snapshot').addEventListener('click', () => {
  chartv2.takeScreenshot().then(canvas => {
    const link = document.createElement('a');
    link.download = 'chart-snapshot.png';
    link.href = canvas.toDataURL('image/png');
    link.click();
  });
});