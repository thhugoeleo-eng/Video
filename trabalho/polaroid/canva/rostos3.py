# Troca de rosto preservando o FORMATO real: 478 pontos (MediaPipe) em cada rosto;
# a cabeça do Canva é deformada (TPS) até o contorno do rosto real; depois o rosto
# original inteiro (do queixo às sobrancelhas) entra com fusão de bordas. Saída: com_rostos3.png
import cv2, numpy as np, mediapipe as mp, os
SUAVE = os.environ.get('SUAVE', '0') == '1'   # 1 = desfoca o rosto até a nitidez do Canva
from scipy.interpolate import RBFInterpolator
from mediapipe.tasks.python import vision, BaseOptions
lmk = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path='/home/user/modelos/face_landmarker.task'), num_faces=1, min_face_detection_confidence=0.2))
det = cv2.FaceDetectorYN.create('../../ref-zoom/yunet.onnx', '', (320, 320), 0.6)
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
BROWS = [70, 63, 105, 66, 107, 336, 296, 334, 293, 300]
def boxes(a):
    det.setInputSize((a.shape[1], a.shape[0])); _, f = det.detect(a)
    return sorted([r[:4] for r in f if r[2] > a.shape[1] * 0.03], key=lambda r: r[0])
def pontos(img, b):
    x, y, w, h = b; cx, cy, s = x + w / 2, y + h / 2, max(w, h) * 1.4
    x0, y0 = int(max(0, cx - s)), int(max(0, cy - s)); x1, y1 = int(min(img.shape[1], cx + s)), int(min(img.shape[0], cy + s))
    c = np.ascontiguousarray(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB))
    r = lmk.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=c))
    assert r.face_landmarks, 'rosto não achado'
    return np.array([[p.x * c.shape[1] + x0, p.y * c.shape[0] + y0] for p in r.face_landmarks[0]], np.float32)
o = cv2.imread('../orig/crop.jpg'); g = cv2.imread('gen1_x4.png'); H, W = g.shape[:2]
bo = boxes(o); bg = [b * 4 for b in boxes(cv2.resize(g, None, fx=0.25, fy=0.25))]
out = g.copy()
for b1, b2 in zip(bo, bg):
    Po, Pg = pontos(o, b1), pontos(out, b2)
    est = [33, 133, 362, 263, 1, 168, 6, 197]                      # cantos dos olhos + dorso do nariz (estáveis)
    M, _ = cv2.estimateAffinePartial2D(Po[est], Pg[est], method=cv2.LMEDS)
    Pa = Po @ M[:, :2].T + M[:, 2]                                   # pontos do rosto real no lugar do rosto do Canva
    # --- deforma a imagem do Canva: contorno do Canva -> contorno real (só em volta da cabeça)
    fw = np.ptp(Pg[:, 0]); cx, cy = Pg[:, 0].mean(), Pg[:, 1].mean(); R = fw * 1.6
    x0, y0, x1, y1 = int(max(0, cx - R)), int(max(0, cy - R)), int(min(W, cx + R)), int(min(H, cy + R))
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    anc = np.stack([cx + R * 0.95 * np.cos(t), cy + R * 0.95 * np.sin(t)], 1)
    idx = OVAL[5:32]                                                # mandíbula/bochechas/queixo (não a testa: fica o boné do Canva)
    src = np.vstack([Pa[idx], anc]); dst = np.vstack([Pg[idx], anc])   # para cada ponto de saída, de onde ler no Canva
    rbf = RBFInterpolator(src, dst - src, kernel='thin_plate_spline', smoothing=1.0)
    yy, xx = np.mgrid[y0:y1:4, x0:x1:4]; q = np.stack([xx.ravel(), yy.ravel()], 1).astype(np.float64)
    d = rbf(q).reshape(yy.shape + (2,)).astype(np.float32)
    d = cv2.resize(d, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
    rr = np.hypot(gx - cx, gy - cy); fade = np.clip((R * 0.95 - rr) / (R * 0.25), 0, 1)[..., None]
    d *= fade
    out[y0:y1, x0:x1] = cv2.remap(out, gx + d[..., 0], gy + d[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    # --- rosto real inteiro (contorno do oval, cortado logo acima das sobrancelhas)
    w = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    mk = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(mk, cv2.convexHull(Pa[OVAL].astype(np.int32)), 255)
    olho = (Pa[33] + Pa[263]) / 2; queixo = Pa[152]; up = (olho - queixo) / np.linalg.norm(olho - queixo)
    corte = (Pa[BROWS] - olho) @ up; lim = corte.max() + np.linalg.norm(olho - queixo) * 0.06
    YY, XX = np.mgrid[0:H, 0:W]; mk[((XX - olho[0]) * up[0] + (YY - olho[1]) * up[1]) > lim] = 0
    mk = cv2.erode(mk, np.ones((7, 7), np.uint8))
    # nitidez igual à imagem nova
    gr = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    det_ = lambda im: np.abs(gr(im) - cv2.GaussianBlur(gr(im), (0, 0), 2))[mk > 0].mean()
    alvo = det_(out); s = 0
    while SUAVE and det_(w) > alvo * 1.05 and s < 3: s += 0.25; w = cv2.GaussianBlur(cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT), (0, 0), s)
    ys, xs = np.nonzero(mk); c = (int((xs.min() + xs.max()) / 2), int((ys.min() + ys.max()) / 2))
    out = cv2.seamlessClone(w, out, mk, c, cv2.NORMAL_CLONE)
    print('rosto', int(b1[0]), 'contorno movido', round(float(np.abs(Pa[idx] - Pg[idx]).mean()), 1), 'px; desfoque', s, flush=True)
cv2.imwrite('com_rostos3.png', out)
lmk.close()
