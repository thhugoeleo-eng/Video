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
OUT = '../../final/' + ('curb-zoom-4k.mp4' if MODE == 'final' else 'curb-zoom-previa.mp4')
T_FREEZE, T_BLACK, T_TXT1, T_TXT2, T_END = 19.717, 24.10, 24.567, 27.233, 28.90
CUT = 15.17  # troca de take dentro do bruto

# ---- curva de zoom: a mesma do amigo, medida quadro a quadro
t = np.array([r[0] for r in TR if r[1] is not None and r[0] < T_FREEZE])
s = np.array([r[1] for r in TR if r[1] is not None and r[0] < T_FREEZE])
cx = np.array([r[2] for r in TR if r[1] is not None and r[0] < T_FREEZE])
cy = np.array([r[3] for r in TR if r[1] is not None and r[0] < T_FREEZE])
def knee(z, k=1.8, top=2.2):
    return np.where(z > k, k + (top - k) * np.tanh((z - k) / (top - k)), z)
s = np.maximum(1.0, s)  # mesmo enquadramento do amigo
tt = np.arange(0, T_FREEZE, 1 / FPS)
def smooth(y, w=7):
    out = np.empty_like(y)
    for m in (tt < CUT, tt >= CUT):
        out[m] = savgol_filter(y[m], w, 2) if m.sum() > w else y[m]
    return out
Z = np.exp(smooth(np.log(np.interp(tt, t, s))))
CX = smooth(np.interp(tt, t, cx), 11); CY = smooth(np.interp(tt, t, cy), 11)
Z = np.maximum(Z, 1.0)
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
