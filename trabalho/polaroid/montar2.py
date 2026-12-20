import os
# Monta a foto: calças da 1ª geração (roupas/v1) + camisas e bonés no modelo da referência (roupas/).
import numpy as np, cv2
img = cv2.imread('orig/crop.jpg').astype(np.float32); H, W = img.shape[:2]
def m(f): return cv2.imread('mask/' + f + '.png', cv2.IMREAD_GRAYSCALE) > 128
xs = np.arange(W)[None, :] / W
calca, c1, mid, bone = m('calca'), m('calca_p1'), m('p2'), m('bone')
m_rosto_perto = cv2.dilate(m('rosto').astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
prot = cv2.dilate((m('rosto') | m('bracos')).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
LOW = {'p1': c1, 'p2': calca & ~c1 & (xs < 0.53), 'p3': calca & ~c1 & (xs >= 0.53) & (xs < 0.665), 'p4': calca & (xs >= 0.665)}
UP = {'p1': m('p1'), 'p2': mid & (xs < 0.53), 'p3': mid & (xs >= 0.53) & (xs < 0.745), 'p4': m('p4')}
HAT = {'p1': bone & (xs < 0.25), 'p2': bone & (xs >= 0.25) & (xs < 0.5), 'p3': bone & (xs >= 0.5) & (xs < 0.75)}
def limpa(mk):
    mk = cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))
    n, lab_, st, _ = cv2.connectedComponentsWithStats(mk)
    if n <= 1: return mk.astype(bool)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.05 * st[1:, cv2.CC_STAT_AREA].max()]
    mk = np.isin(lab_, keep).astype(np.uint8)
    mk = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))
    cnts, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    mk = cv2.drawContours(np.zeros_like(mk), cnts, -1, 1, -1)
    return (cv2.dilate(mk, np.ones((21, 21), np.uint8)) > 0) & ~prot
def cola(pasta, nome, mk):
    x0, y0, x1, y1 = np.load(f'{pasta}/{nome}_box.npy')
    gen = cv2.resize(cv2.imread(f'{pasta}/{nome}.png').astype(np.float32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_LANCZOS4)
    soft = cv2.GaussianBlur(mk[y0:y1, x0:x1].astype(np.float32), (0, 0), 4)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - soft) + gen * soft
for p in ['p1', 'p2', 'p3', 'p4']:
    cola('roupas/v1', p, limpa(LOW[p]))
    cola('roupas', p, limpa(UP[p]))
    if p in HAT: cola('roupas', p, limpa(HAT[p]))
    print('colado', p)
# faixa fina entre pescoço protegido e camisa nova (sobra da gola da camiseta): preenche com o entorno
orig_v = cv2.imread('orig/crop.jpg').max(2)
camisas = (m('p1') | m('p2') | m('p4')).astype(np.uint8)
perto = cv2.distanceTransform(1 - camisas, cv2.DIST_L2, 5) <= 22   # só 22 px colados na camisa
faixa = prot & perto & m_rosto_perto & (orig_v < 95)          # gola escura da camiseta original encostada no pescoço
faixa = cv2.dilate(faixa.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
faixa[:, 2300:3100] = False   # P3: barba encosta na gola, não mexer
print('faixa da gola:', int(faixa.sum()), 'px')
u8 = np.clip(img, 0, 255).astype(np.uint8)
img = cv2.inpaint(u8, faixa.astype(np.uint8), 9, cv2.INPAINT_TELEA).astype(np.float32)
if os.path.exists('roupas/gola_p1.png'):   # pescoço/gola em V do P1 refeitos (gola.py)
    gx0, gy0, gx1, gy1 = np.load('roupas/gola_p1_box.npy'); gm = np.load('roupas/gola_p1_mask.npy')
    a = np.minimum(cv2.GaussianBlur(gm.astype(np.float32), (0, 0), 6), cv2.dilate(gm.astype(np.uint8), np.ones((9, 9), np.uint8)))[gy0:gy1, gx0:gx1, None]
    img[gy0:gy1, gx0:gx1] = img[gy0:gy1, gx0:gx1] * (1 - a) + cv2.imread('roupas/gola_p1.png').astype(np.float32) * a
cv2.imwrite('orig/roupas70.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97])

# conferência: rostos (máscara de rosto encolhida) iguais à foto original?
o = cv2.imread('orig/crop.jpg').astype(np.float32); r = cv2.imread('orig/roupas70.jpg').astype(np.float32)
core = cv2.erode(m('rosto').astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
n, lab_, st, _ = cv2.connectedComponentsWithStats(core.astype(np.uint8))
for i in range(1, n):
    if st[i, 4] < 20000: continue
    d = np.abs(o[lab_ == i] - r[lab_ == i]).mean(1)
    print(f'rosto x={st[i,0]}: diferença média {d.mean():.2f}, pixels alterados (>12) {(d > 12).mean()*100:.2f}%')
