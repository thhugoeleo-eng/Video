#!/usr/bin/env python3
"""Coloca a faixa de endereço no pé de uma imagem de story 2160x3840. Uso: endereco.py ENTRADA SAIDA"""
import subprocess, os, sys
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
import urllib.parse
QS = urllib.parse.urlencode({k: v for k, v in zip(['a', 'c'], sys.argv[4:6])})
js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:880,height:400}},deviceScaleFactor:2}});
await p.goto('http://127.0.0.1:8766/endereco.html?{QS}');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.locator('#end').screenshot({{path:'{D}/endereco.png',omitBackground:true}});await b.close();}})();"""
srv = subprocess.Popen(['python3','-m','http.server','8766','--bind','127.0.0.1','--directory',D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
import time; time.sleep(1)
try: subprocess.run(['node','-e',js],check=True,env={**os.environ,'NODE_PATH':subprocess.run(['npm','root','-g'],capture_output=True,text=True).stdout.strip()})
finally: srv.terminate()
im = Image.open(sys.argv[1]).convert('RGBA'); e = Image.open(f'{D}/endereco.png').convert('RGBA')
y = int(sys.argv[3]) if len(sys.argv) > 3 else 3680 - e.height
x = (im.width - e.width) // 2
im.alpha_composite(e, (x, y)); im.convert('RGB').save(sys.argv[2]); print('ok', y, e.size)
