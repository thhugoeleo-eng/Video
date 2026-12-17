#!/usr/bin/env python3
"""Chamada 2 do Bar do Célio (19/12): áudio ao vivo do IMG_0710 ("Eu me amarrei") do início ao fim.
Cenas do IMG_0710 marcadas 'sync' pegam o mesmo instante do áudio. Cortes livres, 2160x3840, 30 fps."""
import subprocess, os
B = '../celio-chamada4/bruto/'
FPS = 30
TOTAL = 26.70
CENAS = [('IMG_0710', 'sync', 1.6), ('A001_12121646_C067', 4.0, 1.3), ('IMG_0712', 6.0, 1.4), ('IMG_0711', 4.0, 1.3),
         ('IMG_0710', 'sync', 1.5), ('IMG_0696', 2.0, 1.2), ('A001_12121645_C066', 9.0, 1.3), ('IMG_0697', 4.0, 1.4),
         ('IMG_0711', 14.0, 1.3), ('IMG_0717', 2.0, 1.4), ('IMG_0710', 'sync', 1.6), ('IMG_0712', 12.0, 1.5),
         ('A001_12121646_C067', 16.5, 1.2), ('IMG_0696', 10.0, 1.3), ('IMG_0711', 8.0, 1.2), ('IMG_0710', 'sync', 1.6),
         ('A001_12121646_C068', 3.5, 1.3),
         # final calmo: a câmera vira pra galera lotada
         ('IMG_0710', 'sync', None)]
TM = 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,'
os.makedirs('cortes', exist_ok=True); os.makedirs('assets', exist_ok=True)
for f in os.listdir('cortes'):
    if f.endswith('.mp4'): os.remove('cortes/' + f)
lista, fr0, total_fr = [], 0, round(TOTAL * FPS)
for i, (n, s, d) in enumerate(CENAS):
    nfr = total_fr - fr0 if d is None else round(d * FPS)
    f = next(B + x for x in os.listdir(B) if x.startswith(n))
    ss = fr0 / FPS if s == 'sync' else s
    hdr = 'arib' in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_transfer', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout
    lut = 'format=rgb24,lut3d=assets/lut/PGS_Film_Standard_02.cube,' if n.startswith('IMG_') else ''
    vf = (TM if hdr else '') + lut + f'scale=2160:3840:flags=lanczos,fps={FPS},format=yuv420p'
    o = f'cortes/{i:02d}.mp4'; lista.append(o)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', f, '-an', '-vf', vf, '-frames:v', str(nfr), '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', o], check=True)
    print(f'cena {i+1}/{len(CENAS)} pronta ({n} em {fr0/FPS:.2f}s, {nfr/FPS:.2f}s)', flush=True)
    fr0 += nfr
open('cortes/lista.txt', 'w').write(''.join(f"file '{os.path.basename(x)}'\n" for x in lista))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'cortes/lista.txt', '-c', 'copy', 'assets/montagem.mp4'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', B + 'IMG_0710.MOV', '-t', f'{TOTAL:.3f}', '-vn',
                '-af', f'afade=t=in:d=0.05,afade=t=out:st={TOTAL-1.2:.2f}:d=1.2', '-c:a', 'aac', '-b:a', '256k', 'assets/audio.m4a'], check=True)
print('montagem e áudio prontos')
