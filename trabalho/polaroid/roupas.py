# Troca as roupas por modelos anos 70 com SDXL Inpainting (CPU), só dentro das
# máscaras de roupa; rosto, cabelo, pescoço, braços e mãos ficam protegidos.
# Uso: python3 roupas.py p1 [p2 p3 p4]   -> roupas/<p>.png (recorte) e roupas/base.png
import sys, os, time, numpy as np, cv2, torch
from PIL import Image
from diffusers import AutoPipelineForInpainting
torch.set_num_threads(os.cpu_count())
os.makedirs('roupas', exist_ok=True)
img = cv2.cvtColor(cv2.imread('orig/crop.jpg'), cv2.COLOR_BGR2RGB); H, W = img.shape[:2]
def m(f): return cv2.imread('mask/' + f + '.png', cv2.IMREAD_GRAYSCALE) > 128
xs = np.arange(W)[None, :] / W
calca, c1, mid = m('calca'), m('calca_p1'), m('p2')
prot = cv2.dilate((m('rosto') | m('bracos')).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
P = {
 'p1': (m('p1') | c1, "1970s vintage brown knit polo shirt with wide cream and tan horizontal stripes across the chest, light wash flared denim jeans, retro 1970s fashion, film photograph"),
 'p2': ((mid & (xs < 0.53)) | (calca & ~c1 & (xs < 0.53)), "1970s vintage cream knit polo shirt with dark brown collar and dark brown sleeve trim, dark brown flared trousers, retro 1970s fashion, film photograph"),
 'p3': ((mid & (xs >= 0.53) & (xs < 0.745)) | (calca & ~c1 & (xs >= 0.53) & (xs < 0.665)), "1970s vintage brown button-up shirt with retro paisley print and large pointed collar, dark brown flared trousers, brown leather boots, film photograph"),
 'p4': (m('p4') | (calca & (xs >= 0.665)), "bright mustard yellow ochre colored 1970s western shirt, solid mustard yellow fabric, two chest pockets, pearl snap buttons, light blue flared denim jeans, retro 1970s fashion, film photograph"),
}
NEG = "modern clothing, t-shirt, logo, text, letters, deformed, blurry, extra arms, extra hands, low quality"
pipe = AutoPipelineForInpainting.from_pretrained('/home/user/modelos/sdxl-inpaint', torch_dtype=torch.bfloat16, variant='fp16')
pipe.set_progress_bar_config(disable=True)
for nome in sys.argv[1:]:
    mk, prompt = P[nome]
    mk = (cv2.dilate(mk.astype(np.uint8), np.ones((21, 21), np.uint8)) > 0) & ~prot
    ys, xx = np.nonzero(mk); pad = 80
    x0, x1 = max(0, xx.min() - pad), min(W, xx.max() + pad); y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    cw, ch = x1 - x0, y1 - y0; s = 1024 / max(cw, ch)
    gw, gh = int(cw * s) // 8 * 8, int(ch * s) // 8 * 8
    base = img[y0:y1, x0:x1].copy()
    if nome == 'p4' and os.environ.get('FILL'):          # guia a cor: pinta a camisa de mostarda antes de gerar
        up = (cv2.dilate(m('p4').astype(np.uint8), np.ones((21, 21), np.uint8)) > 0)[y0:y1, x0:x1] & ~prot[y0:y1, x0:x1]
        lum = base.mean(2, keepdims=True) / 255
        base[up] = np.clip(np.array([205, 150, 45]) * (0.6 + 0.8 * lum[up]), 0, 255).astype(np.uint8)
    crop = Image.fromarray(base).resize((gw, gh), Image.LANCZOS)
    mcrop = Image.fromarray((mk[y0:y1, x0:x1] * 255).astype(np.uint8)).resize((gw, gh), Image.NEAREST)
    t = time.time(); step_t = [t]
    def cb(p, i, ts, kw):
        print(f'{nome} passo {i + 1}/22 ({time.time() - t:.0f}s)', flush=True); return kw
    out = pipe(prompt=prompt, negative_prompt=NEG, image=crop, mask_image=mcrop, width=gw, height=gh,
               num_inference_steps=22, strength=float(os.environ.get('STRENGTH', 0.99)), guidance_scale=7.0,
               generator=torch.Generator().manual_seed(int(os.environ.get('SEED', 11))), callback_on_step_end=cb).images[0]
    out.save(f'roupas/{nome}.png')
    np.save(f'roupas/{nome}_box.npy', np.array([x0, y0, x1, y1]))
    print(nome, 'pronto em', round(time.time() - t), 's', flush=True)
