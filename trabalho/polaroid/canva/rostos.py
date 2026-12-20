# Encaixa os rostos originais (orig/crop.jpg, 4284 px) sobre a imagem do Canva ampliada (gen1_x4.png).
import cv2, numpy as np
det = cv2.FaceDetectorYN.create('../../ref-zoom/yunet.onnx', '', (320, 320), 0.6)
def faces(a):
    det.setInputSize((a.shape[1], a.shape[0])); _, f = det.detect(a)
    f = [r for r in f if r[2] > a.shape[1] * 0.03]; return sorted(f, key=lambda r: r[0])
o = cv2.imread('../orig/crop.jpg'); g = cv2.imread('gen1_x4.png')
rosto = cv2.imread('../mask/rosto.png', 0) > 127
fo = faces(o); fg = faces(cv2.resize(g, None, fx=0.25, fy=0.25))
assert len(fo) == len(fg) == 4, (len(fo), len(fg))
out = g.astype(np.float32); H, W = g.shape[:2]; yy = np.arange(H)[:, None]
for a, b in zip(fo, fg):
    po = a[4:14].reshape(5, 2); pg = b[4:14].reshape(5, 2) * 4
    M, _ = cv2.estimateAffinePartial2D(po, pg, method=cv2.LMEDS)
    w = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    # máscara: pele/barba/cabelo do rosto original, só desta pessoa, da testa (abaixo da aba do boné) até o queixo
    x, y, fw, fh = a[:4]; so = np.zeros_like(rosto); so[int(y - fh * .3):int(y + fh * 1.12), int(x - fw * .2):int(x + fw * 1.2)] = 1
    mk = cv2.warpAffine((rosto & so).astype(np.uint8) * 255, M, (W, H)) > 127
    gx, gy, gw, gh = b[:4] * 4; eye = (pg[0, 1] + pg[1, 1]) / 2
    mk &= (yy > eye - gh * 0.30)
    mk = cv2.erode(mk.astype(np.uint8), np.ones((9, 9), np.uint8))
    al = cv2.GaussianBlur(mk.astype(np.float32), (0, 0), gw * 0.04)[..., None]
    # acerto leve de cor (média Lab) para o rosto combinar com a luz da imagem nova
    m1 = mk > 0
    lw = cv2.cvtColor(w, cv2.COLOR_BGR2LAB).astype(np.float32); lg = cv2.cvtColor(g, cv2.COLOR_BGR2LAB).astype(np.float32)
    lw[m1] += 0  # rosto original sem alteração de forma; cor ajustada só pela média
    d = (lg[m1].mean(0) - lw[m1].mean(0)) * 0.5
    w2 = cv2.cvtColor(np.clip(lw + d, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    out = out * (1 - al) + w2 * al
    print('rosto', int(x), 'escala', round(float(np.hypot(*M[:, 0])), 3), 'giro', round(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), 1), 'cor', np.round(d, 1))
cv2.imwrite('com_rostos.png', np.clip(out, 0, 255).astype(np.uint8))
