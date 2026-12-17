const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2160, height: 1180 } });
  await p.goto('file://' + __dirname + '/logo_branco.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
  const w = await p.evaluate(() => document.getElementById('nomes').scrollWidth); console.log('largura nomes', w);
  await p.screenshot({ path: __dirname + '/../../final/fincape-logo-nomes-branco.png', omitBackground: true }); await b.close();
})();
