# Gera orig/guia_ref.jpg: a referência alinhada sobre a foto, com o tom sépia desfeito
import numpy as np, cv2
REF = '/root/.claude/uploads/ff29e2e1-3287-53d4-ac91-d038afd8cfeb/967fabeb-image.jpg'
img = cv2.imread('orig/crop.jpg').astype(np.float32) / 255; H, W = img.shape[:2]
ref = cv2.imread(REF).astype(np.float32) / 255
M = np.array([[3.94013875, -0.0408581451, -276.135141], [0.0408581451, 3.94013875, 603.237766 - 845]])
al = cv2.warpAffine(ref, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB); R = cv2.cvtColor(al, cv2.COLOR_BGR2LAB)
def match(src, refc):
    sv = np.sort(src.ravel()); rv = np.sort(refc.ravel()[::7])
    q = np.interp(src.ravel(), sv, np.linspace(0, 1, sv.size))
    return np.interp(q, np.linspace(0, 1, rv.size), rv).reshape(src.shape)
out = R.copy()
for i in range(3):   # devolve a distribuição de cor da foto real (desfaz o sépia)
    out[..., i] = match(R[..., i], L[..., i])
g = np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_LAB2BGR), 0, 1)
cv2.imwrite('orig/guia_ref.jpg', (g * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
small = np.hstack([cv2.resize(img, (642, 603)), cv2.resize(g, (642, 603))])
cv2.imwrite('/tmp/claude-0/-home-user-Video/ff29e2e1-3287-53d4-ac91-d038afd8cfeb/scratchpad/guia.jpg', (small * 255).astype(np.uint8))
