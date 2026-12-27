"""Capa Rio Verde 30/12 com a foto dos 4 artistas (assets/foto.jpg da placa-agenda) + logo oficial com nomes."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
foto=Image.open('trabalho/placa-agenda/assets/foto.jpg').convert('RGB')
foto=foto.resize((2160,round(foto.height*2160/foto.width)),Image.LANCZOS); W=2160; H=3840; EXT=H-foto.height
ceu=foto.crop((0,0,W,260)).resize((W,EXT+260),Image.BICUBIC).filter(ImageFilter.GaussianBlur(20))
im=Image.new('RGB',(W,H)); im.paste(ceu,(0,0)); im.paste(foto,(0,EXT))
grad=Image.linear_gradient('L').resize((W,300)); im.paste(ceu.crop((0,EXT,W,EXT+300)),(0,EXT),Image.eval(grad,lambda v:255-v))
im=im.convert('RGBA')
# escurece o topo para o texto
g=Image.linear_gradient('L').resize((W,1900)); top=Image.new('RGBA',(W,H),(0,0,0,0)); top.paste(Image.new('RGBA',(W,1900),(15,6,3,255)),(0,0),Image.eval(g,lambda v:int((255-v)*0.62)))
im=Image.alpha_composite(im,top)
F='trabalho/rv30/assets/fonts/'; anton=ImageFont.truetype(F+'anton.woff2',190); osw=ImageFont.truetype(F+'700-normal-80787391b94b.woff2',80); tag=ImageFont.truetype(F+'700-normal-80787391b94b.woff2',92)
d=ImageDraw.Draw(im)
t='QUARTA  ////  30 DE DEZEMBRO'; w=d.textlength(t,font=tag); x=(W-w)/2; y=170
d.rounded_rectangle((x-60,y-18,x+w+60,y+130),75,outline=(255,241,224,255),width=7); d.text((x,y),t,font=tag,fill=(255,241,224,255))
for i,ch in enumerate(t):
    pass
logo=Image.open('trabalho/rv30capa/assets/logo_nomes.png').convert('RGBA'); lw=1820; logo=logo.resize((lw,round(logo.height*lw/logo.width)),Image.LANCZOS)
cor=Image.new('RGBA',logo.size,(255,241,224,255)); cor.putalpha(logo.getchannel('A'))
sh=Image.new('RGBA',logo.size,(0,0,0,0)); sh.putalpha(logo.getchannel('A').point(lambda v:v*0.7)); sh=sh.filter(ImageFilter.GaussianBlur(14))
ly=370; im.alpha_composite(sh,((W-lw)//2+10,ly+14)); im.alpha_composite(cor,((W-lw)//2,ly))
# bloco horário/local sobre a fachada do bar
by=ly+logo.height+60; d=ImageDraw.Draw(im)
pn=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(pn).rounded_rectangle((250,by-50,W-250,by+470),50,fill=(20,8,4,255)); im=Image.alpha_composite(im,pn); d=ImageDraw.Draw(im)
a,b='A PARTIR ','DAS 20H'; w=d.textlength(a+b,font=anton); x=(W-w)/2
d.text((x+8,by+8),a+b,font=anton,fill=(120,20,10,255)); d.text((x,by),a,font=anton,fill=(255,241,224,255)); d.text((x+d.textlength(a,font=anton),by),b,font=anton,fill=(255,200,60,255))
t2='PONTO DOS AMIGOS · RIO VERDE - MS'; w=d.textlength(t2,font=osw); x=(W-w)/2; y2=by+275
d.rounded_rectangle((x-50,y2-12,x+w+50,y2+108),20,fill=(208,32,27,255)); d.text((x,y2),t2,font=osw,fill=(255,255,255,255))
im.convert('RGB').save('final/fincape-capa-reels-rioverde30-grupo.jpg',quality=95); print('by',by)
