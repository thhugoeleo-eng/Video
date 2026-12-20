# Amplia gen1.png 4x com Real-ESRGAN (em blocos, CPU) -> gen1_x4.png
import torch, numpy as np, cv2, time, os
import torch.nn as nn, torch.nn.functional as F
class RDB(nn.Module):
    def __init__(s, c=64, g=32):
        super().__init__()
        for i in range(5): setattr(s, f'conv{i+1}', nn.Conv2d(c + i * g, g if i < 4 else c, 3, 1, 1))
    def forward(s, x):
        f = [x]
        for i in range(4): f.append(F.leaky_relu(getattr(s, f'conv{i+1}')(torch.cat(f, 1)), 0.2))
        return s.conv5(torch.cat(f, 1)) * 0.2 + x
class RRDB(nn.Module):
    def __init__(s):
        super().__init__(); s.rdb1, s.rdb2, s.rdb3 = RDB(), RDB(), RDB()
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x
class Net(nn.Module):
    def __init__(s):
        super().__init__()
        s.conv_first = nn.Conv2d(3, 64, 3, 1, 1); s.body = nn.Sequential(*[RRDB() for _ in range(23)])
        s.conv_body = nn.Conv2d(64, 64, 3, 1, 1); s.conv_up1 = nn.Conv2d(64, 64, 3, 1, 1); s.conv_up2 = nn.Conv2d(64, 64, 3, 1, 1)
        s.conv_hr = nn.Conv2d(64, 64, 3, 1, 1); s.conv_last = nn.Conv2d(64, 3, 3, 1, 1)
    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f)); l = lambda t: F.leaky_relu(t, 0.2)
        f = l(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest'))); f = l(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')))
        return s.conv_last(l(s.conv_hr(f)))
torch.set_num_threads(os.cpu_count())
m = Net(); m.load_state_dict(torch.load('/home/user/modelos/RealESRGAN_x4plus.pth')['params_ema']); m.eval()
a = cv2.cvtColor(cv2.imread('gen1.png'), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
H, W = a.shape[:2]; T, P = 270, 16; out = np.zeros((H * 4, W * 4, 3), np.float32); t = time.time()
tiles = [(y, x) for y in range(0, H, T) for x in range(0, W, T)]
for k, (y, x) in enumerate(tiles):
    y0, x0, y1, x1 = max(0, y - P), max(0, x - P), min(H, y + T + P), min(W, x + T + P)
    with torch.no_grad():
        r = m(torch.from_numpy(a[y0:y1, x0:x1]).permute(2, 0, 1)[None])[0].permute(1, 2, 0).numpy()
    out[y * 4:min(H, y + T) * 4, x * 4:min(W, x + T) * 4] = r[(y - y0) * 4:(y - y0 + min(T, H - y)) * 4, (x - x0) * 4:(x - x0 + min(T, W - x)) * 4]
    print(f'"pct": {100 * (k + 1) // len(tiles)} ({time.time() - t:.0f}s)', flush=True)
cv2.imwrite('gen1_x4.png', cv2.cvtColor((np.clip(out, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
