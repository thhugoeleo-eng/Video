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
