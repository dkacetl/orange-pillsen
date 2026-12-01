// Paste into the DevTools console on a CoinGlass on-chain metric page, e.g.
//   https://www.coinglass.com/pro/onchain/bitcoin-daily-miner-revenue
// once the main chart has rendered. Downloads <page-slug>.csv with every series of the
// main chart (the metric itself, its 30D MA and "BTC price"), one row per day.
//
// Why from the chart: CoinGlass offers only "Download PNG", and its API
// (fapi.coinglass.com/api/onchain/data) returns no plain data to a plain fetch. The chart is
// Highcharts, exposed as window._Highcharts; series data is [[utcMillis, value], ...].
(() => {
  const chart = (window._Highcharts?.charts || []).filter(Boolean)[0];
  if (!chart) throw new Error('No Highcharts chart found - wait for the chart to render');
  const series = chart.series.filter(s => !/^Navigator/.test(s.name));
  const maps = series.map(s => new Map(s.options.data));
  const days = [...new Set(maps.flatMap(m => [...m.keys()]))].sort((a, b) => a - b);
  const esc = v => (/[",]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
  const rows = [
    ['date', ...series.map(s => s.name)].map(esc).join(','),
    ...days.map(t => [new Date(t).toISOString().slice(0, 10), ...maps.map(m => m.get(t) ?? '')].join(',')),
  ];
  const slug = location.pathname.split('/').filter(Boolean).pop();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([rows.join('\n')], { type: 'text/csv' }));
  a.download = `${slug}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  return { file: a.download, days: days.length, series: series.map(s => s.name), last: rows.at(-1) };
})();
