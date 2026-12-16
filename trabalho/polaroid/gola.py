# Refaz o pescoço/gola em V do P1 (faixa bege sob a barba) sobre orig/roupas70.jpg.
# Gera roupas/gola_p1.png + máscara; o montar2.py cola no final. Rosto protegido.
import os, time, numpy as np, cv2, torch
from PIL import Image
from diffusers import AutoPipelineForInpainting
torch.set_num_threads(os.cpu_count())
o = cv2.imread('orig/crop.jpg'); r = cv2.imread('orig/roupas70.jpg'); H, W = o.shape[:2]
def m(f): return cv2.imread('mask/' + f + '.png', cv2.IMREAD_GRAYSCALE) > 128
yy = np.arange(H)[:, None]; xx = np.arange(W)[None, :]
rosto = m('rosto'); escuro = o.max(2) < 120
face = rosto & ((yy < 2290) | (escuro & (yy < 2350)))           # rosto + barba ficam intactos
face = cv2.dilate(face.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
pol = np.array([(400,2288),(712,2288),(700,2360),(640,2440),(592,2560),(553,2560),(482,2440),(418,2370)], np.int32)
alvo = np.zeros((H, W), np.uint8); cv2.fillPoly(alvo, [pol], 1); alvo = (alvo > 0) & ~face & ~m('bracos')
alvo = cv2.GaussianBlur(alvo.astype(np.float32), (0, 0), 3) > 0.5
alvo &= ~face
np.save('roupas/gola_p1_mask.npy', alvo)
x0, y0, x1, y1 = 196, 2080, 964, 2848
crop = Image.fromarray(cv2.cvtColor(r[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)).resize((1024, 1024), Image.LANCZOS)
mc = Image.fromarray((alvo[y0:y1, x0:x1] * 255).astype(np.uint8)).resize((1024, 1024), Image.NEAREST)
pipe = AutoPipelineForInpainting.from_pretrained('/home/user/modelos/sdxl-inpaint', torch_dtype=torch.bfloat16, variant='fp16')
t = time.time()
def cb(p, i, ts, kw):
    print(f'gola passo {i + 1} ({time.time() - t:.0f}s)', flush=True); return kw
out = pipe(prompt="bare tanned neck skin continuing down into a deep V-neck opening showing bare chest skin, no undershirt, open collar of a 1970s brown striped knit polo shirt with wide tan pointed collar, natural skin, retro 1970s photo",
           negative_prompt="undershirt, inner shirt, pink fabric, choker, band, ring around neck, turtleneck, scar, deformed, blurry, logo, text",
           image=crop, mask_image=mc, width=1024, height=1024, num_inference_steps=30, strength=0.95,
           guidance_scale=6.5, generator=torch.Generator().manual_seed(int(os.environ.get('SEED', 7))),
           callback_on_step_end=cb).images[0]
out = cv2.cvtColor(np.array(out.resize((x1 - x0, y1 - y0), Image.LANCZOS)), cv2.COLOR_RGB2BGR)
cv2.imwrite('roupas/gola_p1.png', out); np.save('roupas/gola_p1_box.npy', np.array([x0, y0, x1, y1]))
print('gola pronto em', round(time.time() - t), 's', flush=True)
