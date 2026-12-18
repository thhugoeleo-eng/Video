# Exemplo 1: 30.000 pessoas animadas formam "30 MIL" (1080x1920, 30fps)
import numpy as np, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS,DUR=1080,1920,30,10
N=30000
rng=np.random.default_rng(7)
FB='/usr/local/share/fonts/google/BarlowCondensed-Black.ttf'
FM='/usr/local/share/fonts/google/Montserrat%5Bwght%5D.ttf'
def font(p,s):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_name('ExtraBold')
    except Exception: pass
    return f

# --- sprites de pessoa (cabeça + ombros) em várias escalas
def sprite(s):
    h=int(round(s*1.5)); w=s
    m=np.zeros((h,w),np.uint8)  # 1=pele, 2=roupa
    yy,xx=np.mgrid[0:h,0:w]
    r=s*0.27; cx=(w-1)/2; cy=r+0.5
    m[((xx-cx)**2+(yy-cy)**2)<=r*r]=1
    body=(yy>=cy+r*0.9)&(((xx-cx)/(w/2))**2+((yy-h)/(h-cy-r*0.6))**2<=1.0)
    m[body]=2
    return m
SIZES=[4,5,6,8,10,13,16,20]
SPR=[sprite(s) for s in SIZES]
OFF=[]
for m in SPR:
    ys,xs=np.nonzero(m); h,w=m.shape
    OFF.append((ys-h+1,xs-w//2,m[ys,xs]))  # âncora nos pés/centro

# --- fase multidão: perspectiva (longe = em cima, pequeno)
t=rng.random(N)**0.55            # mais gente longe
cy=820+t*1180                     # y dos pés
scale=0.18+0.82*((cy-820)/1100)**1.6
cx=rng.uniform(-30,W+30,N)
sz_crowd=4+scale*16
# --- fase texto: amostra pixels da máscara "30 / MIL"
mask=Image.new('L',(W,H),0); d=ImageDraw.Draw(mask)
f1=font(FB,720); f2=font(FB,400)
d.text((W/2,820),'30',font=f1,fill=255,anchor='ms')
d.text((W/2,1230),'MIL',font=f2,fill=255,anchor='ms')
ys,xs=np.nonzero(np.array(mask)>128)
idx=rng.choice(len(xs),N,replace=len(xs)<N)
tx=xs[idx]+rng.uniform(-1,1,N); ty=ys[idx]+6
o=np.argsort(ty); tx,ty=tx[o],ty[o]
# casar multidão->texto por ordem vertical (fica natural)
oc=np.argsort(cy); px0=np.empty(N); py0=np.empty(N); s0=np.empty(N)
px0[oc]=cx[oc]; py0[oc]=cy[oc]
TX=np.empty(N); TY=np.empty(N); TX[oc]=tx; TY[oc]=ty
skin=np.array([[255,214,170],[230,180,135],[190,140,100],[140,95,65],[100,70,50]])[rng.integers(0,5,N)]
cloth=np.array([[220,40,60],[40,110,220],[250,250,250],[30,30,40],[240,180,30],[120,60,200],[30,160,90],[230,100,30]])[rng.integers(0,8,N)]
gold=np.array([255,196,60]); gold2=np.array([255,236,160])
phone=rng.random(N)<0.06
delay=rng.uniform(0,0.9,N)
appear=(1-(cy-820)/1100)*1.6 + rng.uniform(0,0.4,N)   # fundo aparece primeiro? não: frente primeiro
appear=((cy-820)/1100)[::1]; appear=(1-appear)*1.8+rng.uniform(0,0.3,N)

def ease(x): x=np.clip(x,0,1); return x*x*(3-2*x)

# fundo: palco roxo + feixes de luz
def background(tt):
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    bg=np.zeros((H,W,3),np.float32)
    g=np.clip(1-yy/H,0,1)
    bg[...]= np.stack([18+30*g,6+8*g,40+60*g],-1)
    for i,(x0,col) in enumerate([(150,(160,80,255)),(540,(255,190,70)),(930,(160,80,255))]):
        ang=np.sin(tt*1.3+i*2.1)*0.35
        dx=xx-(x0); dy=yy+50
        a=np.arctan2(dx,dy)-ang
        beam=np.exp(-(a/0.09)**2)*np.clip(1-yy/1500,0,1)*0.55
        bg+=beam[...,None]*np.array(col,np.float32)
    return np.clip(bg,0,255)
BGS={}
fT=font(FB,150); fS=font(FM,52); fC=font(FB,200)
proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
NF=FPS*DUR
for fi in range(NF):
    tt=fi/FPS
    key=fi%60
    frame=background(tt)
    # morph 3.2s -> 5.6s (escalonado)
    m=ease((tt-3.2-delay)/1.5)
    x=px0+(TX-px0)*m - np.sin(m*np.pi)*60*np.sign(TX-px0)*0
    y=py0+(TY-py0)*m - np.sin(m*np.pi)*180
    size=sz_crowd*(1-m)+6.5*m
    vis=ease((tt-appear*0.0- (appear/1.8)*2.2)/0.25) if tt<3.2 else np.ones(N)
    bob=np.where(m<1,np.abs(np.sin(tt*9+cx*0.05))*3*(1-m),0)
    y=y-bob
    col_c=cloth*(1-m[:,None])+gold*m[:,None]
    col_s=skin*(1-m[:,None])+gold2*m[:,None]
    # brilho cintilante no texto
    if tt>5.6:
        tw=0.85+0.15*np.sin(tt*6+TX*0.03+TY*0.02)
        col_c=col_c*tw[:,None]; col_s=col_s*tw[:,None]
    order=np.argsort(y)
    sci=np.clip(np.searchsorted(SIZES,size),0,len(SIZES)-1)
    on=vis>0.5
    out=frame
    for k in range(len(SIZES)):
        sel=order[(sci[order]==k)&on[order]]
        if not len(sel): continue
        dy,dx,v=OFF[k]
        X=(x[sel,None]+dx[None]).astype(int); Y=(y[sel,None]+dy[None]).astype(int)
        C=np.where((v==1)[None,:,None],col_s[sel][:,None],col_c[sel][:,None])
        ok=(X>=0)&(X<W)&(Y>=0)&(Y<H)
        out[Y[ok],X[ok]]=C[ok]
    # luz de celular
    ph=np.nonzero(phone&on&(m<0.5))[0]
    if len(ph):
        X=x[ph].astype(int); Y=(y[ph]-size[ph]*1.9).astype(int)
        ok=(X>=1)&(X<W-1)&(Y>=1)&(Y<H-1)
        for ddx,ddy in [(0,0),(1,0),(0,1),(1,1)]:
            out[Y[ok]+ddy,X[ok]+ddx]=(255,255,240)
    img=Image.fromarray(out.astype(np.uint8))
    # glow leve
    if tt>5:
        g=img.filter(ImageFilter.GaussianBlur(14))
        img=Image.fromarray(np.clip(np.array(img,np.float32)+np.array(g,np.float32)*0.45*min(1,(tt-5)/0.6),0,255).astype(np.uint8))
    d=ImageDraw.Draw(img)
    if tt<3.4:
        c=int(30000*ease(tt/3.0)); a=int(255*min(1,(3.4-tt)/0.3))
        txt=f'{c:,}'.replace(',','.')
        d.text((W/2,420),txt,font=fC,fill=(255,255,255),anchor='ms',stroke_width=4,stroke_fill=(40,10,70))
        d.text((W/2,500),'PESSOAS',font=fS,fill=(255,210,90),anchor='ms')
    if tt>6.0:
        a=ease((tt-6.0)/0.5)
        y0=1480+40*(1-a)
        lay=Image.new('RGBA',(W,H),(0,0,0,0)); dl=ImageDraw.Draw(lay)
        dl.text((W/2,y0),'SEGUIDORES',font=fT,fill=(255,255,255,int(255*a)),anchor='ms')
        dl.text((W/2,y0+110),'OBRIGADO, GALERA!',font=fS,fill=(255,210,90,int(255*a)),anchor='ms')
        dl.text((W/2,1800),'[ LOGO ADEGA ]',font=fS,fill=(255,255,255,int(200*a)),anchor='ms')
        img=Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')
    proc.stdin.write(img.tobytes())
    if fi%30==0: print(f'{100*fi//NF}%',flush=True)
proc.stdin.close(); proc.wait(); print('100%')
