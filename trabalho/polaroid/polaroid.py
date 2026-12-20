# Polaroid anos 70 a partir da foto original (rostos intactos):
# roupas recoloridas com as cores medidas na referência + tom/grão/moldura de Polaroid.
import numpy as np, cv2
from PIL import Image
rng = np.random.default_rng(7)
REF = '/root/.claude/uploads/ff29e2e1-3287-53d4-ac91-d038afd8cfeb/967fabeb-image.jpg'
import os
ROUPAS = os.path.exists('orig/roupas70.jpg')
IN = os.environ.get('ENTRADA') or ('orig/roupas70.jpg' if ROUPAS else 'orig/crop.jpg'); ROUPAS = ROUPAS or bool(os.environ.get('ENTRADA'))
img = cv2.imread(IN).astype(np.float32) / 255
H, W = img.shape[:2]
ref = cv2.imread(REF).astype(np.float32) / 255
# referência -> original (estimado por pontos em comum); original recortado em y=845
M = np.array([[3.94013875, -0.0408581451, -276.135141], [0.0408581451, 3.94013875, 603.237766 - 845]])
Minv = cv2.invertAffineTransform(M)
ref_al = cv2.warpAffine(ref, M, (W, H))          # referência alinhada sobre a foto
def lab(x): return cv2.cvtColor(x, cv2.COLOR_BGR2LAB)
def bgr(x): return cv2.cvtColor(x, cv2.COLOR_LAB2BGR)

# ---- 1. tom geral: transfere média/desvio Lab da referência (só a área da foto)
win = ref[55:1075, 65:1170]
L, R = lab(img), lab(win)
def match(src, refc):   # casa o histograma (curva inteira) de um canal
    sv = np.sort(src.ravel()); rv = np.sort(refc.ravel())
    q = np.interp(src.ravel(), sv, np.linspace(0, 1, sv.size))
    return np.interp(q, np.linspace(0, 1, rv.size), rv).reshape(src.shape)
mo, mr = L.reshape(-1, 3).mean(0), R.reshape(-1, 3).mean(0)
G = L.copy()
G[..., 0] = match(L[..., 0], R[..., 0])                               # contraste/brilho da referência
KA, KB = (1.0, 1.0) if os.environ.get('ENTRADA') else (0.55, 1.15)
G[..., 1] = L[..., 1] * 0.8 + (mr[1] - mo[1] * 0.8) * KA                 # tom quente de filme, sem roxear o azul
G[..., 2] = L[..., 2] * 0.8 + (mr[2] - mo[2] * 0.8) * KB
G[..., 0] = 50 + (G[..., 0] - 50) * 1.06
graded = np.clip(bgr(G.astype(np.float32)), 0, 1)

# ---- 2. roupas: cor medida na mesma região da referência
def m(f): return (cv2.imread('mask/' + f + '.png', cv2.IMREAD_GRAYSCALE) > 128)
pecas = {}   # roupas e bonés já gerados no modelo da referência
if not ROUPAS:
    xs = np.arange(W)[None, :] / W
    up_mid = m('p2')
    calca, c1 = m('calca'), m('calca_p1')
    bone = m('bone')
    pecas = {
        'camisa1': m('p1'),
        'camisa2': up_mid & (xs < 0.53),
        'camisa3': up_mid & (xs >= 0.53) & (xs < 0.745),
        'camisa4': m('p4'),
        'calca1': c1,
        'calca2': calca & ~c1 & (xs < 0.53),
        'calca3': calca & ~c1 & (xs >= 0.53) & (xs < 0.665),
        'bone1': bone & (xs < 0.25), 'bone2': bone & (xs >= 0.25) & (xs < 0.5), 'bone3': bone & (xs >= 0.5) & (xs < 0.75),
    }
GL = lab(graded); RL = lab(ref_al); out = GL.copy()
for nome, mk in pecas.items():
    core = cv2.erode(mk.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    if core.sum() < 500: core = mk
    rv = RL[core]; gv = GL[core]
    tL, ta, tb = np.median(rv, 0); sL = rv[:, 0].std(); gL = np.median(gv[:, 0]); gs = gv[:, 0].std() + 1e-3
    k = float(np.clip(sL / gs, 0.6, 1.15)) if tL > 35 else 0.55   # peças escuras: sem brilho exagerado
    soft = cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 3)[..., None]
    new = GL.copy()
    new[..., 0] = np.clip(tL + (GL[..., 0] - gL) * k, 0, 100)
    new[..., 1] = ta + (GL[..., 1] - np.median(gv[:, 1])) * 0.15
    new[..., 2] = (tb if tL > 35 else tb * 1.35) + (GL[..., 2] - np.median(gv[:, 2])) * 0.15
    out = out * (1 - soft) + new * soft
    print(nome, 'cor ref Lab', np.round([tL, ta, tb], 1), 'ganho textura', round(k, 2))
photo = np.clip(bgr(out.astype(np.float32)), 0, 1)
if os.environ.get('ENTRADA'):
    # ---- 2b. estética de filme antigo: cor da referência canal a canal (Lab inteiro), pretos desbotados,
    # sombras marrons, halo quente nas luzes e menos contraste local
    PL = lab(photo); full = PL.copy()
    for i in range(3): full[..., i] = match(PL[..., i], R[..., i])
    photo = np.clip(bgr(full.astype(np.float32)), 0, 1)
    lum = photo.mean(2, keepdims=True)
    # curva em S: pretos profundos, luzes cremosas
    photo = np.clip(photo, 0, 1); photo = photo * photo * (3 - 2 * photo) * 0.4 + photo * 0.6
    PL = lab(photo)
    PL[..., 1] = np.where(PL[..., 1] < 0, PL[..., 1] * 0.35, PL[..., 1])       # tira o verde (vira oliva/marrom)
    sombra = np.clip((45 - PL[..., 0]) / 45, 0, 1)
    PL[..., 1] += sombra * 4; PL[..., 2] += sombra * 7                          # sombras marrom-escuras
    PL[..., 1:] *= 1.04                                                          # cor mais saturada
    photo = np.clip(bgr(PL), 0, 1)
    photo = photo + (1 - lum) ** 3 * np.array([-0.02, 0.0, 0.03], np.float32)       # sombras quentes
    hl = np.clip(cv2.GaussianBlur(photo, (0, 0), 18) - 0.62, 0, 1)                  # halo nas luzes
    photo = photo + hl * np.array([0.15, 0.55, 0.75], np.float32) * 0.5
    base = cv2.GaussianBlur(photo, (0, 0), 25)
    photo = np.clip(base + (photo - base) * 1.0, 0, 1)
    PL = lab(photo); PL[..., 0] = match(PL[..., 0], R[..., 0]); PL[..., 0] = PL[..., 0] + 3.5; PL[..., 1] = PL[..., 1] - 5.5; PL[..., 2] = PL[..., 2] - 2
    photo = np.clip(bgr(PL), 0, 1)   # contraste da referência de volta; menos magenta, mais dourado                              # menos contraste local

# ---- 3. moldura e envelhecimento (proporções da referência, 2160 de largura)
S = 2160 / 1233; FW, FH = 2160, int(round(1275 * S))
x0, y0, x1, y1 = [int(round(v * S)) for v in (65, 55, 1170, 1075)]
pw, ph = x1 - x0, y1 - y0
sc = max(pw / W, ph / H)
ph_img = cv2.resize(photo, (int(W * sc + 1), int(H * sc + 1)), interpolation=cv2.INTER_AREA)
oy = (ph_img.shape[0] - ph) // 2; ox = (ph_img.shape[1] - pw) // 2
p = ph_img[oy:oy + ph, ox:ox + pw].copy()
p = cv2.GaussianBlur(p, (0, 0), 1.4 if os.environ.get('ENTRADA') else 0.9)
if os.environ.get('ENTRADA'):   # rostos mais nítidos: desfaz a maciez do filme só no rosto (máscara suave)
    _d = cv2.FaceDetectorYN.create('../ref-zoom/yunet.onnx', '', (pw, ph), 0.6); _, _f = _d.detect(np.clip(p * 255, 0, 255).astype(np.uint8))
    fm = np.zeros((ph, pw), np.float32)
    for fx, fy, fw, fh in ([r[:4] for r in _f] if _f is not None else []):
        cv2.ellipse(fm, (int(fx + fw / 2), int(fy + fh * 0.55)), (int(fw * 0.62), int(fh * 0.72)), 0, 0, 360, 1.0, -1)
    fm = cv2.GaussianBlur(fm, (0, 0), 12)[..., None]
    nit = p + (p - cv2.GaussianBlur(p, (0, 0), 1.6)) * 1.3
    p = p * (1 - fm) + np.clip(nit, 0, 1) * fm
    print('rostos realçados:', 0 if _f is None else len(_f))                                    # maciez de filme
yy, xx = np.mgrid[0:ph, 0:pw]; r = np.hypot((xx - pw / 2) / (pw / 2), (yy - ph / 2) / (ph / 2))
p *= (1 - (0.3 if os.environ.get('ENTRADA') else 0.22) * np.clip(r - 0.5, 0, 1) ** 1.5)[..., None]             # vinheta
grain = cv2.GaussianBlur(rng.normal(0, 1, (ph, pw)).astype(np.float32), (0, 0), 1.1)
p += grain[..., None] * (0.0 if os.environ.get('ENTRADA') else 0.035)
if os.environ.get('ENTRADA'):   # grão grosso e irregular, mais forte nos escuros/médios
    lumi = p.mean(2, keepdims=True)
    gr = (cv2.GaussianBlur(rng.normal(0, 1, (ph, pw)).astype(np.float32), (0, 0), 1.0) * 1.6
          + cv2.GaussianBlur(rng.normal(0, 1, (ph, pw)).astype(np.float32), (0, 0), 2.2) * 2.2)
    p += gr[..., None] * (0.022 + 0.05 * (1 - lumi)) * (1 - 0.45 * fm)
    pd = np.zeros((ph, pw), np.float32); pe = np.zeros((ph, pw), np.float32)
    for _ in range(1400):                                                      # poeira/pontinhos da emulsão
        cx, cy = int(rng.integers(0, pw)), int(rng.integers(0, ph))
        cv2.circle(pd if rng.random() < 0.85 else pe, (cx, cy), int(rng.choice([0, 0, 1])), float(rng.uniform(0.3, 0.7)), -1, cv2.LINE_AA)
    p = p * (1 - pd[..., None]) + np.array([0.80, 0.86, 0.9], np.float32) * pd[..., None]; p *= (1 - 0.6 * pe[..., None])
if os.environ.get('ENTRADA'):   # grão de cor (filme), não só de luz
    p += cv2.GaussianBlur(rng.normal(0, 1, (ph, pw, 3)).astype(np.float32), (0, 0), 1.3) * 0.018
# poeira e riscos claros
for _ in range(120):
    cx, cy, rr = rng.integers(0, pw), rng.integers(0, ph), rng.uniform(0.6, 1.8)
    cv2.circle(p, (int(cx), int(cy)), int(rr), (0.92, 0.94, 0.95), -1, cv2.LINE_AA) if rng.random() < .8 else \
        cv2.circle(p, (int(cx), int(cy)), int(rr), (0.08, 0.07, 0.06), -1, cv2.LINE_AA)
for _ in range(14):
    xa = int(rng.integers(0, pw)); ya = int(rng.integers(0, ph)); ln = int(rng.integers(80, 420))
    pts = np.array([[xa + int(rng.normal(0, 3)) * i // 4, ya + i * ln // 4] for i in range(5)], np.int32)
    ov = p.copy(); cv2.polylines(ov, [pts], False, (0.95, 0.95, 0.93), 1, cv2.LINE_AA); p = p * 0.55 + ov * 0.45
# papel da Polaroid
paper = np.ones((FH, FW, 3), np.float32) * np.array([0.875, 0.915, 0.93], np.float32)   # BGR creme claro
tex = cv2.GaussianBlur(rng.normal(0, 1, (FH, FW)).astype(np.float32), (0, 0), 2.5)
blot = cv2.GaussianBlur(rng.normal(0, 1, (FH // 16, FW // 16)).astype(np.float32), (0, 0), 3)
blot = cv2.resize(blot, (FW, FH))
paper += tex[..., None] * 0.012 + blot[..., None] * np.array([0.02, 0.02, 0.015], np.float32) * 4
Y, X = np.mgrid[0:FH, 0:FW]; e = np.minimum.reduce([X, Y, FW - 1 - X, FH - 1 - Y]).astype(np.float32)
if os.environ.get('ENTRADA'):
    paper = paper * 0 + np.array([0.90, 0.95, 0.965], np.float32) + tex[..., None] * 0.012 + blot[..., None] * np.array([0.03, 0.02, 0.01], np.float32) * 2
    ed = np.clip(1 - e / 70, 0, 1)[..., None] ** 1.5
    paper = paper - ed * np.array([0.22, 0.12, 0.05], np.float32)                 # bordas amareladas/gastas
    for _ in range(60):                                                          # arranhões no papel
        xa, ya = int(rng.integers(0, FW)), int(rng.integers(0, FH)); ang = rng.uniform(0, np.pi); ln = rng.uniform(10, 60)
        cv2.line(paper, (xa, ya), (int(xa + ln * np.cos(ang)), int(ya + ln * np.sin(ang))), (0.8, 0.84, 0.86), 1, cv2.LINE_AA)
else:
    paper *= (0.9 + 0.1 * np.clip(e / 90, 0, 1))[..., None]                # bordas mais gastas
paper[y0:y1, x0:x1] = np.clip(p, 0, 1)
inner = np.zeros((FH, FW), np.float32); inner[y0:y1, x0:x1] = 1
sh = cv2.GaussianBlur(1 - inner, (0, 0), 4) * inner                      # leve sombra na borda da foto
paper *= (1 - 0.35 * sh)[..., None]
if os.environ.get('ENTRADA'):
    from envelhecer import envelhecer
    _d = cv2.FaceDetectorYN.create('../ref-zoom/yunet.onnx', '', (FW, FH), 0.6); _, _f = _d.detect(np.clip(paper * 255, 0, 255).astype(np.uint8))
    paper = envelhecer(paper.astype(np.float32), (x0, y0, x1, y1), rostos=[r[:4] for r in (_f if _f is not None else [])])
cv2.imwrite('../../final/fincape-celio-polaroid-4k.jpg', np.clip(paper * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96])
print('ok', FW, FH)
