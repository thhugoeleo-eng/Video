# Troca só o miolo do rosto (olhos/nariz/boca/barba) com fusão de bordas (seamlessClone)
# e nitidez igualada à imagem do Canva ampliada. Saída: com_rostos2.png
import cv2, numpy as np
det = cv2.FaceDetectorYN.create('../../ref-zoom/yunet.onnx', '', (320, 320), 0.6)
def faces(a):
    det.setInputSize((a.shape[1], a.shape[0])); _, f = det.detect(a)
    return sorted([r for r in f if r[2] > a.shape[1] * 0.03], key=lambda r: r[0])
o = cv2.imread('../orig/crop.jpg'); g = cv2.imread('gen1_x4.png'); H, W = g.shape[:2]
fo = faces(o); fg = faces(cv2.resize(g, None, fx=0.25, fy=0.25)); assert len(fo) == len(fg) == 4
def detalhe(img, m):   # energia de alta frequência dentro da máscara
    gr = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return np.abs(gr - cv2.GaussianBlur(gr, (0, 0), 2))[m].mean()
out = g.copy()
for a, b in zip(fo, fg):
    po = a[4:14].reshape(5, 2); pg = b[4:14].reshape(5, 2) * 4
    M, _ = cv2.estimateAffinePartial2D(po, pg, method=cv2.LMEDS)
    w = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    # elipse do miolo do rosto, no sistema do rosto (girada como os olhos)
    le, re, no, lm, rm = pg; olho = (le + re) / 2; boca = (lm + rm) / 2
    d = np.linalg.norm(re - le); ang = np.degrees(np.arctan2(re[1] - le[1], re[0] - le[0]))
    em = np.linalg.norm(boca - olho); cen = olho + (boca - olho) * 0.72
    ax = (int(d * 0.95), int(em * 1.5))
    mk = np.zeros((H, W), np.uint8); cv2.ellipse(mk, (int(cen[0]), int(cen[1])), ax, ang, 0, 360, 255, -1)
    # corta acima das sobrancelhas (perpendicular à linha dos olhos)
    up = (olho - boca) / em; YY, XX = np.mgrid[0:H, 0:W]
    proj = (XX - olho[0]) * up[0] + (YY - olho[1]) * up[1]
    mk[proj > em * 0.45] = 0
    m1 = mk > 0
    # nitidez igual à do entorno: desfoca o rosto original até ter o mesmo detalhe da imagem nova
    alvo = detalhe(g, m1); s = 0.0
    while detalhe(w, m1) > alvo * 1.05 and s < 4:
        s += 0.25; w2 = cv2.GaussianBlur(w, (0, 0), s)
        if detalhe(w2, m1) <= alvo * 1.05: w = w2; break
    else:
        if s: w = cv2.GaussianBlur(w, (0, 0), s)
    ys, xs = np.nonzero(m1); c = (int((xs.min() + xs.max()) / 2), int((ys.min() + ys.max()) / 2))
    out = cv2.seamlessClone(w, out, mk, c, cv2.NORMAL_CLONE)
    print('rosto', int(a[0]), 'giro', round(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), 1), 'desfoque', s)
cv2.imwrite('com_rostos2.png', out)
