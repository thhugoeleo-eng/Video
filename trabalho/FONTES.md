# Fontes e pontos de corte

Originais grandes ficam no Google Drive (não cabem no git). Aqui ficam o ID de cada original e os cortes exatos, para remontar qualquer vídeo.
Para baixar: `curl -sL "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t" -o arquivo`

## Originais

| Original | Drive ID | Onde salvar | Obs. |
|---|---|---|---|
| DUBLÊ DE SOLTEIRA - THIAGO & VINICIUS [VIDEOCLIPE-OFICIAL] 2.mp4 (2,2 GB, 3840x2160, 176,5 s) | 1Mejq59cG9Gkgld5Ed6ZqW1HKS1vHnRcG | bruto/duble/duble_de_solteira.mp4 | nunca commitar |
| THIAGO & VINICIUS.mp4 (show, 94,6 s, 4K) | 1Nf6XuaRObbJRyphyaSKX5Y1ysS7QAEDm | bruto/tv/tv.mp4 | |
| JMV "clipe antigo" (Alguns Defeitos, recorte vertical 30 s com áudio) | já no repo | trabalho/violada-revelacao/assets/clipe_antigo.mp4 | o clipe completo do JMV usado no line-up de 14/12 NÃO está no Drive |
| T&V "É hoje" (IMG_7165.MOV) | 1kuJBln08Wr0OP6aRq5mTCRQg29E_4wv6 | | |
| T&V "É amanhã" (IMG_7164.mov) | 1DeQ5tIDWtZLA7AJGvs7UgjbFrNtErAhk | | |
| MidiaKit JMV (pasta) | 1cs2EMrBTFdZSke8hF7xP7UPQjvWtDPDh | | Alguns Defeitos / Estado Terminal (Da Nossa Moda) etc. |

## Cortes

### Line-up (violada-lineup, 14/12) e Programação (violada-programacao)
- `lineup_v.mp4` = `clips_tr.mp4` (31,07 s, 1080x1920, janela do clipe em y 460–1591):
  - 0–16,40 s: Dublê de Solteira **34,80 → 51,20 s** (recorte 2061x2160, x variando por plano), áudio do mesmo trecho.
  - 16,40–31,07 s: JMV, clipe antigo completo (fonte perdida).
- Programação usa `clips_tr.mp4` a partir de 8,43 s (T&V = Dublê 43,23 → 50,86 s).

### Line-up Story (violada-lineup-story, 26/12) → final/Violada Line-up Story.mp4
- `story_v.mp4` (30,4 s): 
  - 0–14,0 s: clipe_antigo.mp4 **0,0 → 14,0 s**, crop 1080x1132 em y=394, colocado em y=460.
  - 14,0–30,4 s: lineup_v.mp4 0 → 16,4 s (= Dublê 34,80 → 51,20 s).
- `story_a.m4a` (42,5 s, commitado): clipe_antigo áudio 0 → 14,0 s + Dublê áudio **34,80 → 63,30 s** (loudnorm -14 LUFS cada, fade-out final 1,5 s).
- Cenas: JMV 0–14 · T&V 14–30,4 · DJs (After) 30,4–35,03 · arte final 35,03–42,49.

### Story É Hoje (violada-programacao-story, 26/12) → final/Violada Story É Hoje.mp4  ← versão aprovada de base
Referência de sincronia: render aprovado `bruto/renders/programacao_violada_final.mp4` (enviado pelo usuário; 720x1280, 35,3 s).
Offsets medidos por correlação de áudio com esse render (precisão 1 ms):
- clips_tr T&V: vídeo t ↔ Dublê áudio **t + 34,600**  (o 34,80 usado antes estava 0,2 s fora)
- clips_tr JMV: vídeo t ↔ clipe_antigo áudio **t − 15,204**
Cortes (30 fps):
- 0–12,567 s JMV: clips_tr frames 509–885 (16,967 → 29,533 s); áudio clipe_antigo **1,763 → 14,330 s** (depois do "alô Rio Preto", até "...por nada"; BPM ~110).
- 12,567–28,5 s T&V: clips_tr frames 0–477 (0 → 15,933 s); áudio Dublê **34,600 → 50,533 s**, continua até 59,66 sob DJs e arte final, fade-out 1,4 s no fim (BPM ~117).
- 28,5–33,13 s DJs subindo (AFTER, djs.html).
- 33,13–37,63 s arte final (fim.html), data com 19H.
- Janela do clipe: crop 1080x1132 em y=460, escala 1,2 (1296x1358) → crop 1080x1358, posicionada em y=300. Frame 810 (preto de 1 quadro) substituído pelo 809.

### Vídeo painel de LED (26/12)
- Original: Drive **1nszG76bCWK1WE_LNd-xSrZC8VD3QSKxR** → bruto/led/led_src.mp4 (1920x1080, 24 fps, 15,02 s, com áudio).
- Opções de cor (frame 5 s): A roxo (amarelo→roxo H140, verdes→lilás H150), B roxo noite (amarelo→roxo, verdes→vermelho, vinheta forte), C = A + árvore seca lilás só nas laterais.
