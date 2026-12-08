const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + __dirname + '/overlay.html'); await p.evaluate(() => document.fonts.ready);
  for (const l of ['logo', 'faixa']) {
    await p.evaluate(c => document.body.className = c, l); await p.waitForTimeout(200);
    await p.screenshot({ path: __dirname + '/assets/ov_' + l + '.png', omitBackground: true });
  }
  await b.close();
})();
