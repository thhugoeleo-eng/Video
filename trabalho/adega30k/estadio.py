# 30.000 pessoas entrando em um estádio (1080x1920, 30fps, 30s)
# uso: python3 estadio.py saida.mp4   |  python3 estadio.py teste 3 10 21 27   (gera PNGs)
import numpy as np, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS,DUR=1080,1920,30,30
N=30000
rng=np.random.default_rng(11)
FB='/usr/local/share/fonts/google/BarlowCondensed-Black.ttf'
FM='/usr/local/share/fonts/google/Montserrat%5Bwght%5D.ttf'
def font(p,s):
    f=ImageFont.truetype(p,s)
    try: f.set_variation_by_name('ExtraBold')
    except Exception: pass
    return f
def ease(x): x=np.clip(x,0,1); return x*x*(3-2*x)
TILT=math.radians(38); CO,SI=math.cos(TILT),math.sin(TILT)
# estádio (mundo, px): eixo longo vertical
AX0,AY0=250,365      # borda interna da arquibancada
AX1,AY1=480,610      # borda externa
ZT=120               # altura da última fileira
FX,FY=170,265        # meio-campo (meia largura/altura)
ROWS=46
# --- assentos em fileiras
rows_u=(np.arange(ROWS)+0.5)/ROWS
per=np.array([math.pi*(3*(a+b)-math.sqrt((3*a+b)*(a+3*b))) for a,b in zip(AX0+rows_u*(AX1-AX0),AY0+rows_u*(AY1-AY0))])
nseat=np.round(per/per.sum()*N).astype(int); nseat[-1]+=N-nseat.sum()
GATES=np.radians([0,30,60,90,120,150,180])   # +Y = baixo da tela
su=[];sp=[]
for i,n in enumerate(nseat):
    # corredores/escadas: pula 12 faixas estreitas
    ph=np.linspace(0,2*np.pi,int(n*1.06),endpoint=False)
    aisle=np.abs(((ph*12/(2*np.pi))%1)-0.5)<0.03
    ph=ph[~aisle][:n]
    if len(ph)<n: ph=np.concatenate([ph,rng.uniform(0,2*np.pi,n-len(ph))])
    su.append(np.full(n,rows_u[i])); sp.append(ph+rng.normal(0,0.002,n))
su=np.concatenate(su); sp=np.concatenate(sp)
def ell(u,ph,z=None):
    ax=AX0+u*(AX1-AX0); ay=AY0+u*(AY1-AY0)
    return ax*np.cos(ph),ay*np.sin(ph),(u*ZT if z is None else z)
SX,SY,SZ=ell(su,sp)
# portão mais próximo (lado de cima usa portões 0° e 180°)
phm=np.mod(sp,2*np.pi)
d=np.abs(((phm[:,None]-GATES[None,:]+np.pi)%(2*np.pi))-np.pi)
g=np.argmin(d,1); GA=GATES[g]
# caminho: P0 rua -> P1 portão (chão) -> P2 topo no portão -> arco no anel externo -> P4 assento
OUT=1.0
gx,gy=AX1*np.cos(GA),AY1*np.sin(GA)
nx,ny=np.cos(GA)/AX1,np.sin(GA)/AY1; nn=np.hypot(nx,ny); nx/=nn; ny/=nn
dist0=rng.uniform(260,1100,N); lat=rng.normal(0,1,N)*(18+dist0*0.06)
P0x=gx+nx*dist0-ny*lat; P0y=gy+ny*dist0+nx*lat
P1x=gx+nx*14+rng.normal(0,4,N); P1y=gy+ny*14+rng.normal(0,4,N)
# arco: menor caminho angular
dphi=((sp-GA+np.pi)%(2*np.pi))-np.pi
Rarc=(AX1+AY1)/2
L0=np.hypot(P1x-P0x,P1y-P0y); L1=ZT*0.9; L2=np.abs(dphi)*Rarc*0.97; L3=(1-su)*(AY1-AY0)*1.05+20
V=rng.uniform(150,210,N)
travel=(L0+L1+L2+L3)/V
# chegada: começa devagar, enche, acaba ~21 s
r=rng.random(N)
ts=2.0+ (r**0.8)*16.5
ts=np.minimum(ts,21.0-travel); ts=np.maximum(ts,1.0)
tgate=ts+L0/V
order_gate=np.sort(tgate)
skin=np.array([[255,214,170],[230,180,135],[190,140,100],[140,95,65],[100,70,50]])[rng.integers(0,5,N)].astype(np.float32)
cloth=np.array([[220,40,60],[40,110,220],[250,250,250],[35,35,45],[240,180,30],[130,70,210],[30,160,90],[230,100,30],[250,250,250]])[rng.integers(0,9,N)].astype(np.float32)
phone=rng.random(N)<0.35; ph_off=rng.uniform(0,6.28,N)
def pos(t):
    dd=np.clip((t-ts)*V,0,None)
    x=P0x.copy(); y=P0y.copy(); z=np.zeros(N)
    a=np.clip(dd/L0,0,1); x=P0x+(P1x-P0x)*a; y=P0y+(P1y-P0y)*a
    s1=np.clip((dd-L0)/L1,0,1)
    m=s1>0
    x=np.where(m,P1x+(gx-P1x)*s1,x); y=np.where(m,P1y+(gy-P1y)*s1,y); z=np.where(m,s1*ZT,z)
    s2=np.clip((dd-L0-L1)/np.maximum(L2,1e-3),0,1); m=(dd>L0+L1)
    ang=GA+dphi*s2
    ax,ay,_=ell(1.0,ang,0)
    x=np.where(m,ax*0.995,x); y=np.where(m,ay*0.995,y); z=np.where(m,ZT,z)
    s3=np.clip((dd-L0-L1-L2)/L3,0,1); m=(dd>L0+L1+L2)
    rx,ry,_=ell(1-(1-su)*s3,sp,0); rz=ZT-(1-su)*s3*ZT
    x=np.where(m,rx,x); y=np.where(m,ry,y); z=np.where(m,rz,z)
    seated=s3>=1
    moving=(dd>0)&~seated
    climbing=(s1>0)&(s1<1)&~(dd>L0+L1)
    return x,y,z,seated,moving,(dd>0)&~climbing
# --- sprites
def sprite(s):
    h=int(round(s*1.5)); w=s; m=np.zeros((h,w),np.uint8)
    yy,xx=np.mgrid[0:h,0:w]; r=s*0.3; cx=(w-1)/2; cy=r+0.3
    m[((xx-cx)**2+(yy-cy)**2)<=r*r+0.25]=1
    m[(yy>=cy+r*0.8)&(np.abs(xx-cx)<=w/2)]=2
    return m
SIZES=[3,4,5,6,7]
OFF=[]
for s in SIZES:
    m=sprite(s); ys,xs=np.nonzero(m); h,w=m.shape; OFF.append((ys-h+1,xs-w//2,m[ys,xs]))
def cam(t):
    p=float(ease((t-0.5)/19.5)); q=float(ease((t-22.5)/5))
    S=0.70+0.30*p-0.06*q
    cy=1010+120*(1-p)+30*q
    return S,cy
def proj(x,y,z,S,cy): return W/2+x*S, cy+(y*CO-z*SI)*S
# --- textura do campo (mundo) com "30 MIL"
FW,FH=2*FX,2*FY
def field_tex(glow):
    im=Image.new('RGB',(FW*2,FH*2),(40,120,50)); d=ImageDraw.Draw(im)
    for i in range(12):
        if i%2: d.rectangle((0,i*FH*2//12,FW*2,(i+1)*FH*2//12),fill=(46,134,58))
    L=(235,245,235); w=4
    d.rectangle((14,14,FW*2-14,FH*2-14),outline=L,width=w); d.line((14,FH,FW*2-14,FH),fill=L,width=w)
    d.ellipse((FW-90,FH-90,FW+90,FH+90),outline=L,width=w)
    for y0,s in [(14,1),(FH*2-14,-1)]:
        d.rectangle((FW-150,min(y0,y0+s*130),FW+150,max(y0,y0+s*130)),outline=L,width=w)
        d.rectangle((FW-70,min(y0,y0+s*50),FW+70,max(y0,y0+s*50)),outline=L,width=w)
    if glow>0:
        t=Image.new('L',im.size,0); dt=ImageDraw.Draw(t)
        dt.text((FW,FH+20),'30',font=font(FB,640),fill=255,anchor='ms')
        dt.text((FW,FH+380),'MIL',font=font(FB,380),fill=255,anchor='ms')
        sh=t.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(4))
        im=Image.composite(Image.new('RGB',im.size,(20,40,20)),im,sh.point(lambda v:int(v*0.8*glow)))
        g2=np.array(t.filter(ImageFilter.GaussianBlur(22)),np.float32)
        a=np.array(im,np.float32)+g2[...,None]*np.array([0.6,0.45,0.1])*glow*0.5
        im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
        im=Image.composite(Image.new('RGB',im.size,(255,196,40)),im,t.point(lambda v:int(v*glow)))
    return im
FT0=field_tex(0)
FTG={}
def background(t,S,cy,lights):
    img=Image.new('RGB',(W,H),(0,0,0)); a=np.zeros((H,W,3),np.float32)
    yy=np.linspace(0,1,H)[:,None]
    a[...]=np.stack([8+14*yy,10+12*yy,24+16*yy],-1)
    img=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(img,'RGBA')
    ph=np.linspace(0,2*np.pi,240)
    def poly(u,z): x,y,_=ell(u,ph,0); X,Y=proj(x,y,z,S,cy); return list(zip(X,Y))
    def ring(ax,ay,z): X,Y=proj(ax*np.cos(ph),ay*np.sin(ph),z,S,cy); return list(zip(X,Y))
    # ruas de acesso (iluminadas)
    for ga in GATES:
        gx_,gy_=AX1*math.cos(ga),AY1*math.sin(ga)
        nx_,ny_=math.cos(ga)/AX1,math.sin(ga)/AY1; n_=math.hypot(nx_,ny_); nx_/=n_; ny_/=n_
        pts=[]
        for dd,wd in [(0,30),(1200,110)]:
            for sgn in (1,-1):
                pts.append((gx_+nx_*dd-ny_*wd*sgn, gy_+ny_*dd+nx_*wd*sgn))
        pts=[pts[0],pts[2],pts[3],pts[1]]
        X,Y=proj(np.array([p[0] for p in pts]),np.array([p[1] for p in pts]),0,S,cy)
        d.polygon(list(zip(X,Y)),fill=(52,50,64,255))
    # chão ao redor do estádio
    d.polygon(ring(AX1+70,AY1+70,0),fill=(44,42,56,255))
    # fachada (lado de baixo visível): faixa entre chão e topo
    X0,Y0=proj(AX1*np.cos(ph),AY1*np.sin(ph),0,S,cy); X1,Y1=proj(AX1*np.cos(ph),AY1*np.sin(ph),ZT+12,S,cy)
    for i in range(len(ph)-1):
        if math.sin(ph[i])>-0.1:
            sh=int(70+40*math.cos(ph[i]-1.2))
            d.polygon([(X0[i],Y0[i]),(X0[i+1],Y0[i+1]),(X1[i+1],Y1[i+1]),(X1[i],Y1[i])],fill=(sh,sh-8,sh+20,255))
    # janelas/arcos iluminados na fachada
    for k in range(0,240,6):
        if math.sin(ph[k])>0.05:
            xa,ya=proj(AX1*math.cos(ph[k]),AY1*math.sin(ph[k]),ZT*0.45,S,cy)
            d.rectangle((xa-2*S,ya-10*S,xa+2*S,ya+4*S),fill=(255,210,120,int(120+100*lights)))
    # arquibancada: fileiras de fora pra dentro
    for i in range(ROWS,-1,-1):
        u=i/ROWS; c=int(62+18*(i%2)+20*lights)
        d.polygon(poly(u,u*ZT+ (8 if i==ROWS else 0)),fill=(c,c-6,c+14,255))
    # gramado ao redor + campo (textura)
    d.polygon(poly(0,0),fill=(30,92,40,255))
    return img
def paste_field(img,S,cy,glowk):
    key=round(glowk,2)
    if key not in FTG:
        if len(FTG)>40: FTG.clear()
        FTG[key]=field_tex(key) if key>0 else FT0
    tex=FTG[key]
    # afim: textura (2x) -> tela
    sx=(2*FX*S)/tex.size[0]; sy=(2*FY*S*CO)/tex.size[1]
    X0,Y0=proj(-FX,-FY,0,S,cy)
    w=int(round(tex.size[0]*sx)); h=int(round(tex.size[1]*sy))
    t2=tex.resize((w,h),Image.BILINEAR)
    img.paste(t2,(int(round(X0)),int(round(Y0))))
def floodlights(img,S,cy,lights,t):
    if lights<=0: return img
    a=np.array(img,np.float32)
    ov=Image.new('L',(W,H),0); d=ImageDraw.Draw(ov)
    pts=[]
    for ang in [math.radians(v) for v in (35,145,215,325)]:
        x,y,_=ell(1.06,ang,0); X,Y=proj(np.array(x),np.array(y),ZT+170,S,cy); pts.append((float(X),float(Y)))
        r=40*S; d.ellipse((X-r,Y-r,X+r,Y+r),fill=255)
    g=np.array(ov.filter(ImageFilter.GaussianBlur(45*S)),np.float32)/255
    g2=np.array(ov.filter(ImageFilter.GaussianBlur(8)),np.float32)/255
    a+= (g*170+g2*255)[...,None]*np.array([1,0.97,0.88])*lights
    # luz geral sobre o campo/arquibancada
    yy,xx=np.mgrid[0:H:8,0:W:8]
    X0,Y0=proj(0,0,0,S,cy)
    e=np.exp(-(((xx-X0)/(560*S))**2+((yy-Y0)/(520*S))**2))
    e=np.kron(e,np.ones((8,8)))[:H,:W]
    a*= (1+0.22*e*lights)[...,None]
    img=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    d=ImageDraw.Draw(img)
    for X,Y in pts:  # torres
        x2,y2=X,Y+170*SI*S
        d.line((X,Y,x2,y2),fill=(90,90,100),width=max(2,int(4*S)))
    return img
fC=font(FB,190); fS=font(FM,46); fT=font(FB,140); fH=font(FB,96)
def draw_people(a,t,S,cy):
    x,y,z,seated,moving,on=pos(t)
    X,Y=proj(x,y,z,S,cy)
    bob=np.where(moving,np.abs(np.sin(t*10+ph_off))*1.6,0)
    Y=Y-bob
    size=np.full(N,4.0*S/0.85)
    sci=np.clip(np.searchsorted(SIZES,size),0,len(SIZES)-1)
    col_c=cloth.copy(); col_s=skin
    vis=np.nonzero(on)[0]
    vis=vis[np.argsort(Y[vis])]
    for k in range(len(SIZES)):
        sel=vis[sci[vis]==k]
        if not len(sel): continue
        dy,dx,v=OFF[k]
        XX=(X[sel,None]+dx[None]).astype(int); YY=(Y[sel,None]+dy[None]).astype(int)
        C=np.where((v==1)[None,:,None],col_s[sel][:,None],col_c[sel][:,None])
        ok=(XX>=0)&(XX<W)&(YY>=0)&(YY<H)
        a[YY[ok],XX[ok]]=C[ok]
    return X,Y,seated
def frame(fi):
    t=fi/FPS
    S,cy=cam(t)
    lights=float(ease((t-0.4)/1.2))*(0.85+0.15*(1 if t>1.6 else (np.sin(t*40)>0)))
    img=background(t,S,cy,lights)
    glowk=float(ease((t-21.3)/1.2))
    paste_field(img,S,cy,glowk)
    a=np.array(img,np.float32)
    X,Y,seated=draw_people(a,t,S,cy)
    # lanternas dos celulares no final
    pk=float(ease((t-22.0)/1.0))
    if pk>0:
        sel=np.nonzero(phone&seated)[0]
        tw=0.5+0.5*np.sin(t*5+ph_off[sel]*3)
        sel=sel[tw>0.35]
        XX=X[sel].astype(int); YY=(Y[sel]-5*S).astype(int)
        ok=(XX>=1)&(XX<W-1)&(YY>=1)&(YY<H-1)
        for ddx,ddy in [(0,0),(1,0),(0,1),(1,1)]:
            a[YY[ok]+ddy,XX[ok]+ddx]=a[YY[ok]+ddy,XX[ok]+ddx]*(1-pk)+np.array([255,255,235])*pk
    img=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    img=floodlights(img,S,cy,lights,t)
    if pk>0:
        g=img.filter(ImageFilter.GaussianBlur(6))
        img=Image.fromarray(np.clip(np.array(img,np.float32)+np.array(g,np.float32)*0.12*pk,0,255).astype(np.uint8))
    # textos
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    def txt(xy,s,f,col,al,sw=5):
        d.text(xy,s,font=f,fill=col+(int(255*al),),anchor='ms',stroke_width=sw,stroke_fill=(15,6,35,int(255*al)))
    if t<4.2:
        al=float(ease(t/0.5))*float(ease((4.2-t)/0.4))
        txt((W/2,250),'COMO SERIA',fH,(255,255,255),al)
        txt((W/2,350),'30 MIL PESSOAS',fH,(255,205,80),al)
        txt((W/2,440),'ENTRANDO NUM ESTÁDIO?',fS,(255,255,255),al,4)
    if 3.8<t<23.2:
        n=int(np.searchsorted(order_gate,t))
        if t>=21.0: n=N
        al=float(ease((t-3.8)/0.4))*float(ease((23.2-t)/0.4))
        txt((W/2,330),f'{n:,}'.replace(',','.'),fC,(255,255,255),al,6)
        txt((W/2,410),'PESSOAS',fS,(255,205,80),al,4)
    if t>22.6:
        al=float(ease((t-22.6)/0.6))
        txt((W/2,330),'ESTÁDIO LOTADO!',fT,(255,255,255),al,6)
        txt((W/2,1640),'30 MIL SEGUIDORES',fH,(255,205,80),float(ease((t-23.3)/0.6)))
        txt((W/2,1720),'OBRIGADO, GALERA!',fS,(255,255,255),float(ease((t-23.8)/0.6)),4)
        txt((W/2,1830),'[ LOGO ADEGA ]',fS,(255,255,255),float(ease((t-24.3)/0.6))*0.85,4)
    img=Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')
    if 21.0<=t<21.15:  # flash no 30.000
        img=Image.blend(img,Image.new('RGB',(W,H),(255,255,255)),0.5*(1-(t-21.0)/0.15))
    return img
if sys.argv[1]=='teste':
    for s in sys.argv[2:]:
        frame(int(float(s)*FPS)).save(f'chk/est_{s}.png')
    sys.exit()
proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
    '-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
NF=FPS*DUR; last=-1
for fi in range(NF):
    proc.stdin.write(frame(fi).tobytes())
    p=100*fi//NF
    if p//5!=last: last=p//5; print(f'PROGRESSO {p}%',flush=True)
proc.stdin.close(); proc.wait(); print('PROGRESSO 100% FIM',flush=True)
