#!/usr/bin/env python3
"""Vídeo de divulgação Fincapé Rio Verde 30/12 (mesma montagem do É HOJE 19/12): áudio ao vivo do IMG_0717 ("Mariana") do início ao fim.
Cenas marcadas 'sync' pegam o mesmo instante do áudio. Cortes livres, 2160x3840, 30 fps. Brutos: ver FONTES.md na raiz."""
import subprocess, os
B = '../celio-chamada4/bruto/'
FPS = 30
TOTAL = 20.3
AUD = 'IMG_0717'; AUDTOTAL = 20.3
CENAS = [  # bloco 1: E AÍ, CAMPO GRANDE (cortes rápidos; vídeos novos aproximados p/ o rosto ficar acima do texto)
         ('IMG_0716', 2.0, 0.6), ('IMG_0717', 'sync', 0.6), ('IMG_3473', 7.0, 0.6), ('IMG_3471', 12.0, 0.6, 1.3), ('IMG_3472', 1.0, 0.6, 1.3), ('IMG_3475', 4.0, 0.6, 1.3),
         # bloco 2: É HOJE!
         ('IMG_0717', 'sync', 0.9), ('IMG_0707', 16.0, 0.8), ('IMG_0711', 14.0, 0.8), ('IMG_0707', 20.0, 0.9),
         # bloco 3: logo + data
         ('IMG_0710', 6.0, 1.0), ('IMG_0717', 'sync', 1.0), ('IMG_3471', 3.0, 1.0), ('IMG_3472', 9.0, 1.0), ('IMG_0716', 20.0, 1.0),
         # bloco 4: 14h no Bar do Célio
         ('IMG_0717', 'sync', 1.5), ('IMG_0707', 4.0, 1.4), ('IMG_0716', 26.0, 1.5),
         # bloco 5: chama a turma
         ('IMG_0716', 14.0, 1.3), ('IMG_0717', 'sync', None)]
TM = 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,'
os.makedirs('cortes', exist_ok=True); os.makedirs('assets', exist_ok=True)
for f in os.listdir('cortes'):
    if f.endswith('.mp4'): os.remove('cortes/' + f)
lista, fr0, total_fr = [], 0, round(TOTAL * FPS)
for i, cena in enumerate(CENAS):
    n, s, d = cena[:3]; z = cena[3] if len(cena) > 3 else 1.0
    nfr = total_fr - fr0 if d is None else round(d * FPS)
    f = next(d + x for d in (B, '../celio-chamada4/bruto2/') for x in os.listdir(d) if x.startswith(n))
    ss = fr0 / FPS if s == 'sync' else s
    hdr = 'arib' in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_transfer', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout
    lut = 'format=rgb24,lut3d=assets/lut/PGS_Film_Standard_02.cube,' if n.startswith('IMG_') else ''
    zc = f'crop=iw/{z}:ih/{z}:(iw-iw/{z})/2:ih-ih/{z},' if z != 1.0 else ''  # aproxima ancorado embaixo: rosto sobe, fora do texto
    vf = (TM if hdr else '') + zc + lut + f'scale=2160:3840:flags=lanczos,fps={FPS},format=yuv420p'
    o = f'cortes/{i:02d}.mp4'; lista.append(o)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', f, '-an', '-vf', vf, '-frames:v', str(nfr), '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', o], check=True)
    print(f'cena {i+1}/{len(CENAS)} pronta ({n} em {fr0/FPS:.2f}s, {nfr/FPS:.2f}s)', flush=True)
    fr0 += nfr
open('cortes/lista.txt', 'w').write(''.join(f"file '{os.path.basename(x)}'\n" for x in lista))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'cortes/lista.txt', '-c', 'copy', 'assets/montagem.mp4'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', B + AUD + '.MOV', '-t', f'{AUDTOTAL:.3f}', '-vn',
                '-af', f'afade=t=in:d=0.05,afade=t=out:st={AUDTOTAL-1.5:.2f}:d=1.5', '-c:a', 'aac', '-b:a', '256k', 'assets/audio.m4a'], check=True)
print('montagem e áudio prontos')
