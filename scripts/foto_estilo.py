#!/usr/bin/env python3
"""Copia o estilo (cor, tons, textura, nitidez, desfoque, vinheta, grão) de fotos
de referência e aplica em qualquer foto.

Comandos:
  analisar  REF [REF ...] --nome NOME
      Mede tudo nas referências e salva em estilo/fotos/NOME/:
        preset.json   - o "ajuste" (reutilizável em qualquer foto)
        relatorio.md  - explicação em português de cada característica
        paleta.png    - cores dominantes
  aplicar   FOTO --preset estilo/fotos/NOME/preset.json [-o SAIDA]
      Aplica o ajuste na foto, adaptando-se a ela (não é um filtro fixo:
      mede a foto e corrige a diferença para a referência).
      Opções: --forca 0-1.5, --olhos "x,y;x,y", --recorte x,y,l,a,
              --sem-mascara, --lut arquivo.cube, --comparar arquivo.jpg
  copiar    FOTO --refs REF [REF ...] --nome NOME [-o SAIDA]
      Faz os dois passos de uma vez.

Precisa de: numpy, pillow, opencv-python-headless e (para separar objeto e fundo)
rembg[cpu]. Sem rembg, usa a imagem inteira como uma região só.
"""
import argparse, json, os, sys, datetime
import numpy as np
import cv2
from PIL import Image, ImageOps

ANALISE_LADO = 1000          # escala para medir cor/tons
OBJETO_LADO = 600            # textura/nitidez medidas com o objeto principal neste tamanho
BANDAS = [("detalhe_fino", 0.0, 1.5), ("textura", 1.5, 6.0), ("claridade", 6.0, 25.0)]
ZONAS = {"sombras": 15.0, "medios": 50.0, "luzes": 85.0}

# ---------------------------------------------------------------- utilitários

try:  # fotos HEIC/HEIF do iPhone
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

def carregar(caminho):
    im = ImageOps.exif_transpose(Image.open(caminho))
    icc = im.info.get("icc_profile")
    if icc:  # iPhone grava em Display P3: converte para sRGB para as cores saírem certas
        from PIL import ImageCms
        import io
        try:
            im = ImageCms.profileToProfile(im.convert("RGB"), ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                           ImageCms.createProfile("sRGB"), outputMode="RGB")
        except Exception:
            pass
    return np.asarray(im.convert("RGB")).astype(np.float32) / 255.0

def salvar(rgb, caminho, qualidade=95):
    os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
    Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(
        caminho, quality=qualidade, subsampling=0)

def to_lab(rgb):
    return cv2.cvtColor(np.ascontiguousarray(rgb, np.float32), cv2.COLOR_RGB2LAB)

def to_rgb(lab):
    return np.clip(cv2.cvtColor(np.ascontiguousarray(lab, np.float32), cv2.COLOR_LAB2RGB), 0, 1)

def redim(img, lado):
    h, w = img.shape[:2]
    s = lado / max(h, w)
    return cv2.resize(img, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA), s

def gblur(x, sigma):
    if sigma <= 0:
        return x
    return cv2.GaussianBlur(x, (0, 0), sigma)

_sessao = None
def mascara(rgb, usar=True):
    """Máscara do objeto principal (0 = fundo, 1 = objeto)."""
    h, w = rgb.shape[:2]
    if not usar:
        return np.ones((h, w), np.float32)
    global _sessao
    try:
        from rembg import new_session, remove
    except ImportError:
        print("aviso: rembg não instalado; sem separação objeto/fundo", file=sys.stderr)
        return np.ones((h, w), np.float32)
    if _sessao is None:
        _sessao = new_session("isnet-general-use")
    pil = Image.fromarray((rgb * 255).astype(np.uint8))
    m = np.asarray(remove(pil, session=_sessao, only_mask=True)).astype(np.float32) / 255
    m = np.clip((m - 0.1) / 0.8, 0, 1)
    return gblur(m, max(1.0, max(h, w) / 1000))

def pesos_zona(L):
    """Pesos suaves de sombras / médios / luzes a partir de L (0-100)."""
    s = np.clip((50 - L) / 35, 0, 1)
    l = np.clip((L - 50) / 35, 0, 1)
    m = np.clip(1 - s - l, 0, 1)
    return {"sombras": s, "medios": m, "luzes": l}

def wmean_std(x, w):
    sw = w.sum() + 1e-6
    mu = (x * w).sum() / sw
    sd = np.sqrt(((x - mu) ** 2 * w).sum() / sw)
    return float(mu), float(sd)

def wquantis(x, w, n=101):
    idx = np.argsort(x.ravel())
    xs, ws = x.ravel()[idx], w.ravel()[idx]
    c = np.cumsum(ws)
    if c[-1] <= 0:
        return np.linspace(0, 100, n).tolist()
    c /= c[-1]
    return np.interp(np.linspace(0, 1, n), c, xs).tolist()

def escala_objeto(m):
    """Fator que deixa o maior lado do objeto principal com OBJETO_LADO px."""
    ys, xs = np.where(m > 0.5)
    if len(ys) < 50:
        return OBJETO_LADO / max(m.shape)
    return OBJETO_LADO / max(ys.max() - ys.min() + 1, xs.max() - xs.min() + 1)

def textura_medidas(L, m):
    """Energia por banda e grão, na escala normalizada pelo objeto."""
    k = escala_objeto(m)
    h, w = L.shape
    Ls = cv2.resize(L, (max(8, round(w * k)), max(8, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    ms = cv2.resize(m, (Ls.shape[1], Ls.shape[0]), interpolation=cv2.INTER_LINEAR)
    bs = bandas(Ls)
    en = {n: wmean_std(v, ms)[1] for n, v in bs.items()}
    # grão: só em áreas realmente lisas (10% menos texturizadas do objeto)
    t = gblur(np.abs(bs["textura"]) + np.abs(bs["claridade"]), 2)
    sel = ms > 0.5
    grao = 0.0
    if sel.sum() > 200:
        liso = sel & (t < np.percentile(t[sel], 10))
        if liso.sum() > 50:
            grao = float(min(1.5, 1.4826 * np.median(np.abs(bs["detalhe_fino"][liso]))))
    return en, grao, k

def bandas(L):
    out, prev = {}, L
    for nome, _, r in BANDAS:
        b = gblur(L, r)
        out[nome] = prev - b
        prev = b
    return out

# ---------------------------------------------------------------- análise

def medir_regiao(lab, w):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.sqrt(a * a + b * b)
    r = {"quantis_L": wquantis(L, w),
         "L_media": wmean_std(L, w)[0], "L_desvio": wmean_std(L, w)[1],
         "croma_media": wmean_std(C, w)[0],
         "zonas": {}}
    zw = pesos_zona(L)
    for z, pz in zw.items():
        ww = w * pz
        ma, sa = wmean_std(a, ww)
        mb, sb = wmean_std(b, ww)
        r["zonas"][z] = {"a": [ma, sa], "b": [mb, sb], "peso": float(ww.sum() / (w.sum() + 1e-6))}
    return r

def medir(rgb, usar_mascara=True):
    peq, _ = redim(rgb, ANALISE_LADO)
    lab = to_lab(peq)
    mfull = mascara(rgb, usar_mascara)
    m = cv2.resize(mfull, (peq.shape[1], peq.shape[0]), interpolation=cv2.INTER_LINEAR)
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    L = lab[..., 0]
    vinheta = float(L[rr > 0.8].mean() / max(L[rr < 0.35].mean(), 1e-3))
    tem_fundo = (1 - m).mean() > 0.05 and m.mean() > 0.05
    res = {"global": medir_regiao(lab, np.ones_like(m)),
           "objeto": medir_regiao(lab, m) if tem_fundo else None,
           "fundo": medir_regiao(lab, 1 - m) if tem_fundo else None,
           "vinheta": vinheta, "area_objeto": float(m.mean())}
    Lfull = to_lab(rgb)[..., 0]
    en, grao, _ = textura_medidas(Lfull, mfull if tem_fundo else np.ones_like(mfull))
    alvo = res["objeto"] if tem_fundo else res["global"]
    alvo["energia"], alvo["grao"] = en, grao
    if tem_fundo:
        res["global"]["energia"], res["global"]["grao"] = en, grao
        k = escala_objeto(mfull)
        h, w = Lfull.shape
        Ls = cv2.resize(Lfull, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        ms = cv2.resize(mfull, (Ls.shape[1], Ls.shape[0]))
        b = bandas(Ls)
        eo = sum(wmean_std(b[q], ms)[1] for q in ("detalhe_fino", "textura"))
        ef = sum(wmean_std(b[q], 1 - ms)[1] for q in ("detalhe_fino", "textura"))
        res["nitidez_fundo_rel"] = float(ef / max(eo, 1e-6))
    # cores dominantes
    px = lab.reshape(-1, 3)[:: max(1, (h * w) // 40000)].astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, lbl, cen = cv2.kmeans(px, 6, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    cont = np.bincount(lbl.ravel(), minlength=6) / len(lbl)
    ordem = np.argsort(-cont)
    res["paleta"] = [{"lab": cen[i].tolist(),
                      "rgb": (to_rgb(cen[i][None, None]) [0, 0] * 255).round().astype(int).tolist(),
                      "fracao": float(cont[i])} for i in ordem]
    return res

def media_listas(vals):
    return np.mean(np.array(vals, dtype=np.float64), axis=0).tolist()

def combinar(medidas):
    """Média de várias referências em um preset só."""
    def comb_reg(regs):
        regs = [r for r in regs if r]
        if not regs:
            return None
        out = {"quantis_L": media_listas([r["quantis_L"] for r in regs])}
        for k in ("L_media", "L_desvio", "croma_media"):
            out[k] = float(np.mean([r[k] for r in regs]))
        com = [r for r in regs if "energia" in r]
        if com:
            out["grao"] = float(np.mean([r["grao"] for r in com]))
            out["energia"] = {k: float(np.mean([r["energia"][k] for r in com])) for k in com[0]["energia"]}
        out["zonas"] = {z: {c: media_listas([r["zonas"][z][c] for r in regs]) for c in ("a", "b")}
                        for z in ZONAS}
        for z in ZONAS:
            out["zonas"][z]["peso"] = float(np.mean([r["zonas"][z]["peso"] for r in regs]))
        return out
    p = {k: comb_reg([m[k] for m in medidas]) for k in ("global", "objeto", "fundo")}
    p["vinheta"] = float(np.mean([m["vinheta"] for m in medidas]))
    nf = [m["nitidez_fundo_rel"] for m in medidas if "nitidez_fundo_rel" in m]
    p["nitidez_fundo_rel"] = float(np.mean(nf)) if nf else None
    p["paleta"] = sorted([c for m in medidas for c in m["paleta"]], key=lambda c: -c["fracao"])[:8]
    return p

# ---------------------------------------------------------------- relatório

def descrever(p, refs):
    g, o, f = p["global"], p["objeto"], p["fundo"]
    q = g["quantis_L"]
    def temp(zona):
        a, b = zona["a"][0], zona["b"][0]
        t = "quente (amarelo/laranja)" if b > 4 else "fria (azulada)" if b < -2 else "neutra"
        tint = " puxando para magenta" if a > 4 else " puxando para verde" if a < -2 else ""
        return f"{t}{tint} (a={a:+.1f}, b={b:+.1f})"
    def nivel(x, cortes, nomes):
        for c, n in zip(cortes, nomes):
            if x < c:
                return n
        return nomes[-1]
    L = []
    L.append(f"# Análise de estilo\n\nReferências: {', '.join(os.path.basename(r) for r in refs)}  \n"
             f"Gerado em {datetime.date.today().isoformat()}\n")
    L.append("## 1. Exposição e tons (curva)\n")
    L.append(f"- **Exposição média:** L={g['L_media']:.0f}/100 → "
             f"{nivel(g['L_media'], [35, 45, 58, 68], ['bem escura', 'escura', 'equilibrada', 'clara', 'muito clara'])}.")
    L.append(f"- **Ponto de preto** (1% mais escuro): L={q[1]:.0f} → "
             f"{'pretos profundos' if q[1] < 5 else 'pretos levantados (look fosco/matte)' if q[1] > 12 else 'pretos normais'}.")
    L.append(f"- **Ponto de branco** (1% mais claro): L={q[99]:.0f} → "
             f"{'brancos estourando' if q[99] > 97 else 'brancos contidos' if q[99] < 85 else 'brancos limpos'}.")
    L.append(f"- **Contraste global** (desvio de L): {g['L_desvio']:.1f} → "
             f"{nivel(g['L_desvio'], [14, 20, 26], ['baixo/suave', 'médio', 'alto', 'muito alto'])}.")
    L.append(f"- **Curva (sombras/médios/luzes):** 10%={q[10]:.0f}, 25%={q[25]:.0f}, 50%={q[50]:.0f}, "
             f"75%={q[75]:.0f}, 90%={q[90]:.0f}.\n")
    L.append("## 2. Cor\n")
    L.append(f"- **Saturação média (croma):** {g['croma_media']:.1f} → "
             f"{nivel(g['croma_media'], [6, 12, 20, 30], ['quase P&B', 'apagada', 'natural', 'viva', 'muito saturada'])}.")
    for z, nome in (("sombras", "Sombras"), ("medios", "Médios"), ("luzes", "Luzes")):
        L.append(f"- **{nome}:** {temp(g['zonas'][z])}.")
    dif = g["zonas"]["luzes"]["b"][0] - g["zonas"]["sombras"]["b"][0]
    if abs(dif) > 4:
        L.append(f"- **Split toning:** luzes {'mais quentes' if dif > 0 else 'mais frias'} que as sombras "
                 f"(diferença {dif:+.1f}) — típico de look cinematográfico.")
    L.append("- **Cores dominantes:** " + ", ".join(
        f"rgb{tuple(c['rgb'])} ({c['fracao']*100:.0f}%)" for c in p["paleta"][:6]) + " (ver paleta.png)\n")
    if o and f:
        L.append("## 3. Objeto principal × fundo\n")
        L.append(f"- **Objeto:** brilho L={o['L_media']:.0f}, saturação {o['croma_media']:.1f}, cor {temp(o['zonas']['medios'])}.")
        L.append(f"- **Fundo:** brilho L={f['L_media']:.0f}, saturação {f['croma_media']:.1f}, cor {temp(f['zonas']['medios'])}.")
        sep = o["L_media"] - f["L_media"]
        L.append(f"- **Separação de luz:** objeto {abs(sep):.0f} pontos {'mais claro' if sep > 0 else 'mais escuro'} que o fundo.")
        if p.get("nitidez_fundo_rel") is not None:
            n = p["nitidez_fundo_rel"]
            L.append(f"- **Desfoque do fundo:** o fundo tem {n*100:.0f}% do detalhe do objeto → "
                     f"{nivel(n, [0.25, 0.5, 0.8], ['bem desfocado (bokeh forte)', 'desfoque moderado', 'desfoque leve', 'fundo nítido'])}.\n")
    reg = o or g
    e = reg["energia"]
    L.append("## 4. Textura e nitidez (medidas no objeto, com ele em 600 px)\n")
    L.append(f"- **Detalhe fino / nitidez:** {e['detalhe_fino']:.2f} → "
             f"{nivel(e['detalhe_fino'], [1.0, 2.0, 3.5], ['macia', 'natural', 'nítida', 'super nítida (sharpen forte)'])}.")
    L.append(f"- **Textura (pelos, poros):** {e['textura']:.2f} → "
             f"{nivel(e['textura'], [2.0, 3.5, 5.5], ['suave', 'natural', 'marcada', 'muito marcada (look HDR)'])}.")
    L.append(f"- **Claridade (contraste local):** {e['claridade']:.2f} → "
             f"{nivel(e['claridade'], [3.0, 5.0, 8.0], ['baixa', 'natural', 'alta', 'muito alta (HDR)'])}.")
    L.append(f"- **Grão/ruído:** {reg['grao']:.2f} → "
             f"{nivel(reg['grao'], [0.4, 0.9, 1.6], ['limpo', 'leve', 'visível', 'forte (estilo filme)'])}.\n")
    L.append("## 5. Vinheta\n")
    v = p["vinheta"]
    L.append(f"- Bordas com {v*100:.0f}% do brilho do centro → "
             f"{nivel(v, [0.7, 0.88, 1.05], ['vinheta forte', 'vinheta leve', 'sem vinheta', 'bordas mais claras'])}.\n")
    L.append("## Como o ajuste é aplicado\n")
    L.append("1. Separa objeto e fundo (IA local `rembg`).\n"
             "2. **Curva de tons:** casa o histograma de luminosidade da foto com o da referência, separado para objeto e fundo.\n"
             "3. **Cor:** casa média e variação de cor em sombras, médios e luzes (balanço de branco, saturação e split toning).\n"
             "4. **Textura:** reforça ou suaviza detalhe fino, textura e claridade até igualar a referência.\n"
             "5. **Desfoque do fundo:** desfoca o fundo (sem halo) até a mesma proporção de nitidez fundo/objeto.\n"
             "6. **Vinheta e grão** iguais aos da referência.\n"
             "7. Opcional: mantém a cor original dos olhos, recorta e exporta um LUT `.cube` para usar em vídeo/Lightroom/celular.\n")
    return "\n".join(L)

def salvar_paleta(p, caminho):
    cores = p["paleta"][:8]
    larg = 800
    img = np.zeros((120, larg, 3), np.float32)
    x = 0
    tot = sum(c["fracao"] for c in cores)
    for c in cores:
        w = int(round(c["fracao"] / tot * larg))
        img[:, x:x + w] = np.array(c["rgb"]) / 255
        x += w
    img[:, x:] = img[:, max(0, x - 1):x] if x > 0 else 0
    salvar(img, caminho)

# ---------------------------------------------------------------- aplicação

def mapa_tons(q_alvo, q_ref):
    qa = np.maximum.accumulate(np.array(q_alvo)) + np.arange(len(q_alvo)) * 1e-4
    d = np.array(q_ref) - np.array(q_alvo)
    d = np.convolve(np.pad(d, 3, mode="edge"), np.ones(7) / 7, mode="valid")   # curva suave
    qr = np.maximum.accumulate(qa + d)
    # extremos: estende para 0 e 100
    return np.concatenate([[0], qa, [100]]), np.concatenate([[max(0, qr[0] - qa[0])], qr, [min(100, qr[-1] + 100 - qa[-1])]])

def transf_cor(lab, alvo, ref, forca, max_ratio=2.0):
    """Casa média/variação de a,b por zona tonal. Retorna (a, b) novos."""
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    zw = pesos_zona(L)
    na, nb = np.zeros_like(a), np.zeros_like(b)
    for z, pz in zw.items():
        for canal, x, out in (("a", a, na), ("b", b, nb)):
            mt, st = alvo["zonas"][z][canal]
            mr, sr = ref["zonas"][z][canal]
            k = np.clip(sr / max(st, 0.5), 1 / max_ratio, max_ratio)
            out += pz * ((x - mt) * k + mr)
    return a + forca * (na - a), b + forca * (nb - b)

def aplicar_regiao(lab, w, ref, forca, max_ratio):
    alvo = medir_regiao(lab, w)
    xa, ya = mapa_tons(alvo["quantis_L"], ref["quantis_L"])
    L = lab[..., 0]
    Ln = L + forca * (np.interp(L, xa, ya) - L)
    a2, b2 = transf_cor(np.dstack([Ln, lab[..., 1], lab[..., 2]]), medir_regiao(np.dstack([Ln, lab[..., 1], lab[..., 2]]), w), ref, forca, max_ratio)
    return np.dstack([Ln, a2, b2]).astype(np.float32)

def energia_escala(L, m, lado):
    Lp, _ = redim(L, lado)
    mp, _ = redim(m, lado)
    return {k: wmean_std(v, mp)[1] for k, v in bandas(Lp).items()}

def blur_mascarado(x, inv, sigma):
    num = gblur(x * inv[..., None], sigma)
    den = gblur(inv, sigma)[..., None]
    return num / np.maximum(den, 1e-3)

def excluir_areas(m, areas, suave=40):
    """Tira retângulos (x,y,l,a) do objeto principal, com borda suave."""
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    for x, y, l, a in areas:
        dx = np.minimum(xx - x, x + l - xx)
        dy = np.minimum(yy - y, y + a - yy)
        dentro = np.clip(np.minimum(dx, dy) / suave + 0.5, 0, 1)
        m = m * (1 - dentro)
    return m

def aplicar(rgb, p, forca=1.0, usar_mascara=True, olhos=None, max_ratio=2.0, log=print, excluir=None,
            proteger_pele=True, forca_fundo=0.6):
    h, w = rgb.shape[:2]
    m = mascara(rgb, usar_mascara and p["objeto"] is not None)
    if excluir:
        m = excluir_areas(m, excluir)
    tem_fundo = p["objeto"] is not None and (1 - m).mean() > 0.05 and m.mean() > 0.05
    lab = to_lab(rgb)
    # 1-2. tons e cor por região
    if tem_fundo:
        lo = aplicar_regiao(lab, m, p["objeto"], forca, max_ratio)
        lf = aplicar_regiao(lab, 1 - m, p["fundo"], forca * forca_fundo, max_ratio)
        lab2 = lo * m[..., None] + lf * (1 - m[..., None])
    else:
        lab2 = aplicar_regiao(lab, np.ones_like(m), p["global"], forca, max_ratio)
    # proteção de pele: tons de pele mantêm a cor original (só ganham a nova luz)
    if proteger_pele:
        hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
        cro = np.sqrt(lab[..., 1] ** 2 + lab[..., 2] ** 2)
        pele = np.clip(1 - np.abs(hue - 50) / 25, 0, 1) * np.clip((cro - 10) / 8, 0, 1) * np.clip((lab[..., 0] - 20) / 15, 0, 1)
        pele = gblur(pele.astype(np.float32), max(2.0, max(h, w) / 300)) * (1 - m * 0.7)
        for c in (1, 2):
            lab2[..., c] = lab2[..., c] * (1 - 0.85 * pele) + lab[..., c] * 0.85 * pele
        if pele.mean() > 0.01:
            log(f"pele protegida em {pele.mean() * 100:.0f}% da foto")
    # 3. textura (objeto)
    ref_obj = p["objeto"] if tem_fundo else p["global"]
    L = lab2[..., 0]
    e_alvo, g_alvo, k_obj = textura_medidas(L, m if tem_fundo else np.ones_like(m))
    bs = bandas_escala(L, 1 / k_obj)
    ganhos = {}
    for k in bs:
        g = np.clip(ref_obj["energia"][k] / max(e_alvo[k], 1e-3), 0.6, 2.5)
        ganhos[k] = 1 + forca * (g - 1)
        L = L + (ganhos[k] - 1) * bs[k] * (m if tem_fundo else 1)
    lab2[..., 0] = L
    log("ganhos de textura: " + ", ".join(f"{k}={v:.2f}" for k, v in ganhos.items()))
    # 4. desfoque do fundo sem halo
    if tem_fundo and p.get("nitidez_fundo_rel") is not None:
        alvo_rel = p["nitidez_fundo_rel"]
        Lp = cv2.resize(lab2[..., 0], (round(w * k_obj), round(h * k_obj)), interpolation=cv2.INTER_AREA)
        mp = cv2.resize(m, (Lp.shape[1], Lp.shape[0]))
        def rel(Lx):
            b = bandas(Lx)
            eo = sum(wmean_std(b[k], mp)[1] for k in ("detalhe_fino", "textura"))
            ef = sum(wmean_std(b[k], 1 - mp)[1] for k in ("detalhe_fino", "textura"))
            return ef / max(eo, 1e-6)
        atual = rel(Lp)
        sigma = 0.0
        if atual > alvo_rel:
            for s in [0.5, 1, 1.5, 2, 3, 4, 6, 8, 11, 15, 20]:
                Lb = blur_mascarado(Lp[..., None], 1 - mp, s)[..., 0]
                if rel(Lb * (1 - mp) + Lp * mp) <= alvo_rel:
                    sigma = s
                    break
            else:
                sigma = 20
        sigma *= forca
        if sigma > 0:
            fundo = blur_mascarado(lab2, 1 - m, sigma / k_obj)
            lab2 = lab2 * m[..., None] + fundo * (1 - m[..., None])
        log(f"desfoque do fundo: sigma={sigma / k_obj:.1f}px (nitidez fundo/objeto {atual:.2f} → alvo {alvo_rel:.2f})")
    # 5. vinheta
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    Lc = lab2[..., 0]
    v_atual = Lc[rr > 0.8].mean() / max(Lc[rr < 0.35].mean(), 1e-3)
    fator = np.clip(p["vinheta"] / max(v_atual, 1e-3), 0.6, 1.2)
    perfil = 1 + (fator - 1) * forca * np.clip((rr - 0.35) / 0.5, 0, 1) ** 1.5
    lab2[..., 0] = Lc * perfil
    log(f"vinheta: fator nas bordas {1 + (fator - 1) * forca:.2f}")
    # 6. grão
    g_ref = ref_obj["grao"]
    _, g_alvo, _ = textura_medidas(lab2[..., 0], m if tem_fundo else np.ones_like(m))
    if g_ref > g_alvo * 1.15:
        amp = np.sqrt(max(g_ref ** 2 - g_alvo ** 2, 0)) * forca * 0.8
        rng = np.random.default_rng(7)
        ruido = gblur(rng.standard_normal((h, w)).astype(np.float32), max(0.5, 0.6 / k_obj))
        ruido /= ruido.std() + 1e-6
        lab2[..., 0] += ruido * amp
        log(f"grão adicionado: {amp:.2f}")
    # 7. olhos com cor original (mantém luz/textura novas, cor antiga)
    if olhos:
        raio = 0.028 * w
        for ex, ey in olhos:
            r = np.sqrt((xx - ex) ** 2 + (yy - ey) ** 2)
            e = np.clip(1 - (r - raio) / (raio * 0.35), 0, 1)
            for c in (1, 2):
                lab2[..., c] = lab2[..., c] * (1 - e) + lab[..., c] * e
    lab2[..., 0] = np.clip(lab2[..., 0], 0, 100)
    return to_rgb(lab2), m

def bandas_escala(L, sf):
    out, prev = {}, L
    for nome, _, r in BANDAS:
        b = gblur(L, r * sf)
        out[nome] = prev - b
        prev = b
    return out

def energia_grao(L, m):
    Lp, _ = redim(L, ANALISE_LADO)
    mp, _ = redim(m, ANALISE_LADO)
    bs = bandas(Lp)
    liso = (np.abs(bs["textura"]) < np.percentile(np.abs(bs["textura"]), 40)) & (mp > 0.5)
    return float(1.4826 * np.median(np.abs(bs["detalhe_fino"][liso]))) if liso.sum() > 100 else 0.0

def exportar_lut(rgb_antes, rgb_depois, caminho, n=33):
    """LUT 3D (.cube) que leva as cores 'antes' para 'depois' (parte global de cor e tom).
    Serve para aplicar o mesmo look em vídeos/fotos da mesma sessão (ffmpeg lut3d,
    Lightroom, DaVinci, CapCut, VN...)."""
    a, _ = redim(rgb_antes, 400)
    d, _ = redim(gblur(rgb_depois, 1.5), 400)   # ignora textura/nitidez
    a, d = a.reshape(-1, 3), d.reshape(-1, 3)
    idx = np.clip(np.round(a * (n - 1)).astype(int), 0, n - 1)
    chave = idx[:, 0] * n * n + idx[:, 1] * n + idx[:, 2]
    soma = np.zeros((n ** 3, 3)); cont = np.zeros(n ** 3)
    np.add.at(soma, chave, d); np.add.at(cont, chave, 1)
    grade = np.stack(np.meshgrid(*[np.linspace(0, 1, n)] * 3, indexing="ij"), -1).reshape(-1, 3)
    delta = np.zeros((n ** 3, 3))
    tem = cont > 0
    delta[tem] = soma[tem] / cont[tem, None] - grade[tem]
    # espalha o ajuste para cores que não aparecem na foto (difusão suave)
    D = delta.reshape(n, n, n, 3); W = tem.reshape(n, n, n).astype(np.float64)
    import scipy.ndimage as nd  # noqa
    Dw = np.stack([nd.gaussian_filter(D[..., c] * W, 2.0) for c in range(3)], -1)
    Ws = nd.gaussian_filter(W, 2.0)[..., None]
    Dfin = Dw / np.maximum(Ws, 1e-6) * np.clip(Ws / 0.02, 0, 1)
    lut = np.clip(grade.reshape(n, n, n, 3) + Dfin, 0, 1)
    with open(caminho, "w") as f:
        f.write(f'TITLE "foto_estilo"\nLUT_3D_SIZE {n}\n')
        for b in range(n):
            for g in range(n):
                for r in range(n):
                    f.write("%.6f %.6f %.6f\n" % tuple(lut[r, g, b]))

def comparar(refs, antes, depois, caminho, altura=900):
    def ajusta(x):
        s = altura / x.shape[0]
        return cv2.resize(x, (round(x.shape[1] * s), altura), interpolation=cv2.INTER_AREA)
    pecas = [ajusta(carregar(r)) for r in refs] + [ajusta(antes), ajusta(depois)]
    sep = np.ones((altura, 12, 3), np.float32)
    linha = []
    for i, pc in enumerate(pecas):
        if i:
            linha.append(sep)
        linha.append(pc)
    salvar(np.concatenate(linha, 1), caminho, 90)

# ---------------------------------------------------------------- CLI

def cmd_analisar(refs, nome, usar_mascara=True):
    pasta = os.path.join("estilo", "fotos", nome)
    os.makedirs(pasta, exist_ok=True)
    medidas = [medir(carregar(r), usar_mascara) for r in refs]
    p = combinar(medidas)
    p["_referencias"] = [os.path.relpath(r) for r in refs]
    p["_versao"] = 1
    with open(os.path.join(pasta, "preset.json"), "w") as f:
        json.dump(p, f, ensure_ascii=False, indent=1)
    with open(os.path.join(pasta, "relatorio.md"), "w") as f:
        f.write(descrever(p, refs))
    salvar_paleta(p, os.path.join(pasta, "paleta.png"))
    print(f"preset salvo em {pasta}/preset.json (relatório: {pasta}/relatorio.md)")
    return os.path.join(pasta, "preset.json")

def cmd_aplicar(a):
    with open(a.preset) as f:
        p = json.load(f)
    rgb = carregar(a.foto)
    olhos = [tuple(map(float, o.split(","))) for o in a.olhos.split(";")] if a.olhos else None
    excl = [tuple(map(float, r.split(","))) for r in a.excluir.split(";")] if a.excluir else None
    out, m = aplicar(rgb, p, a.forca, not a.sem_mascara, olhos, a.max_cor, excluir=excl,
                     proteger_pele=not a.sem_protecao_pele, forca_fundo=a.forca_fundo)
    if a.salvar_mascara:
        salvar(np.repeat(m[..., None], 3, 2), a.salvar_mascara)
    antes = rgb
    if a.recorte:
        x, y, w, h = map(int, a.recorte.split(","))
        out, antes = out[y:y + h, x:x + w], rgb[y:y + h, x:x + w]
    saida = a.saida or os.path.splitext(a.foto)[0] + "_estilo.jpg"
    salvar(out, saida)
    print(f"foto salva em {saida}")
    if a.lut:
        exportar_lut(antes, out, a.lut)
        print(f"LUT salvo em {a.lut}")
    if a.comparar:
        comparar(p.get("_referencias", []), antes, out, a.comparar)
        print(f"comparação salva em {a.comparar}")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("analisar"); s1.add_argument("refs", nargs="+"); s1.add_argument("--nome", required=True)
    s1.add_argument("--sem-mascara", action="store_true")
    def opcoes(s):
        s.add_argument("-o", "--saida")
        s.add_argument("--forca", type=float, default=1.0, help="0 = nada, 1 = igual à referência")
        s.add_argument("--olhos", help='manter cor original dos olhos: "x,y;x,y" (pixels da foto)')
        s.add_argument("--recorte", help="x,y,largura,altura (aplicado no fim)")
        s.add_argument("--sem-mascara", action="store_true")
        s.add_argument("--sem-protecao-pele", action="store_true", help="deixa a pele mudar de cor junto")
        s.add_argument("--forca-fundo", type=float, default=0.6, help="quanto da cor/tom da referência vai para o fundo")
        s.add_argument("--excluir", help='tirar áreas do objeto principal (ex.: uma mão): "x,y,l,a;x,y,l,a"')
        s.add_argument("--salvar-mascara", help="salva a máscara objeto/fundo usada (para conferir)")
        s.add_argument("--max-cor", type=float, default=2.0, help="limite de aumento de variação de cor")
        s.add_argument("--lut", help="exporta LUT .cube do look aplicado")
        s.add_argument("--comparar", help="salva imagem lado a lado: referências | antes | depois")
    s2 = sub.add_parser("aplicar"); s2.add_argument("foto"); s2.add_argument("--preset", required=True); opcoes(s2)
    s3 = sub.add_parser("copiar"); s3.add_argument("foto"); s3.add_argument("--refs", nargs="+", required=True)
    s3.add_argument("--nome", required=True); opcoes(s3)
    a = ap.parse_args()
    if a.cmd == "analisar":
        cmd_analisar(a.refs, a.nome, not a.sem_mascara)
    elif a.cmd == "aplicar":
        cmd_aplicar(a)
    else:
        a.preset = cmd_analisar(a.refs, a.nome, not a.sem_mascara)
        a.foto = a.foto
        cmd_aplicar(a)

if __name__ == "__main__":
    main()
