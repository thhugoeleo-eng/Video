const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 4 });
  await p.goto('file://' + __dirname + '/couvert_laranja.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  await p.pdf({ path: __dirname + '/../../final/fincape-couvert-a4-laranja.pdf', format: 'A4', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  await p.screenshot({ path: __dirname + '/../../final/fincape-couvert-a4-laranja.png' }); await b.close();
})();
