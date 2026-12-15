# Cola as roupas geradas (roupas/pX.png) de volta na foto 4K, só dentro da máscara.
import os
import numpy as np, cv2, importlib.util
img = cv2.imread('orig/crop.jpg').astype(np.float32); H, W = img.shape[:2]
src = open('roupas.py').read(); src = src[:src.index("NEG =")]
g = {}; exec(src.replace("import sys, os, time, numpy as np, cv2, torch", "import sys, os, time, numpy as np, cv2").replace("from diffusers import AutoPipelineForInpainting", "").replace("torch.set_num_threads(os.cpu_count())", ""), g)
for nome, (mk, _) in g['P'].items():
    if not os.path.exists(f'roupas/{nome}.png'): print('falta', nome); continue
    mk = cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))   # tira farelos
    n, lab_, st, _ = cv2.connectedComponentsWithStats(mk)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.05 * st[1:, cv2.CC_STAT_AREA].max()]
    mk = np.isin(lab_, keep).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))
    mk = cv2.morphologyEx(mk.astype(np.uint8), cv2.MORPH_CLOSE, k)          # fecha furos da máscara
    cnts, _ = cv2.findContours(mk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    mk = cv2.drawContours(np.zeros_like(mk), cnts, -1, 1, -1)                 # preenche buracos internos
    mk = (cv2.dilate(mk, np.ones((21, 21), np.uint8)) > 0) & ~g['prot']
    x0, y0, x1, y1 = np.load(f'roupas/{nome}_box.npy')
    gen = cv2.imread(f'roupas/{nome}.png').astype(np.float32)
    gen = cv2.resize(gen, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LANCZOS4)
    soft = cv2.GaussianBlur(mk[y0:y1, x0:x1].astype(np.float32), (0, 0), 4)[..., None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - soft) + gen * soft
    print('colado', nome)
cv2.imwrite('orig/roupas70.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97])
