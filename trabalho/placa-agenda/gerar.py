#!/usr/bin/env python3
"""Renderiza a placa (placa.html) e aplica em perspectiva sobre a placa do bar na foto.
Uso: python3 gerar.py  -> final/fincape-agenda-placa-feed.png"""
import subprocess, os, sys, numpy as np
DATA = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else ''
EXTRA = next((a.split('=',1)[1] for a in sys.argv if a.startswith('q=')), '')
TPL = next((a.split('=',1)[1] for a in sys.argv if a.startswith('tpl=')), 'placa')
STORY = len(sys.argv) > 2 and sys.argv[2] == 'story'
EXT = 858 if STORY else 0  # altura extra no topo para 9:16
K4 = '4k' in sys.argv  # saída 2160 px de largura
from PIL import Image, ImageFilter, ImageEnhance
D = os.path.dirname(os.path.abspath(__file__))
js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1640,height:880}},deviceScaleFactor:{2 if K4 else 1}}});
await p.goto('http://127.0.0.1:8765/{TPL}.html?d={DATA}{EXTRA}');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.locator('#placa').screenshot({{path:'{D}/placa.png'}});await b.close();}})();"""
srv = subprocess.Popen(['python3', '-m', 'http.server', '8765', '--bind', '127.0.0.1', '--directory', D], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import time; time.sleep(1)
try:
    subprocess.run(['node', '-e', js], check=True, env={**os.environ, 'NODE_PATH': subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip()})
finally:
    srv.terminate()
foto = Image.open(f'{D}/assets/foto.jpg').convert('RGB')
if STORY:
    ceu = foto.crop((0, 0, foto.width, 230)).resize((foto.width, EXT + 230), Image.BICUBIC).filter(ImageFilter.GaussianBlur(18))
    nova = Image.new('RGB', (foto.width, foto.height + EXT)); nova.paste(ceu, (0, 0))
    grad = Image.linear_gradient('L').resize((foto.width, 260))  # transição suave céu -> foto
    nova.paste(foto, (0, EXT)); topo_foto = foto.crop((0, 0, foto.width, 260))
    nova.paste(ceu.crop((0, EXT, foto.width, EXT + 260)), (0, EXT), Image.eval(grad, lambda v: 255 - v))
    foto = nova
K = 2160 / foto.width if K4 else 1.0
if K4: foto = foto.resize((2160, round(foto.height * K)), Image.LANCZOS)
placa = Image.open(f'{D}/placa.png').convert('RGB')
W, H = placa.size
dst = [(216, 50), (1716, 50), (1716, 822), (216, 822)]  # TL TR BR BL na foto (placa grande)
if STORY: dst = [(110, 668), (1822, 668), (1822, 1587), (110, 1587)]
if STORY and DATA in ('hoje', 'cg19', 'amanha', 'hoje19', 'hoje20'): dst = [(110, 330), (1822, 330), (1822, 1249), (110, 1249)]
dst = [(round(x * K), round(y * K)) for x, y in dst]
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
warp = warp.filter(ImageFilter.GaussianBlur(0.8))
warp = ImageEnhance.Color(warp).enhance(0.82)  # cores menos vivas, como a foto
warp = ImageEnhance.Contrast(warp).enhance(0.92)
if TPL == 'placa' and (DATA == 'hoje' or (DATA in ('cg19', 'amanha', 'hoje19', 'hoje20') and STORY)):  # mais vivo e claro, no nível da foto
    warp = ImageEnhance.Color(warp).enhance(1.25)
    warp = ImageEnhance.Contrast(warp).enhance(1.12)
    warp = ImageEnhance.Brightness(warp).enhance(1.1)
sh = Image.new('L', foto.size, 0)
a = np.zeros((foto.size[1], foto.size[0]), np.float32)
ys = np.arange(foto.size[1])[:, None]
a[:] = np.clip((ys - dst[1][1]) / 420.0, 0, 1)  # mais claro em cima, mais escuro embaixo (sombra da cobertura)
shade = (1.04 - 0.24 * a)[..., None]  # céu nublado: mais claro em cima
if TPL == 'placa' and (DATA == 'hoje' or (DATA in ('cg19', 'amanha', 'hoje19', 'hoje20') and STORY)): shade = (1.03 - 0.10 * a)[..., None]
w = np.asarray(warp, np.float32) * shade
w += np.random.default_rng(7).normal(0, 4.0, w.shape)
warp = Image.fromarray(np.clip(w, 0, 255).astype(np.uint8))
out = foto.copy()
# sombra da placa na fachada
from PIL import ImageDraw
sombra = Image.new('L', foto.size, 0); ImageDraw.Draw(sombra).polygon([(x + 18, y + 26) for x, y in dst], fill=150)
sombra = sombra.filter(ImageFilter.GaussianBlur(22))
out = Image.composite(Image.new('RGB', foto.size, (10, 8, 6)), out, sombra)
# espessura da chapa: aba inferior escura vista de baixo
x0, x1, yb = dst[3][0], dst[2][0], dst[3][1]
aba = Image.new('RGB', (x1 - x0, 20)); ImageDraw.Draw(aba)
for i in range(20):
    ImageDraw.Draw(aba).line([(0, i), (x1 - x0, i)], fill=(int(48 - i), int(44 - i), int(40 - i)))
out.paste(aba, (x0, yb - 2))
out.paste(warp, (0, 0), mask)
# pés de metal: cano redondo galvanizado, sem travessa, integrado à luz da foto
PES = [380, 1552]          # centro de cada pé (x na foto)
TOPO, CHAO, R = 818, 1385, 17
if STORY: PES, TOPO, CHAO, R = [330, 1602], 1583, 1385 + EXT, 19
if STORY and DATA in ('hoje', 'cg19', 'amanha', 'hoje19', 'hoje20'): TOPO = 1245
PES = [round(x * K) for x in PES]; TOPO, CHAO, R = round(TOPO * K), round(CHAO * K), round(R * K)
H, W = foto.size[1], foto.size[0]
cor = np.zeros((H, W, 3), np.float32); alfa = np.zeros((H, W), np.float32); somb = np.zeros((H, W), np.float32)
rng = np.random.default_rng(3)
for cx in PES:
    xs = np.arange(cx - R, cx + R + 1); u = (xs - cx) / R                 # -1..1 ao longo do diâmetro
    nz = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    luz = 0.35 + 0.55 * np.clip(-0.45 * u + 0.89 * nz, 0, 1) ** 1.4      # luz difusa vindo da esquerda/céu
    luz += 0.25 * np.exp(-((u + 0.35) ** 2) / 0.012)                     # brilho estreito do metal
    ys = np.arange(TOPO, CHAO); vert = 1 - 0.22 * (ys - TOPO) / (CHAO - TOPO)  # mais escuro embaixo (sombra da cobertura)
    base = np.array([128, 130, 132], np.float32)                          # galvanizado acinzentado
    bloco = base[None, None, :] * luz[None, :, None] * vert[:, None, None]
    # sujeira/ferrugem escorrida em faixas verticais
    manchas = rng.normal(0, 1, (len(ys) // 6 + 1, len(xs)))
    manchas = np.repeat(manchas, 6, axis=0)[:len(ys)]
    bloco *= (1 - 0.06 * np.clip(manchas, -1, 2))[..., None]
    bloco[..., 0] += 6 * np.clip(manchas, 0, 2); bloco[..., 2] -= 4 * np.clip(manchas, 0, 2)
    edge = np.clip((1 - np.abs(u)) * R / 1.2, 0, 1)                      # borda suave (antisserrilhado)
    cor[TOPO:CHAO, xs[0]:xs[-1] + 1] = bloco
    alfa[TOPO:CHAO, xs[0]:xs[-1] + 1] = edge[None, :]
    # sombra da placa sobre o topo do cano e sombra do cano na parede atrás
    cor[TOPO:TOPO + 60, xs[0]:xs[-1] + 1] *= np.linspace(0.55, 1, 60)[:, None, None]
    somb[TOPO:CHAO, cx + R + 4: cx + R + 30] = 0.35
somb = np.asarray(Image.fromarray((somb * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
fm = Image.open(f'{D}/assets/frente-mask.png').convert('L')
if STORY: pad = Image.new('L', (fm.width, fm.height + EXT), 0); pad.paste(fm, (0, EXT)); fm = pad
fm = fm.resize(foto.size, Image.LANCZOS)
frente = np.asarray(fm, np.float32) / 255.0
o = np.asarray(out, np.float32)
o *= (1 - somb * (1 - frente))[..., None]
cimg = Image.fromarray(np.clip(cor, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9))
cor = np.asarray(cimg, np.float32) + np.random.default_rng(5).normal(0, 3.0, cor.shape)
a = np.asarray(Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255 * (1 - frente)
o = o * (1 - a[..., None]) + cor * a[..., None]
out = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
# feed 4:5 (corta um pouco de baixo)
fw, fh = out.size; ch = int(fw * 5 / 4)
LW = 2160 if K4 else 1080
feed = out.crop((0, 0, fw, ch)).resize((LW, LW * 5 // 4), Image.LANCZOS)
os.makedirs(f'{D}/../../final', exist_ok=True)
nome = (f'fincape-placa-{DATA}' if DATA else 'fincape-agenda-placa') + ('-4k' if K4 else '') + ('-fundo' if 'sem' in EXTRA else '') + ('' if TPL == 'placa' else f'-{TPL}')
if STORY:
    out.resize((LW, LW * 16 // 9), Image.LANCZOS).save(f'{D}/../../final/{nome}-story.png')
else:
    feed.save(f'{D}/../../final/{nome}-feed.png')

print('ok')
