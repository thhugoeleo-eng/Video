"""Capa do reels Rio Verde 30/12: quadro 9.4 s do vídeo 4K + bloco com horário e local."""
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# base: snapshot 4K do projeto trabalho/rv30capa (logo oficial com nomes, sem a linha de nomes) em 9.4 s
B='/tmp/capa_base.png'
subprocess.run(['node','.agents/skills/hyperframes/scripts/plugin-cli.mjs','snapshot','trabalho/rv30capa','--at','9.4','--no-end','--zoom','0,0,1080,1920','--zoom-scale','2','-o','/tmp/capa_snap'],check=True,capture_output=True)
B='/tmp/capa_snap/frame-00-at-9.4s.png'
im=Image.open(B).convert('RGBA'); W,H=im.size
F='trabalho/rv30/assets/fonts/'
anton=ImageFont.truetype(F+'anton.woff2',190); osw=ImageFont.truetype(F+'700-normal-80787391b94b.woff2',78)
sh=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(sh)
def centro(dr,y,t,f,fill):
    w=dr.textlength(t,font=f); dr.text(((W-w)/2,y),t,font=f,fill=fill)
y1=2930
# sombra suave atrás do texto
d.rounded_rectangle((260,y1-40,W-260,y1+420),60,fill=(20,8,4,150)); sh=sh.filter(ImageFilter.GaussianBlur(40))
im=Image.alpha_composite(im,sh); d=ImageDraw.Draw(im)
t1a,t1b='A PARTIR ','DAS 20H'; w=d.textlength(t1a+t1b,font=anton); x=(W-w)/2
d.text((x+8,y1+8),t1a+t1b,font=anton,fill=(42,18,8,255)); d.text((x,y1),t1a,font=anton,fill=(255,241,224,255)); d.text((x+d.textlength(t1a,font=anton),y1),t1b,font=anton,fill=(255,200,60,255))
t2='PONTO DOS AMIGOS · RIO VERDE - MS'; w=d.textlength(t2,font=osw); x=(W-w)/2; y2=y1+250
d.rounded_rectangle((x-50,y2-14,x+w+50,y2+104),20,fill=(208,32,27,255)); d.text((x,y2),t2,font=osw,fill=(255,255,255,255))
im.convert('RGB').save('final/fincape-capa-reels-rioverde30.jpg',quality=95)
