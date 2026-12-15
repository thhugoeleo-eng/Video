# Monta a foto: calças da 1ª geração (roupas/v1) + camisas e bonés no modelo da referência (roupas/).
import numpy as np, cv2
img = cv2.imread('orig/crop.jpg').astype(np.float32); H, W = img.shape[:2]
def m(f): return cv2.imread('mask/' + f + '.png', cv2.IMREAD_GRAYSCALE) > 128
xs = np.arange(W)[None, :] / W
calca, c1, mid, bone = m('calca'), m('calca_p1'), m('p2'), m('bone')
prot = cv2.dilate((m('rosto') | m('bracos')).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
LOW = {'p1': c1, 'p2': calca & ~c1 & (xs < 0.53), 'p3': calca & ~c1 & (xs >= 0.53) & (xs < 0.665), 'p4': calca & (xs >= 0.665)}
UP = {'p1': m('p1') | (bone & (xs < 0.25)), 'p2': (mid & (xs < 0.53)) | (bone & (xs >= 0.25) & (xs < 0.5)),
      'p3': (mid & (xs >= 0.53) & (xs < 0.745)) | (bone & (xs >= 0.5) & (xs < 0.75)), 'p4': m('p4')}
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
    print('colado', p)
cv2.imwrite('orig/roupas70.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97])
