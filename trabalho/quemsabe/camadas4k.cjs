// Renderiza as camadas fixas (faixa e logo) em 2160x3840 a partir de compositions/artes.html
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  let t = fs.readFileSync(__dirname + '/compositions/artes.html', 'utf8');
  t = t.replace(/<\/?template>/g, '').replace(/<script>[\s\S]*<\/script>/, '');
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;background:transparent;overflow:hidden}#info,#adg-s{opacity:1!important}body.faixa #adg-s,body.logo #info,body.logo #base{display:none}</style></head><body>${t}</body></html>`;
  fs.writeFileSync(__dirname + '/_camadas.html', html);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 2 });
  await p.goto('file://' + __dirname + '/_camadas.html'); await p.evaluate(() => document.fonts.ready);
  for (const l of ['faixa', 'logo']) {
    await p.evaluate(c => document.body.className = c, l); await p.waitForTimeout(300);
    await p.screenshot({ path: __dirname + '/assets/ov4k_' + l + '.png', omitBackground: true });
  }
  await b.close(); fs.unlinkSync(__dirname + '/_camadas.html');
})();
