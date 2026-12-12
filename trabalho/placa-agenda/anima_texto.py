#!/usr/bin/env python3
"""Renderiza só o texto grande (#ud) com fundo transparente e posiciona como no story 4K."""
import subprocess, os, numpy as np
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1640,height:880}},deviceScaleFactor:2}});
await p.goto('http://127.0.0.1:8765/placa.html?d=hoje&so=1');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.locator('#placa').screenshot({{path:'{D}/texto.png',omitBackground:true}});await b.close();}})();"""
srv = subprocess.Popen(['python3','-m','http.server','8765','--bind','127.0.0.1','--directory',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
import time; time.sleep(1)
try: subprocess.run(['node','-e',js],check=True,env={**os.environ,'NODE_PATH':subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip()})
finally: srv.terminate()
K = 2160 / 1932
x0, y0, x1, y1 = [round(v * K) for v in (110, 668, 1822, 1587)]
t = Image.open(f'{D}/texto.png').convert('RGBA').resize((x1 - x0, y1 - y0), Image.LANCZOS)
bb = t.getchannel('A').getbbox()
t.crop(bb).save(f'{D}/texto-hoje.png')
print('pos', x0 + bb[0], y0 + bb[1], 'size', bb[2]-bb[0], bb[3]-bb[1])
