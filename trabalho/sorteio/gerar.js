// Gera o post do sorteio em 4K (2160x2700): node gerar.js
const { chromium } = require('playwright'); const path = require('path'), http = require('http'), fs = require('fs');
(async () => {
  const tipos = { '.html': 'text/html', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2' };
  const srv = http.createServer((q, r) => { const f = path.join(__dirname, decodeURIComponent(q.url.split('?')[0]));
    fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': tipos[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1');
  await new Promise(r => srv.once('listening', r));
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 2 });
  await p.goto(`http://127.0.0.1:${srv.address().port}/post.html`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  await p.locator('#post').screenshot({ path: path.resolve(__dirname, '../../final/fincape-sorteio-campari-4k-feed.png') });
  await b.close(); srv.close(); console.log('ok');
})();
