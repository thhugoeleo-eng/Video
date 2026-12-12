#!/usr/bin/env python3
"""Story animado É HOJE em 4K: câmera 3D com o mapa de profundidade (Depth Anything V2)
e o "É HOJE!" pulsando. A placa e o endereço ficam firmes (plano rígido) para ler bem.

Uso: python anima_profundidade.py [--quadros 0,120,239]   (só salva esses quadros em PNG)
Saída: final/fincape-placa-hoje-4k-story.mp4  (2160x3840, 30 fps, 8 s)
Precisa de profundidade.png (gerado com o Depth Anything a partir do story 4K)."""
import sys, os, subprocess, numpy as np, cv2
from PIL import Image

D = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(D, '..', '..', 'final')
W, H, FPS, SEG = 2160, 3840, 30, 8
N = FPS * SEG

fundo = Image.open(f'{FINAL}/fincape-placa-hoje-4k-fundo-story.png').convert('RGBA')
texto = Image.open(f'{D}/texto-hoje.png').convert('RGBA')        # em (560, 644)
glow = Image.open(f'{D}/texto-hoje-glow.png').convert('RGBA')    # em (500, 584)
TX, TY = 560 + texto.width / 2, 644 + texto.height / 2           # centro do texto

# profundidade: 0 = longe, 1 = perto
prof = np.asarray(Image.open(f'{D}/profundidade.png'), np.float32) / 65535
prof = cv2.resize(prof, (W, H), interpolation=cv2.INTER_CUBIC)
# pessoas, mesa, cadeiras e case (recorte do BEN2): camada rígida, não deforma
alfa = np.asarray(Image.open(f'{D}/assets/frente-ben2-4k.png').convert('L'), np.float32) / 255
REF = 0.5                                     # plano da placa: não se mexe
DP_PESSOAS = 0.55 - REF                       # profundidade do chão onde estão os pés
masc = (cv2.dilate((alfa > 0.05).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0)
base = np.asarray(fundo.convert('RGB'))
mpeq = cv2.resize(masc.astype(np.uint8), (W // 4, H // 4), interpolation=cv2.INTER_NEAREST)
# profundidade do fundo: lisa, sem as pessoas; placa, endereço e pés da placa rígidos
p8 = cv2.resize(prof, (W // 4, H // 4))
p8 = cv2.inpaint((p8 * 255).astype(np.uint8), mpeq, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
prof_f = cv2.GaussianBlur(cv2.resize(p8, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 40)
RIGIDO = [(369, 1400, 123, 2038), (1436, 1760, 190, 1970), (1390, 3300, 330, 410), (1390, 3300, 1750, 1832)]
rig = np.zeros((H, W), np.float32)
for y0, y1, x0, x1 in RIGIDO:              # borda suave em volta, sem linha de corte
    rig[max(y0 - 40, 0):y1 + 40, max(x0 - 40, 0):x1 + 40] = 1
rig = np.maximum(cv2.GaussianBlur(rig, (0, 0), 15), 0)
for y0, y1, x0, x1 in RIGIDO:
    rig[y0:y1, x0:x1] = 1
dp = (prof_f - REF) * (1 - rig)
# em volta das pessoas o fundo anda junto com elas: nada escondido aparece
perto = cv2.dilate((alfa > 0.05).astype(np.uint8), np.ones((61, 61), np.uint8)).astype(np.float32)
perto = np.maximum(perto, cv2.GaussianBlur(perto, (0, 0), 60))
dp = dp * (1 - perto) + DP_PESSOAS * perto

X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
CX, CY = W / 2, 1100.0                        # câmera mira na placa
PAN = 60                                      # px de deslize por unidade de profundidade


def suave(u):                                 # 0..1 com início e fim suaves
    return u * u * (3 - 2 * u)


def texto_pulsando(img, t):
    # sobe rápido e desce devagar, uma vez por segundo
    f = t % 1.0
    pulso = np.exp(-f / 0.22) if f < 0.9 else 0.0
    esc = 1 + 0.05 * pulso
    g = glow.copy()
    g.putalpha(g.getchannel('A').point(lambda a: int(a * (0.45 + 0.55 * pulso))))
    for camada in (g, texto):
        cw, ch = round(camada.width * esc), round(camada.height * esc)
        c = camada.resize((cw, ch), Image.LANCZOS)
        img.alpha_composite(c, (round(TX - cw / 2), round(TY - ch / 2)))
    return img


def quadro(i):
    u = suave(i / (N - 1))
    zoom = 1.04 + 0.04 * u                    # câmera avança devagar
    pan = (u - 0.5) * 2                        # desliza da esquerda para a direita
    # fundo (com a placa e o texto): move pela profundidade
    bg = texto_pulsando(Image.fromarray(base).convert('RGBA'), i / FPS)
    bg = np.asarray(bg.convert('RGB'))
    dolly = 1 + 0.06 * u * dp
    mx = CX + (X - CX) / (zoom * dolly) - PAN * pan * dp
    my = CY + (Y - CY) / (zoom * dolly) - 0.2 * PAN * pan * dp
    out = cv2.remap(bg, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    # pessoas: peça única, só escala e desloca
    z = zoom * (1 + 0.06 * u * DP_PESSOAS)
    sx, sy = PAN * pan * DP_PESSOAS, 0.2 * PAN * pan * DP_PESSOAS
    M = np.float32([[z, 0, CX - z * CX + sx], [0, z, CY - z * CY + sy]])
    pes = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    a = cv2.warpAffine(alfa, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    return np.clip(out * (1 - a) + pes * a, 0, 255).astype(np.uint8)


if '--quadros' in sys.argv:
    for i in map(int, sys.argv[sys.argv.index('--quadros') + 1].split(',')):
        Image.fromarray(quadro(i)).save(f'{D}/quadro_{i:03d}.png')
    sys.exit()

saida = f'{FINAL}/fincape-placa-hoje-4k-story.mp4'
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                       '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p',
                       '-movflags', '+faststart', saida], stdin=subprocess.PIPE)
for i in range(N):
    ff.stdin.write(quadro(i).tobytes())
    print(f'PROGRESSO {100 * (i + 1) // N}%', flush=True)
ff.stdin.close(); ff.wait()
print('ok', saida)
