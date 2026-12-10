# Recorta da arte (flyer) as peças usadas por cima do vídeo
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
fl, out = sys.argv[1], sys.argv[2]
im = Image.open(fl).convert('RGB')
def chave(box, lo, hi, mins=0, branco=False, nome=''):
    c = np.asarray(im.crop(box)).astype(float)
    v = c.min(-1) if branco else c.max(-1)
    a = np.clip((v-lo)/(hi-lo), 0, 1)
    if mins:
        lab, n = ndi.label(a > 0.3); s = ndi.sum(a > 0.3, lab, range(1, n+1))
        keep = ndi.binary_dilation(np.isin(lab, 1+np.where(s >= mins)[0]), iterations=2)
        a = a*keep
    o = np.dstack([c, a*255]).astype(np.uint8)
    x = Image.fromarray(o, 'RGBA'); x = x.crop(x.getbbox()); x.save(f'{out}/{nome}.png'); print(nome, x.size)
chave((300,1409,780,1492), 120, 200, mins=30, branco=True, nome='ultimo')
chave((185,1522,895,1602), 95, 170, mins=12, nome='nomes')
chave((285,1735,790,1835), 95, 170, mins=12, nome='info')
chave((360,35,670,335), 150, 235, branco=True, nome='adega')
t = Image.open(f'{out}/titulo_full.png'); t.crop(t.getbbox()).save(f'{out}/titulo.png')
