const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2160, height: 2160 } });
  await p.goto('file://' + __dirname + '/perfil.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
  console.log(await p.evaluate(() => [...document.querySelectorAll('#t')].map(e=>e.getBoundingClientRect().width)));
  await p.screenshot({ path: __dirname + '/../../final/fincape-perfil-nomes.png' }); await b.close();
})();
