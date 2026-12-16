# Desgaste de foto de álbum antigo sobre a Polaroid pronta (BGR float 0..1):
# borda do papel irregular/descascada, cantos gastos, rachaduras brancas ramificadas, manchas.
import cv2, numpy as np
def ruido(rng, h, w, s):
    n = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), s); return n / (n.std() + 1e-6)
def rachadura(rng, img_l, img_d, x, y, ang, comp, larg):
    pts = [(x, y)]; L = 0
    while L < comp:
        ang += rng.normal(0, 0.35); st = rng.uniform(3, 8)
        x, y = x + st * np.cos(ang), y + st * np.sin(ang); pts.append((x, y)); L += st
        if rng.random() < 0.04 and comp - L > 40:   # ramificação
            rachadura(rng, img_l, img_d, x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.2), (comp - L) * rng.uniform(0.2, 0.5), max(1, larg - 1))
    p = np.array(pts, np.int32)
    cv2.polylines(img_d, [p + 1], False, 1.0, larg, cv2.LINE_AA)
    cv2.polylines(img_l, [p], False, 1.0, larg, cv2.LINE_AA)
def amassar(card, rng, rostos, papel):
    # relevo de papel amassado: soma de 'dobras' (|distância à reta|) + ondulação; sombreado com luz do canto superior esquerdo
    FH, FW = card.shape[:2]; Y, X = np.mgrid[0:FH, 0:FW].astype(np.float32); Hm = np.zeros((FH, FW), np.float32); dobras = []
    for i in range(14):
        ang = rng.uniform(0, np.pi); nx, ny = np.cos(ang), np.sin(ang)
        px, py = rng.uniform(0.1, 0.9) * FW, rng.uniform(0.1, 0.9) * FH
        d = (X - px) * nx + (Y - py) * ny
        a = rng.uniform(4, 14) * (1 if i < 6 else 0.5) * rng.choice([-1, 1])
        Hm += a * np.abs(d) / FW * 40 * np.exp(-np.abs(d) / (FW * 0.35))
        dobras.append((px, py, nx, ny, abs(a)))
    Hm += ruido(rng, FH, FW, 60) * 3 + ruido(rng, FH, FW, 12) * 0.4
    # canto inferior direito levemente dobrado
    cd = ((FW - X) + (FH - Y)) / np.sqrt(2); Hm += np.clip(170 - cd, 0, None) * 0.25
    gy, gx = np.gradient(cv2.GaussianBlur(Hm, (0, 0), 1.5))
    sh = -(gx * 0.7 + gy * 0.7)
    sh = np.clip(sh / (np.abs(sh).std() * 3 + 1e-6), -1, 1)
    card = card * (1 + 0.075 * sh[..., None] * np.array([1.25, 1.0, 0.8], np.float32))
    # rachadura da emulsão ao longo das dobras mais fortes (linha clara quebrada)
    L = np.zeros((FH, FW), np.float32)
    for px, py, nx, ny, a in sorted(dobras, key=lambda t: -t[4])[:5]:
        tx, ty = -ny, nx; t0 = rng.uniform(-FW, 0)
        t = t0
        while t < FW * 1.2:
            seg = rng.uniform(40, 220); gap = rng.uniform(30, 260)
            pts = []
            for k in np.linspace(0, seg, max(2, int(seg / 6))):
                j = rng.normal(0, 1.2)
                pts.append((px + (t + k) * tx + j * nx, py + (t + k) * ty + j * ny))
            cv2.polylines(L, [np.array(pts, np.int32)], False, float(rng.uniform(0.5, 1)), int(rng.choice([1, 1, 2])), cv2.LINE_AA)
            t += seg + gap
    Y2, X2 = Y, X
    for fx, fy, fw, fh in rostos:
        cx, cy = fx + fw / 2, fy + fh / 2; L[((X2 - cx) / (fw * 0.9)) ** 2 + ((Y2 - cy) / (fh * 0.9)) ** 2 < 1] = 0
    k = np.where(papel, 0.3, 0.75)[..., None]
    card = card * (1 - L[..., None] * k) + np.array([0.78, 0.88, 0.94], np.float32) * L[..., None] * k
    return card
def envelhecer(card, win, seed=7, rostos=()):
    rng = np.random.default_rng(seed); FH, FW = card.shape[:2]; x0, y0, x1, y1 = win
    papel = np.zeros((FH, FW), bool); papel[:] = True; papel[y0:y1, x0:x1] = False
    # papel: branco quente com fibra
    base = np.array([0.895, 0.922, 0.946], np.float32)
    fib = ruido(rng, FH, FW, 0.7) * 0.009 + ruido(rng, FH, FW, 2) * 0.004
    card[papel] = (base + fib[..., None])[papel]
    # manchas amareladas suaves perto das bordas e em volta da janela da foto
    Y, X = np.mgrid[0:FH, 0:FW]; e = np.minimum.reduce([X, Y, FW - 1 - X, FH - 1 - Y]).astype(np.float32)
    dj = cv2.distanceTransform(papel.astype(np.uint8), cv2.DIST_L2, 5)
    mancha = np.clip(ruido(rng, FH, FW, 20) * 0.5 + 0.5, 0, 1) * (np.exp(-e / 30) + 0.4 * np.exp(-dj / 6))
    card -= (mancha[..., None] * np.array([0.12, 0.05, 0.0], np.float32)) * papel[..., None]
    # borda descascada: faixa irregular amarelada/encardida e contorno escuro fino
    t = 5 + 1.0 * ruido(rng, FH, FW, 15) + 4 * np.clip(ruido(rng, FH, FW, 30), 0, None) + 6 * np.clip(ruido(rng, FH, FW, 10) - 1.8, 0, None)
    desc = (e < t) & papel
    card[desc] = card[desc] * 0.86 + np.array([0.60, 0.76, 0.86], np.float32) * 0.14 - 0.04 * np.abs(ruido(rng, FH, FW, 1.5))[desc][:, None]
    card[e < 2.2] *= 0.78
    # cantos arredondados e gastos (fora do card = fundo claro)
    r = 30; fora = np.zeros((FH, FW), bool)
    for cx, cy in [(r, r), (FW - 1 - r, r), (r, FH - 1 - r), (FW - 1 - r, FH - 1 - r)]:
        q = ((X - cx) * np.sign(X - cx) > 0) & ((Y - cy) * np.sign(Y - cy) > 0) if False else None
    cxs = np.clip(X, r, FW - 1 - r); cys = np.clip(Y, r, FH - 1 - r)
    dc = np.hypot(X - cxs, Y - cys) + 2 * ruido(rng, FH, FW, 8)
    fora = dc > r
    aro = (dc > r - 2.5) & ~fora
    card[aro] *= 0.8
    card[fora] = np.array([0.945, 0.952, 0.955], np.float32)
    card = amassar(card, rng, rostos, papel)
    # contorno escuro levemente irregular da janela da foto
    jan = np.zeros((FH, FW), np.uint8); jan[y0:y1, x0:x1] = 1
    borda_j = cv2.morphologyEx(jan, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    card[borda_j] *= 0.75
    # rachaduras brancas ramificadas, mais nas laterais e cantos (atravessam foto e papel)
    L = np.zeros((FH, FW), np.float32); D = np.zeros((FH, FW), np.float32)
    for _ in range(9):
        lado = rng.integers(4)
        if lado == 0: x, y, a = rng.uniform(0, FW * 0.12), rng.uniform(0, FH), rng.uniform(-0.8, 0.8)
        elif lado == 1: x, y, a = rng.uniform(FW * 0.88, FW), rng.uniform(0, FH), np.pi + rng.uniform(-0.8, 0.8)
        elif lado == 2: x, y, a = rng.uniform(0, FW), rng.uniform(0, FH * 0.08), np.pi / 2 + rng.uniform(-0.8, 0.8)
        else: x, y, a = rng.uniform(0, FW), rng.uniform(FH * 0.5, FH * 0.55), -np.pi / 2 + rng.uniform(-0.8, 0.8)
        rachadura(rng, L, D, x, y, a, rng.uniform(80, 300), int(rng.choice([1, 1, 2])))
    for _ in range(45):   # craquelado fino perto das bordas da foto
        side = rng.integers(4)
        x = rng.uniform(x0, x0 + 80) if side == 0 else rng.uniform(x1 - 80, x1) if side == 1 else rng.uniform(x0, x1)
        y = rng.uniform(y0, y1) if side < 2 else (rng.uniform(y0, y0 + 60) if side == 2 else rng.uniform(y1 - 60, y1))
        rachadura(rng, L, D, x, y, rng.uniform(0, 2 * np.pi), rng.uniform(15, 60), 1)
    for fx, fy, fw, fh in rostos:   # rachadura nunca passa no rosto
        cx, cy = fx + fw / 2, fy + fh / 2; m = ((X - cx) / (fw * 0.9)) ** 2 + ((Y - cy) / (fh * 0.9)) ** 2 < 1
        L[m] = 0; D[m] = 0
    foto = (~papel)[..., None]
    k_l = np.where(foto, 0.55, 0.25); k_d = np.where(foto, 0.25, 0.08)
    card = card * (1 - D[..., None] * k_d * 0.6)
    card = card * (1 - L[..., None] * k_l) + np.array([0.86, 0.92, 0.95], np.float32) * L[..., None] * k_l
    # desgaste da emulsão: esbranquiçado nas bordas da foto
    dfoto = cv2.distanceTransform(jan, cv2.DIST_L2, 5)
    gasto = np.clip(ruido(rng, FH, FW, 8) - 1.6, 0, 1) * np.exp(-dfoto / 25) * (jan > 0)
    card = card * (1 - gasto[..., None] * 0.3) + np.array([0.80, 0.88, 0.93], np.float32) * gasto[..., None] * 0.3
    return np.clip(card, 0, 1)
