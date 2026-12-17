const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 2 });
  await p.goto('file://' + __dirname + '/capa.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(600);
  console.log(await p.evaluate(() => { const r = document.getElementById('caixa').getBoundingClientRect(); return [r.top, r.bottom, document.getElementById('grito').scrollWidth]; }));
  await p.screenshot({ path: __dirname + '/../../final/fincape-capa-reels-celio19-2.jpg', type: 'jpeg', quality: 95 }); await b.close();
})();
