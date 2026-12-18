# Exemplo 2: zoom-out de 1 foto -> mosaico de 30.000 fotos que forma "30 MIL"
import numpy as np, subprocess, sys, glob, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
W,H,FPS,DUR=1080,1920,30,10
COLS,ROWS=120,250                 # 30.000 fotos
TW,TH=W/COLS,H/ROWS               # 9 x 7.68 px no zoom final
rng=np.random.default_rng(3)
src=sorted(glob.glob('../celio-chamada4/pagina/v/*.jpg'))+['../teste-jardim/assets/palco-roxo.jpg','../teste-jardim/assets/palco-roxo2.jpg','../teste-jardim/assets/neon.jpg','../agenda/assets/palco-laranja.jpg']
START='../teste-jardim/assets/close-lanternas.jpg'
photos=[Image.open(f).convert('RGB') for f in src]
start_img=Image.open(START).convert('RGB')
ar=TW/TH
def crop(im):
    w,h=im.size
    if w/h>ar: nw=int(h*ar); return im.crop(((w-nw)//2,0,(w-nw)//2+nw,h))
    nh=int(w/ar); return im.crop((0,(h-nh)//2,w,(h-nh)//2+nh))
photos=[crop(p) for p in photos]; start_img=crop(start_img)
# variação: espelhar e brilho -> 4x mais variedade
var=[]
for p in photos:
    for fl in (0,1):
        q=ImageOps.mirror(p) if fl else p
        var.append(q)
NV=len(var)
grid=rng.integers(0,NV,(ROWS,COLS))
C0,R0=60,125
# máscara do texto em resolução da grade
FB='/usr/local/share/fonts/google/BarlowCondensed-Black.ttf'
FM='/usr/local/share/fonts/google/Montserrat%5Bwght%5D.ttf'
def font(p,s):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_name('ExtraBold')
    except Exception: pass
    return f
mk=Image.new('L',(W,H),0); d=ImageDraw.Draw(mk)
d.text((W/2,820),'30',font=font(FB,720),fill=255,anchor='ms')
d.text((W/2,1230),'MIL',font=font(FB,400),fill=255,anchor='ms')
gm=np.array(mk.resize((COLS,ROWS),Image.BOX))/255.0
tint_in=Image.fromarray((gm*255).astype(np.uint8)).resize((W,H),Image.NEAREST)
TIN=np.array(tint_in,np.float32)[...,None]/255
cache={}
def tile(idx,w,h,start=False):
    k=(idx,w,h,start)
    if k not in cache:
        im=start_img if start else var[idx]
        if len(cache)>6000: cache.clear()
        cache[k]=im.resize((w,h),Image.BILINEAR if w<200 else Image.LANCZOS)
    return cache[k]
def ease(x): x=min(max(x,0),1); return x*x*(3-2*x)
fT=font(FB,150); fS=font(FM,52); fC=font(FB,170)
proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
NF=FPS*DUR
ZMAX=W/TW*1.0   # 1 foto ocupa a largura
cx0,cy0=(C0+0.5)*TW,(R0+0.5)*TH
for fi in range(NF):
    t=fi/FPS
    p=ease((t-0.6)/4.4)
    z=math.exp(math.log(ZMAX)*(1-p))
    # câmera: centro da foto inicial -> centro da tela
    cx=cx0+(W/2-cx0)*p; cy=cy0+(H/2-cy0)*p
    frame=Image.new('RGB',(W,H),(10,5,20))
    tw,th=TW*z,TH*z
    c_lo=max(0,int(math.floor(cx/TW-(W/2)/tw))-1); c_hi=min(COLS,int(math.ceil(cx/TW+(W/2)/tw))+1)
    r_lo=max(0,int(math.floor(cy/TH-(H/2)/th))-1); r_hi=min(ROWS,int(math.ceil(cy/TH+(H/2)/th))+1)
    gap=max(0,min(3,tw*0.04)) if tw>12 else 0
    for r in range(r_lo,r_hi):
        y0=(r*TH-cy)*z+H/2; y1=((r+1)*TH-cy)*z+H/2
        iy0,iy1=int(round(y0)),int(round(y1))
        for c in range(c_lo,c_hi):
            x0=(c*TW-cx)*z+W/2; x1=((c+1)*TW-cx)*z+W/2
            ix0,ix1=int(round(x0)),int(round(x1))
            w,h=ix1-ix0-int(gap),iy1-iy0-int(gap)
            if w<1 or h<1: continue
            frame.paste(tile(grid[r,c],w,h,start=(r==R0 and c==C0)),(ix0,iy0))
    a=np.array(frame,np.float32)
    # texto aparece: dentro dourado/brilhante, fora escurece
    k=ease((t-5.0)/1.0)
    if k>0:
        lum=a.mean(-1,keepdims=True)
        gold=np.clip(lum*np.array([1.25,0.95,0.45])+np.array([90,60,0]),0,255)
        dark=a*0.38+np.array([18,6,40])*0.5
        a=a*(1-k)+k*(gold*TIN+dark*(1-TIN))
    img=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    if k>0.3:
        g=img.filter(ImageFilter.GaussianBlur(12))
        img=Image.fromarray(np.clip(np.array(img,np.float32)+np.array(g,np.float32)*0.35*k*TIN,0,255).astype(np.uint8))
    d=ImageDraw.Draw(img)
    # contador de fotos visíveis
    if 0.3<t<5.3:
        vis=min(30000,max(1,int(round((W/tw)*(H/th)))))
        if t<0.9: vis=1
        al=1 if t<5 else (5.3-t)/0.3
        lay=Image.new('RGBA',(W,H),(0,0,0,0)); dl=ImageDraw.Draw(lay)
        dl.text((W/2,330),f'{vis:,}'.replace(',','.'),font=fC,fill=(255,255,255,int(255*al)),anchor='ms',stroke_width=5,stroke_fill=(30,10,60,int(255*al)))
        dl.text((W/2,410),'SEGUIDOR' if vis==1 else 'SEGUIDORES',font=fS,fill=(255,210,90,int(255*al)),anchor='ms',stroke_width=3,stroke_fill=(30,10,60,int(255*al)))
        img=Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')
    if t>6.2:
        a2=ease((t-6.2)/0.5); y0=1480+40*(1-a2)
        lay=Image.new('RGBA',(W,H),(0,0,0,0)); dl=ImageDraw.Draw(lay)
        dl.text((W/2,y0),'SEGUIDORES',font=fT,fill=(255,255,255,int(255*a2)),anchor='ms',stroke_width=4,stroke_fill=(20,5,40,int(255*a2)))
        dl.text((W/2,y0+110),'OBRIGADO, GALERA!',font=fS,fill=(255,210,90,int(255*a2)),anchor='ms',stroke_width=3,stroke_fill=(20,5,40,int(255*a2)))
        dl.text((W/2,1800),'[ LOGO ADEGA ]',font=fS,fill=(255,255,255,int(220*a2)),anchor='ms',stroke_width=3,stroke_fill=(20,5,40,int(255*a2)))
        img=Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')
    proc.stdin.write(img.tobytes())
    if fi%30==0: print(f'{100*fi//NF}%',flush=True)
proc.stdin.close(); proc.wait(); print('100%')
