# Roupas iguais às da referência: a camisa/boné de cada pessoa na referência é recortada,
# encaixada na roupa da foto real e refinada com SDXL Inpainting (rostos protegidos).
# Uso: python3 roupas_ref.py p1 [p2 p3 p4]
import sys, os, time, numpy as np, cv2, torch
from PIL import Image
from diffusers import AutoPipelineForInpainting
torch.set_num_threads(os.cpu_count())
img = cv2.cvtColor(cv2.imread('orig/crop.jpg'), cv2.COLOR_BGR2RGB); H, W = img.shape[:2]
ref = cv2.cvtColor(cv2.imread('orig/ref.jpg'), cv2.COLOR_BGR2RGB)
def m(f): return cv2.imread('mask/' + f + '.png', cv2.IMREAD_GRAYSCALE) > 128
# desfaz o sépia da referência: casa cada canal Lab com a foto real
Li = cv2.cvtColor(img, cv2.COLOR_RGB2LAB); Lr = cv2.cvtColor(ref, cv2.COLOR_RGB2LAB)
ref_n = Lr.copy()
for i in range(3):
    sv = np.sort(Lr[55:1075, 65:1170, i].ravel()); rv = np.sort(Li[..., i].ravel()[::13])
    lut = np.interp(np.arange(256), sv, np.linspace(0, 1, sv.size)); lut = np.interp(lut, np.linspace(0, 1, rv.size), rv)
    ref_n[..., i] = lut[Lr[..., i]].astype(np.uint8)
ref_n = cv2.cvtColor(ref_n, cv2.COLOR_LAB2RGB)
xs = np.arange(W)[None, :] / W
calca, c1, mid, bone = m('calca'), m('calca_p1'), m('p2'), m('bone')
prot = cv2.dilate((m('rosto') | m('bracos')).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
rup, rhat = m('rup'), m('rhat'); rx = np.arange(ref.shape[1])[None, :]
def comp(mask, lo, hi):   # componente da referência entre as colunas lo..hi
    return mask & (rx >= lo) & (rx < hi)
P = {
 'p1': dict(up=m('p1'), low=c1, hat=bone & (xs < 0.25), rup=comp(rup, 60, 348), rhat=comp(rhat, 170, 290), calca=(150, 165, 185),
            prompt="1970s vintage brown knit polo shirt with collar, wide cream and tan horizontal stripes across the chest, beige flat newsboy cap, light wash grey-blue flared denim jeans, retro 1970s photo"),
 'p2': dict(up=mid & (xs < 0.53), low=calca & ~c1 & (xs < 0.53), hat=bone & (xs >= 0.25) & (xs < 0.5), rup=comp(rup, 348, 600), rhat=comp(rhat, 440, 520), calca=(78, 50, 34),
            prompt="1970s vintage cream knit polo shirt with dark brown collar and brown placket, dark brown flared trousers, brown trucker cap with patch, retro 1970s photo"),
 'p3': dict(up=mid & (xs >= 0.53) & (xs < 0.745), low=calca & ~c1 & (xs >= 0.53) & (xs < 0.665), hat=bone & (xs >= 0.5) & (xs < 0.75), rup=comp(rup, 700, 896), rhat=comp(rhat, 740, 820), calca=(70, 45, 30),
            prompt="1970s vintage brown button-up shirt with retro brown and black leopard paisley print and large pointed collar, dark brown flared trousers, brown leather boots, brown trucker cap, retro 1970s photo"),
 'p4': dict(up=m('p4'), low=calca & (xs >= 0.665), hat=None, rup=comp(rup, 896, 1170), rhat=None, calca=(140, 158, 182),
            prompt="1970s vintage mustard yellow western short sleeve button-up shirt with collar and two chest flap pockets, light wash grey-blue flared denim jeans, retro 1970s photo"),
}
NEG = "modern t-shirt, logo, text, letters, deformed, blurry, extra arms, extra hands, low quality, cartoon"
def encaixa(dst, dmask, rmask):   # leva o conteúdo da referência (rmask) para a caixa de dmask
    ys, xx = np.nonzero(rmask); rb = (xx.min(), ys.min(), xx.max() + 1, ys.max() + 1)
    ys, xx = np.nonzero(dmask); db = (xx.min(), ys.min(), xx.max() + 1, ys.max() + 1)
    patch = ref_n[rb[1]:rb[3], rb[0]:rb[2]]
    patch = cv2.resize(patch, (db[2] - db[0], db[3] - db[1]), interpolation=cv2.INTER_CUBIC)
    sub = dst[db[1]:db[3], db[0]:db[2]]; mk = dmask[db[1]:db[3], db[0]:db[2]]
    sub[mk] = patch[mk]
pipe = AutoPipelineForInpainting.from_pretrained('/home/user/modelos/sdxl-inpaint', torch_dtype=torch.bfloat16, variant='fp16')
pipe.set_progress_bar_config(disable=True)
for nome in sys.argv[1:]:
    d = P[nome]; t = time.time()
    base = img.copy()
    lum = img.mean(2) / 255
    lowm = d['low'] & ~prot
    base[lowm] = np.clip(np.array(d['calca'])[None] * (0.55 + 0.9 * lum[lowm][:, None]), 0, 255)   # cor da calça com as dobras originais
    encaixa(base, d['up'] & ~prot, d['rup'])
    alvo = d['up'] | d['low']
    if d['hat'] is not None:
        encaixa(base, d['hat'], d['rhat']); alvo = alvo | d['hat']
    mk = (cv2.dilate(alvo.astype(np.uint8), np.ones((21, 21), np.uint8)) > 0) & ~prot
    cv2.imwrite(f'mask/comp_{nome}.png', (mk * 255).astype(np.uint8))
    ys, xx = np.nonzero(mk); pad = 80
    x0, x1 = max(0, xx.min() - pad), min(W, xx.max() + pad); y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    cw, ch = x1 - x0, y1 - y0; s = 1024 / max(cw, ch); gw, gh = int(cw * s) // 8 * 8, int(ch * s) // 8 * 8
    Image.fromarray(base[y0:y1, x0:x1]).save(f'roupas/{nome}_guia.jpg')
    crop = Image.fromarray(base[y0:y1, x0:x1]).resize((gw, gh), Image.LANCZOS)
    mc = Image.fromarray((mk[y0:y1, x0:x1] * 255).astype(np.uint8)).resize((gw, gh), Image.NEAREST)
    def cb(p, i, ts, kw):
        print(f'{nome} passo {i + 1} ({time.time() - t:.0f}s)', flush=True); return kw
    out = pipe(prompt=d['prompt'], negative_prompt=NEG, image=crop, mask_image=mc, width=gw, height=gh,
               num_inference_steps=30, strength=float(os.environ.get('STRENGTH', 0.6)), guidance_scale=6.5,
               generator=torch.Generator().manual_seed(3), callback_on_step_end=cb).images[0]
    out.save(f'roupas/{nome}.png'); np.save(f'roupas/{nome}_box.npy', np.array([x0, y0, x1, y1]))
    print(nome, 'pronto em', round(time.time() - t), 's', flush=True)
