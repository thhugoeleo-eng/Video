#!/usr/bin/env python3
"""Aplica o visual aprovado das chamadas de Bela Vista sobre compositions/legendas.html
gerado por legendas_chamada.py: paleta laranja/dourado, logo grande no topo, linha de realização,
retângulo só com informações embaixo, legendas pequenas, sem título final e 'BELA VISTA' numa linha.
Uso: python scripts/estilo_belavista.py PASTA_DO_PROJETO"""
import re, sys
p = f'{sys.argv[1]}/compositions/legendas.html'; s = open(p).read()
for a, b in [('rgba(122,15,31,.94), rgba(70,6,16,.96)', 'rgba(58,24,6,.95), rgba(24,10,3,.97)'), ('#3a0710', '#2a1004'), ('#5a0b18', '#4a1c03'),
             ('rgba(200,32,47,.85)', 'rgba(255,138,18,.85)'), ('rgba(200,32,47,.5)', 'rgba(255,138,18,.5)'), ('rgba(200,32,47,.8)', 'rgba(255,138,18,.8)'),
             ('#2a0309', '#2a1004'), ('#4a0711', '#3a1503'), ('rgba(150,40,55,1)', 'rgba(150,70,20,1)'), ('#f3d58f', '#ffc24a'), ('#e9cf8f', '#f1c470')]:
    s = s.replace(a, b)
rep = [
    ('.grupo { position: absolute; left: 0; top: 1150px;', '.grupo { position: absolute; left: 0; top: 1220px;'),
    ('.caixa { display: flex; gap: 34px; padding: 0 30px; font-size: 118px;', '.caixa { display: flex; gap: 18px; padding: 0 30px; font-size: 66px;'),
    ('#faixa { position: absolute; left: 30px; top: 1400px; width: 1020px; height: 400px;', '#faixa { position: absolute; left: 60px; top: 1430px; width: 960px; height: 350px;'),
    ('#fim { position: absolute; left: 0; top: 560px;', '#fim { display: none; position: absolute; left: 0; top: 560px;'),
    ('#faixa .info { position: absolute; left: 395px; top: 34px; width: 610px; }', '#faixa .info { position: absolute; left: 0; top: 30px; width: 960px; text-align: center; }'),
    ('    #faixa .div {', '''    #faixa .logo, #faixa .div { display: none; }
    #realiz { position: absolute; left: 0; top: 165px; width: 1080px; text-align: center; }
    #realiz span { display: inline-block; padding: 8px 26px 6px; border-radius: 40px; background: rgba(20,8,2,.62); font-family: "Oswald"; font-weight: 600; font-size: 34px;
      letter-spacing: 4px; color: #fff8ee; text-shadow: 0 2px 6px rgba(0,0,0,.8); }
    #realiz b { color: #ffc24a; font-weight: 700; }
    #logoTopo { position: absolute; left: 110px; top: 250px; width: 860px; height: 340px;
      -webkit-mask: url("assets/fincape.png") center / contain no-repeat; mask: url("assets/fincape.png") center / contain no-repeat;
      background: linear-gradient(180deg, #fff6dc, #ffc24a 45%, #b8862f); filter: drop-shadow(0 5px 0 #2a1004) drop-shadow(0 0 18px rgba(0,0,0,.6)); }
    #faixa .div {'''),
    ('    <div id="faixa">', '    <div id="realiz"><span>REALIZAÇÃO: <b>RÔMULO BARROS</b> + <b>FINCAPÉ</b></span></div>\n    <div id="logoTopo"></div>\n    <div id="faixa">'),
    ('tl.fromTo("#faixa", { y: 420, opacity: 0 }', 'tl.fromTo("#realiz", { opacity: 0, y: -20 }, { opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }, 0.3);\n      tl.fromTo("#logoTopo", { scale: 0.6, opacity: 0, filter: "blur(10px)" }, { scale: 1, opacity: 1, filter: "blur(0px)", duration: 0.5, ease: "expo.out" }, 0.1);\n      tl.fromTo("#faixa", { y: 420, opacity: 0 }'),
]
for a, b in rep:
    assert s.count(a) == 1, a[:60]; s = s.replace(a, b)
# BELA | VISTA na mesma linha
G = re.compile(r'    <div id="g(\d+)" class="clip grupo" data-start="([\d.]+)" data-duration="([\d.]+)" data-track-index="2"><div class="caixa" id="cx\1">(.*?)</div></div>\n')
while True:
    gs = list(G.finditer(s)); done = True
    for a, b in zip(gs, gs[1:]):
        ta = re.sub(r'<[^>]+>', '', a.group(4)).split(); tb = re.sub(r'<[^>]+>', '', b.group(4)).split()
        if ta and tb and ta[-1] == 'BELA' and tb[0] == 'VISTA':
            ga, gb = a.group(1), b.group(1); n = len(re.findall(r'<span', a.group(4)))
            tv = float(re.search(rf'tl\.set\("#w{gb}_0", {{ className: "ativa" }}, ([\d.]+)\)', s).group(1))
            spans_b = re.findall(rf'<span id="w{gb}_(\d+)">([^<]*)</span>', b.group(4))
            sa, sb, db = float(a.group(2)), float(b.group(2)), float(b.group(3))
            if len(spans_b) > 1:
                t1 = float(re.search(rf'tl\.set\("#w{gb}_1", {{ className: "ativa" }}, ([\d.]+)\)', s).group(1))
            newa = a.group(0).replace('</div></div>\n', f' <span id="w{ga}_{n}">VISTA</span></div></div>\n')
            if len(spans_b) == 1:
                newa = newa.replace(f'data-duration="{a.group(3)}"', f'data-duration="{sb + db - sa:.2f}"'); s = s.replace(b.group(0), '')
                s = re.sub(rf'      tl\.fromTo\("#cx{gb}".*\n', '', s)
            else:
                newa = newa.replace(f'data-duration="{a.group(3)}"', f'data-duration="{t1 - sa:.2f}"')
                rest = re.sub(rf'<span id="w{gb}_0">VISTA</span> ?', '', b.group(4))
                nb = b.group(0).replace(b.group(4), rest).replace(f'data-start="{b.group(2)}" data-duration="{b.group(3)}"', f'data-start="{t1:.2f}" data-duration="{max(sb + db - t1, 0.3):.2f}"')
                s = s.replace(b.group(0), nb)
                s = re.sub(r'(tl\.fromTo\("#cx' + gb + r'".*?\}, )[\d.]+(\);)', lambda m: f'{m.group(1)}{t1:.2f}{m.group(2)}', s)
            s = s.replace(a.group(0), newa)
            s = s.replace(f'tl.set("#w{gb}_0", {{ className: "ativa" }}', f'tl.set("#w{ga}_{n - 1}", {{ className: "" }}, {tv:.2f});\n      tl.set("#w{ga}_{n}", {{ className: "ativa" }}')
            s = s.replace(f'tl.set("#w{gb}_0", {{ className: "" }}', f'tl.set("#w{ga}_{n}", {{ className: "" }}')
            done = False; break
    if done: break
open(p, 'w').write(s); print('ok')
