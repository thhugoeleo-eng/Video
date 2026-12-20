const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 794, height: 1121 }, deviceScaleFactor: 4 });
  await p.goto('file://' + __dirname + '/adesivo.html'); await p.waitForTimeout(500);
  await p.pdf({ path: __dirname + '/../../final/fincape-adesivo-caixa-a4.pdf', format: 'A4', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  await p.screenshot({ path: __dirname + '/../../final/fincape-adesivo-caixa-a4.png' }); await b.close();
})();
