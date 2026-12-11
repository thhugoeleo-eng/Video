#!/usr/bin/env python3
"""Renderiza a placa (placa.html) e aplica em perspectiva sobre a placa do bar na foto.
Uso: python3 gerar.py  -> final/fincape-agenda-placa-feed.png"""
import subprocess, os, numpy as np
from PIL import Image, ImageFilter, ImageEnhance
D = os.path.dirname(os.path.abspath(__file__))
js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1640,height:880}}}});
await p.goto('http://127.0.0.1:8765/placa.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.locator('#placa').screenshot({{path:'{D}/placa.png'}});await b.close();}})();"""
srv = subprocess.Popen(['python3', '-m', 'http.server', '8765', '--bind', '127.0.0.1', '--directory', D], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import time; time.sleep(1)
try:
    subprocess.run(['node', '-e', js], check=True, env={**os.environ, 'NODE_PATH': subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip()})
finally:
    srv.terminate()
foto = Image.open(f'{D}/assets/foto.jpg').convert('RGB')
placa = Image.open(f'{D}/placa.png').convert('RGB')
W, H = placa.size
dst = [(216, 50), (1716, 50), (1716, 822), (216, 822)]  # TL TR BR BL na foto (placa grande)
src = [(0, 0), (W, 0), (W, H), (0, H)]
def coeffs(pa, pb):
    A = []
    for (x, y), (u, v) in zip(pa, pb):
        A += [[x, y, 1, 0, 0, 0, -u*x, -u*y], [0, 0, 0, x, y, 1, -v*x, -v*y]]
    return np.linalg.solve(np.array(A, float), np.array(pb, float).reshape(8)).tolist()
c = coeffs(dst, src)
warp = placa.transform(foto.size, Image.PERSPECTIVE, c, Image.BICUBIC)
mask = Image.new('L', placa.size, 255).transform(foto.size, Image.PERSPECTIVE, c, Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
# integra à luz da foto: leve suavização, sombra do topo e um pouco de ruído
warp = warp.filter(ImageFilter.GaussianBlur(0.7))
warp = ImageEnhance.Contrast(warp).enhance(0.92)
sh = Image.new('L', foto.size, 0)
a = np.zeros((foto.size[1], foto.size[0]), np.float32)
ys = np.arange(foto.size[1])[:, None]
a[:] = np.clip((ys - 286) / 420.0, 0, 1)  # mais claro em cima, mais escuro embaixo (sombra da cobertura)
shade = (1 - 0.18 * a)[..., None]
w = np.asarray(warp, np.float32) * shade
w += np.random.default_rng(7).normal(0, 3.0, w.shape)
warp = Image.fromarray(np.clip(w, 0, 255).astype(np.uint8))
out = foto.copy()
# sombra da placa na fachada + correntes
from PIL import ImageDraw
sombra = Image.new('L', foto.size, 0); ImageDraw.Draw(sombra).polygon([(x + 18, y + 26) for x, y in dst], fill=150)
sombra = sombra.filter(ImageFilter.GaussianBlur(22))
out = Image.composite(Image.new('RGB', foto.size, (10, 8, 6)), out, sombra)
d = ImageDraw.Draw(out)
for (x0, y0) in [(dst[0][0] + 90, dst[0][1] + 12), (dst[1][0] - 90, dst[1][1] + 12)]:
    for k in range(9):
        y = y0 - 14 - k * 16
        d.ellipse([x0 - 6, y - 9, x0 + 6, y + 9], outline=(60, 56, 50), width=4)
out.paste(warp, (0, 0), mask)
# pés de metal (cano quadrado com ferrugem), passando atrás das pessoas
PES = [380, 1552]          # centro de cada pé (x na foto)
TOPO, CHAO, LARG = 812, 1385, 40
pes = np.zeros((foto.size[1], foto.size[0], 4), np.float32)
rng = np.random.default_rng(3)
for cx in PES:
    x0 = cx - LARG // 2
    perfil = np.linspace(0, 1, LARG)
    tom = 70 + 110 * np.exp(-((perfil - 0.35) ** 2) / 0.03) + 25 * perfil  # reflexo do metal
    for i, t in enumerate(tom):
        pes[TOPO:CHAO, x0 + i, :3] = [t * 0.98, t * 0.96, t * 0.93]
    ferr = rng.random((CHAO - TOPO, LARG)) < 0.05
    pes[TOPO:CHAO, x0:x0 + LARG][ferr] = [120, 70, 40, 0]
    pes[TOPO:CHAO, x0:x0 + LARG, 3] = 255
    # chapa de fixação no topo e sapata no chão
    pes[TOPO:TOPO + 22, x0 - 16:x0 + LARG + 16, :3] = 55; pes[TOPO:TOPO + 22, x0 - 16:x0 + LARG + 16, 3] = 255
    pes[CHAO - 16:CHAO, x0 - 22:x0 + LARG + 22, :3] = 45; pes[CHAO - 16:CHAO, x0 - 22:x0 + LARG + 22, 3] = 255
# travessa entre os pés
pes[930:952, PES[0]:PES[1], :3] = np.linspace(150, 90, 22)[:, None, None]; pes[930:952, PES[0]:PES[1], 3] = 255
frente = np.asarray(Image.open(f'{D}/assets/frente-mask.png').convert('L'), np.float32) / 255.0
alfa = pes[..., 3] / 255.0 * (1 - frente)
o = np.asarray(out, np.float32)
o = o * (1 - alfa[..., None]) + pes[..., :3] * alfa[..., None]
out = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
# feed 4:5 (corta um pouco de baixo)
fw, fh = out.size; ch = int(fw * 5 / 4)
feed = out.crop((0, 0, fw, ch)).resize((1080, 1350), Image.LANCZOS)
os.makedirs(f'{D}/../../final', exist_ok=True)
feed.save(f'{D}/../../final/fincape-agenda-placa-feed.png')
out.crop((300, 0, 1800, 950)).save(f'{D}/zoom.png')
print('ok')
