const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1123, height: 794 }, deviceScaleFactor: 4 });
  await p.goto('file://' + __dirname + '/couvert_laranja_h.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  await p.pdf({ path: __dirname + '/../../final/fincape-couvert-a4-laranja-horizontal.pdf', format: 'A4', landscape: true, printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  await p.screenshot({ path: __dirname + '/../../final/fincape-couvert-a4-laranja-horizontal.png' }); await b.close();
})();
