# Gera as camadas da moldura (fundo, máscara da janela, borda e título recortado)
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
flyer, out = sys.argv[1], sys.argv[2]
X0, Y0, X1, Y1, R = 40, 428, 1040, 1290, 30   # janela do vídeo
im = Image.open(flyer).convert('RGB'); a = np.asarray(im).astype(float)/255
r,g,b = a[...,0],a[...,1],a[...,2]
mx, mn = a.max(-1), a.min(-1); s = (mx-mn)/(mx+1e-6)
# preenchimento laranja/amarelo do título: muito saturado e claro
fill = (s>0.62)&(mx>0.62)&(r>=g)&(g>b*1.4)
reg = np.zeros_like(fill); reg[1090:1450, 200:900] = True
fill &= reg
fill = ndi.binary_opening(fill, iterations=1)
lab, n = ndi.label(fill); sizes = ndi.sum(fill, lab, range(1,n+1))
fill = np.isin(lab, 1+np.where(sizes>150)[0])
fill = ndi.binary_closing(fill, iterations=3)
fill = ndi.binary_fill_holes(fill)
m = ndi.binary_dilation(fill, iterations=11)   # inclui contorno creme e marrom
m = ndi.binary_fill_holes(m)
alpha = Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
title = im.copy().convert('RGBA'); title.putalpha(alpha); title.save(f'{out}/titulo.png')
# máscara arredondada da janela
mk = Image.new('L',(X1-X0,Y1-Y0),0); ImageDraw.Draw(mk).rounded_rectangle([0,0,X1-X0-1,Y1-Y0-1],R,fill=255); mk.save(f'{out}/mascara.png')
# fundo: flyer com sombra atrás da janela
bg = im.convert('RGBA'); sh = Image.new('RGBA',im.size,(0,0,0,0))
ImageDraw.Draw(sh).rounded_rectangle([X0-6,Y0+4,X1+6,Y1+14],R+6,fill=(0,0,0,200))
bg = Image.alpha_composite(bg, sh.filter(ImageFilter.GaussianBlur(18))); bg.convert('RGB').save(f'{out}/fundo.png')
# borda
bd = Image.new('RGBA',im.size,(0,0,0,0)); d = ImageDraw.Draw(bd)
d.rounded_rectangle([X0-5,Y0-5,X1+4,Y1+4],R+5,outline=(255,236,200,255),width=5)
d.rounded_rectangle([X0-9,Y0-9,X1+8,Y1+8],R+9,outline=(240,120,20,255),width=4)
bd.save(f'{out}/borda.png')
