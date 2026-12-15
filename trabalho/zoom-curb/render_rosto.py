# Versão própria: zoom seguindo o rosto + estabilização + zoom máx 3x.
# Refaz o vídeo de referência (zoom "de comédia" + final congelado com créditos)
# recortando direto do bruto 4K. Uso: python3 render.py previa|final
import sys, json, subprocess, numpy as np, cv2
from scipy.signal import savgol_filter
from PIL import Image, ImageDraw, ImageFont
MODE = sys.argv[1] if len(sys.argv) > 1 else 'previa'
RAW = '../ref-zoom/bruto/IMG_0628.MOV'; REF = '../ref-zoom/ref.mov'
TR = json.load(open('../ref-zoom/track.json'))
FPS = 30; RW, RH = 2160, 3840
OW, OH = (2160, 3840) if MODE == 'final' else (540, 960)
OUT = '../../final/' + ('curb-zoom-rosto-4k.mp4' if MODE == 'final' else 'curb-zoom-rosto-previa.mp4')
T_FREEZE, T_BLACK, T_TXT1, T_TXT2, T_END = 19.717, 24.10, 24.567, 27.233, 28.90
CUT = 15.17  # troca de take dentro do bruto

# ---- versão "do meu jeito": mesmo tempo de zoom do amigo, mas
#  - zoom limitado a 3x (curva suave)
#  - enquadramento seguindo o rosto que ele escolheu (detector YuNet)
#  - estabilização: tira a tremida da mão, que o zoom amplia
from scipy.ndimage import gaussian_filter1d
t = np.array([r[0] for r in TR if r[1] is not None and r[0] < T_FREEZE])
s = np.array([r[1] for r in TR if r[1] is not None and r[0] < T_FREEZE])
cx = np.array([r[2] for r in TR if r[1] is not None and r[0] < T_FREEZE])
cy = np.array([r[3] for r in TR if r[1] is not None and r[0] < T_FREEZE])
def knee(z, k=2.3, top=3.0):
    return np.where(z > k, k + (top - k) * np.tanh((z - k) / (top - k)), z)
tt = np.arange(0, T_FREEZE, 1 / FPS)
segs = (tt < CUT, tt >= CUT)
def smooth(y, sig):
    out = np.empty_like(y)
    for m in segs: out[m] = gaussian_filter1d(y[m], sig, mode='nearest')
    return out
Z = np.maximum(1.0, knee(np.exp(smooth(np.log(np.interp(tt, t, s)), 2))))
HX = smooth(np.interp(tt, t, cx), 6); HY = smooth(np.interp(tt, t, cy), 6)   # para onde o amigo mirava
AN = json.load(open('analise.json')); at = np.array([a['t'] for a in AN])
# tremida da câmera: caminho acumulado menos caminho suavizado
px = np.cumsum([a['dx'] for a in AN]); py = np.cumsum([a['dy'] for a in AN])
PX = np.interp(tt, at, px); PY = np.interp(tt, at, py)
JX = PX - smooth(PX, 10); JY = PY - smooth(PY, 10)
# rosto mais próximo de onde ele mirava
FX = np.full(len(tt), np.nan); FY = np.full(len(tt), np.nan)
for i, ti in enumerate(tt):
    a = AN[int(np.abs(at - ti).argmin())]; best = None
    for x, y, w, h, sc in a['faces']:
        fx, fy = x + w / 2, y + h / 2; d = np.hypot(fx - HX[i], (fy - HY[i]) * 1.78)
        if d < 0.6 / Z[i] and (best is None or d < best[0]): best = (d, fx, fy)
    if best: FX[i], FY[i] = best[1], best[2]
ok = ~np.isnan(FX)
# mantém a composição dele (posição do rosto no quadro), mas presa ao rosto
OX = np.where(ok, HX - FX, np.nan); OY = np.where(ok, HY - FY, np.nan)
def fill(v):
    idx = np.arange(len(v)); g = ~np.isnan(v)
    return np.interp(idx, idx[g], v[g]) if g.any() else np.zeros_like(v)
OX = smooth(fill(OX), 20); OY = smooth(fill(OY), 20)
TX = np.where(ok, FX + OX, HX + JX); TY = np.where(ok, FY + OY, HY + JY)
TX = smooth(fill(TX), 5); TY = smooth(fill(TY), 5)
W = np.clip((Z - 1.2) / 0.6, 0, 1)              # perto do quadro todo: só estabiliza
CX = W * TX + (1 - W) * (HX + JX); CY = W * TY + (1 - W) * (HY + JY)
print('rosto encontrado em', int(ok.mean() * 100), '% dos quadros; zoom máx', round(float(Z.max()), 2), flush=True)
FZ, FCX, FCY, FT = 2.47, 0.590, 0.535, 19.792  # quadro congelado (o mesmo do amigo, sem borrão)

def warp(img, z, cx, cy):
    vw, vh = RW / z, RH / z
    x0 = min(max(cx * RW - vw / 2, 0), RW - vw); y0 = min(max(cy * RH - vh / 2, 0), RH - vh)
    k = OW / vw
    M = np.float32([[k, 0, -x0 * k], [0, k, -y0 * k]])
    out = cv2.warpAffine(img, M, (OW, OH), flags=cv2.INTER_LANCZOS4 if MODE == 'final' else cv2.INTER_AREA)
    # nitidez proporcional à ampliação (o CapCut do amigo também aplica nitidez)
    sig = 1.5 * z * OW / RW; amt = 0.4 + 0.25 * (z - 1)
    bl = cv2.GaussianBlur(out, (0, 0), sig)
    return cv2.addWeighted(out, 1 + amt, bl, -amt, 0)

def card(l1, l2):
    im = Image.new('RGB', (OW, OH), (0, 0, 0)); d = ImageDraw.Draw(im)
    u = OW / 1440
    f = ImageFont.truetype('/usr/share/fonts/opentype/urw-base35/C059-Roman.otf', int(92 * u))
    for txt, yc in ((l1, 1255), (l2, 1378)):
        d.text((OW / 2, yc * u), txt, font=f, fill=(236, 236, 230), anchor='mm')
    return np.array(im)

raw = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', RAW, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
# tempos dos quadros do bruto
pts = [float(x) for x in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'frame=pts_time',
       '-of', 'csv=p=0', RAW], capture_output=True, text=True).stdout.replace(',', ' ').split()]
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
    '-i', 'audio.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264',
    *(['-crf', '16', '-preset', 'slow'] if MODE == 'final' else ['-crf', '23', '-preset', 'veryfast']),
    '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
N = int(round(T_END * FPS)); fsz = RW * RH * 3
cur_i, cur = -1, None; freeze = None
def frame_at(ts):
    global cur_i, cur
    j = int(np.abs(np.array(pts) - ts).argmin()) if ts != FT else int(np.argmin(np.abs(np.array(pts) - FT)))
    while cur_i < j:
        b = raw.stdout.read(fsz); cur = np.frombuffer(b, np.uint8).reshape(RH, RW, 3); cur_i += 1
    return cur
c1, c2, black = card('Directed by', 'ROBERT B. WEIDE'), card('Executive Producer', 'LARRY DAVID'), np.zeros((OH, OW, 3), np.uint8)
for n in range(N):
    ts = n / FPS
    if ts < T_FREEZE:
        i = min(n, len(Z) - 1); img = warp(frame_at(max(0, ts - 0.011)), Z[i], CX[i], CY[i])
    elif ts < T_BLACK:
        if freeze is None: freeze = warp(frame_at(FT), FZ, FCX, FCY)
        img = freeze
    elif ts < T_TXT1: img = black
    elif ts < T_TXT2: img = c1
    else: img = c2
    enc.stdin.write(np.ascontiguousarray(img).tobytes())
    if n % 15 == 0: print(json.dumps({'pct': round(100 * n / N)}), flush=True)
enc.stdin.close(); enc.wait(); raw.kill()
print(json.dumps({'pct': 100, 'out': OUT}), flush=True)
