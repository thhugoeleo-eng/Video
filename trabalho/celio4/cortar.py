#!/usr/bin/env python3
"""Corta as cenas escolhidas na batida do áudio do IMG_0716, converte HDR->SDR e junta em assets/montagem.mp4 (2160x3840, 30 fps, sem som)."""
import subprocess, os
B = '../celio-chamada4/bruto/'
A0 = 30.70  # início do áudio no IMG_0716
CORTES = [30.70, 34.11, 37.24, 40.66, 43.40, 46.74, 48.37, 50.13, 51.80, 53.52, 56.87, 60.21]
CENAS0 = [('IMG_0716', 'sync'), ('A001_12121645_C066', 4.6), ('IMG_0707', 0.5), ('A001_12121646_C067', 3.0),
          ('IMG_0716', 'sync'), ('IMG_0709', 6.0), ('A001_12121646_C068', 5.0), ('A001_12121720_C069', 0.3),
          ('IMG_0707', 15.0), ('IMG_0716', 'sync'), ('A001_12121646_C067', 14.0)]
ORDEM = [8, 0, 5, 1, 6, 2, 4, 3, 7, 9, 10]  # ordem escolhida na página (14/12)
CENAS = [CENAS0[i] for i in ORDEM]
TM = 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,'
os.makedirs('cortes', exist_ok=True); lista = []
for i, ((n, s), a, b) in enumerate(zip(CENAS, CORTES, CORTES[1:])):
    f = next(B + x for x in os.listdir(B) if x.startswith(n))
    ss = a if s == 'sync' else s; d = b - a
    hdr = 'arib' in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_transfer', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout
    lut = 'format=rgb24,lut3d=assets/lut/PGS_Film_Standard_02.cube,' if n.startswith('IMG_') else ''  # LUT só nos do iPhone (os A001 já vêm com cor)
    vf = (TM if hdr else '') + lut + 'scale=2160:3840:flags=lanczos,fps=30,format=yuv420p'
    o = f'cortes/{i:02d}.mp4'; lista.append(o)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', f, '-t', f'{d:.3f}', '-an', '-vf', vf, '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', o], check=True)
    print(f'cena {i+1}/{len(CENAS)} pronta ({n} {d:.2f}s)', flush=True)
open('cortes/lista.txt', 'w').write(''.join(f"file '{os.path.basename(x)}'\n" for x in lista))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'cortes/lista.txt', '-c', 'copy', 'assets/montagem.mp4'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{A0}', '-i', B + 'IMG_0716.MOV', '-t', f'{CORTES[-1]-A0:.3f}', '-vn',
                '-af', f'afade=t=in:d=0.05,afade=t=out:st={CORTES[-1]-A0-1.2:.2f}:d=1.2', '-c:a', 'aac', '-b:a', '256k', 'assets/audio.m4a'], check=True)
print('montagem e áudio prontos')
