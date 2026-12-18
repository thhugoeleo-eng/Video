# Exemplo 3: cortes de show (provisórios: fotos com movimento) + contador 0 -> 30.000
import numpy as np, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
W,H,FPS,DUR=1080,1920,30,10
V='../celio-chamada4/pagina/v/'
clips=['../teste-jardim/assets/close-lanternas.jpg',V+'IMG_0711.jpg',V+'A001_12121646_C067.jpg',V+'IMG_0712.jpg',
       V+'IMG_0697.jpg','../teste-jardim/assets/palco-roxo.jpg',V+'IMG_0710.jpg',V+'IMG_0716.jpg']
ims=[Image.open(f).convert('RGB').resize((W,H),Image.LANCZOS) for f in clips]
FB='/usr/local/share/fonts/google/BarlowCondensed-Black.ttf'
FM='/usr/local/share/fonts/google/Montserrat%5Bwght%5D.ttf'
def font(p,s):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_name('ExtraBold')
    except Exception: pass
    return f
fC=font(FB,330); fS=font(FM,58); fT=font(FB,150)
def ease(x): x=min(max(x,0),1); return x*x*(3-2*x)
def eout(x): x=min(max(x,0),1); return 1-(1-x)**3
CUT=0.75                   # troca de cena a cada 0,75 s (no final real: no tempo da música)
T_END=6.0                  # contador termina
proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
NF=FPS*DUR
for fi in range(NF):
    t=fi/FPS
    if t<T_END:
        k=int(t/CUT); lt=t-k*CUT; im=ims[k%len(ims)]
        z=1.08+0.10*lt/CUT; dx=(k%2*2-1)*30*lt/CUT
        w,h=int(W*z),int(H*z); big=im.resize((w,h),Image.BILINEAR)
        x0=int((w-W)/2+dx); y0=(h-H)//2
        fr=big.crop((x0,y0,x0+W,y0+H))
        fr=ImageEnhance.Brightness(fr).enhance(0.72)
        if lt<0.06: fr=Image.blend(fr,Image.new('RGB',(W,H),(255,255,255)),0.55*(1-lt/0.06))
    else:
        # fundo final: última cena desfocada e escura
        im=ims[-1].filter(ImageFilter.GaussianBlur(25)); fr=ImageEnhance.Brightness(im).enhance(0.35)
    a=np.array(fr,np.float32)
    yy=np.linspace(0,1,H)[:,None,None]
    a=a*(0.75+0.25*(1-np.abs(yy-0.5)*2))+np.array([25,0,45])*0.25   # vinheta roxa
    img=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    p=eout(t/T_END); n=int(round(30000*p))
    if t<T_END:
        pulse=1+0.04*math.sin(t*14)
        d.text((W/2,1100),f'{n:,}'.replace(',','.'),font=fC,fill=(255,255,255,255),anchor='ms',stroke_width=8,stroke_fill=(30,8,60,255))
        d.text((W/2,1190),'SEGUIDORES',font=fS,fill=(255,205,80,255),anchor='ms',stroke_width=4,stroke_fill=(30,8,60,255))
        # barra de progresso
        d.rounded_rectangle((140,1260,940,1290),15,fill=(255,255,255,70))
        d.rounded_rectangle((140,1260,140+max(30,800*p),1290),15,fill=(255,205,80,255))
    else:
        a2=eout((t-T_END)/0.5); s=0.85+0.15*a2
        f30=font(FB,int(560*s)); fm=font(FB,int(300*s))
        d.text((W/2,900),'30',font=f30,fill=(255,205,80,int(255*a2)),anchor='ms',stroke_width=6,stroke_fill=(30,8,60,int(255*a2)))
        d.text((W/2,1200),'MIL',font=fm,fill=(255,205,80,int(255*a2)),anchor='ms',stroke_width=6,stroke_fill=(30,8,60,int(255*a2)))
        a3=ease((t-T_END-0.4)/0.5)
        d.text((W/2,1400),'SEGUIDORES',font=fT,fill=(255,255,255,int(255*a3)),anchor='ms')
        d.text((W/2,1500),'OBRIGADO, GALERA!',font=fS,fill=(255,205,80,int(255*a3)),anchor='ms')
        d.text((W/2,1800),'[ LOGO ADEGA ]',font=fS,fill=(255,255,255,int(220*a3)),anchor='ms')
    img=Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')
    if t>=T_END and t<T_END+0.12:
        img=Image.blend(img,Image.new('RGB',(W,H),(255,255,255)),0.8*(1-(t-T_END)/0.12))
    proc.stdin.write(img.tobytes())
    if fi%30==0: print(f'{100*fi//NF}%',flush=True)
proc.stdin.close(); proc.wait(); print('100%')
