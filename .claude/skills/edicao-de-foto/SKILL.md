---
name: edicao-de-foto
description: Edição profissional de fotos — copiar o estilo de fotos de exemplo (cor, tons, contraste, textura, nitidez, desfoque de fundo, vinheta, grão), analisar e explicar as cores/filtros de uma foto, criar um "preset" reutilizável e um LUT .cube para usar também em vídeo. Use sempre que o usuário mandar uma foto para melhorar, "deixar profissional", "colocar filtro", "copiar o estilo/cores dessa foto", ou pedir correção de cor, textura, nitidez ou desfoque.
---

# Edição de foto

Ferramenta: `scripts/foto_estilo.py` (Python, roda local). Ela **mede** as referências e
**corrige a diferença** na foto do usuário, em vez de chutar ajustes no olho.

## Dependências

```bash
python3 -m pip install numpy pillow opencv-python-headless scipy "rembg[cpu]"
```
`rembg` baixa um modelo de ~180 MB na primeira vez (separa objeto e fundo).

## Fluxo

1. **Guardar os arquivos.** Foto original em `fotos/NOME_original.jpg`, referências em
   `fotos/referencias/`. Fotos anexadas no chat ficam no caminho que o sistema informa.
   Sempre usar `ImageOps.exif_transpose` (fotos de celular vêm "deitadas") — o script já faz.

2. **Analisar as referências** (gera o preset e o relatório explicado):
   ```bash
   python3 -I scripts/foto_estilo.py analisar fotos/referencias/a.jpg fotos/referencias/b.jpg --nome NOME_DO_ESTILO
   ```
   Saída em `estilo/fotos/NOME_DO_ESTILO/`: `preset.json`, `relatorio.md` (exposição, curva,
   pontos de preto/branco, contraste, saturação, cor de sombras/médios/luzes, split toning,
   paleta, objeto × fundo, desfoque, nitidez, textura, claridade, grão, vinheta) e `paleta.png`.
   Mostre o relatório ao usuário quando ele pedir para "detalhar" a foto.

3. **Aplicar** (adapta-se a cada foto):
   ```bash
   python3 -I scripts/foto_estilo.py aplicar fotos/NOME_original.jpg \
     --preset estilo/fotos/NOME_DO_ESTILO/preset.json -o fotos/NOME_final.jpg \
     --comparar /caminho/scratchpad/comp.jpg --salvar-mascara /caminho/scratchpad/m.jpg
   ```
   Opções úteis:
   - `--forca 0.7` aplica 70% do estilo (1 = igual à referência).
   - `--olhos "x,y;x,y"` mantém a cor original dos olhos (coordenadas na foto original).
   - `--excluir="x,y,l,a"` tira uma área do objeto principal (ex.: a mão segurando o bicho);
     use `=` porque o valor pode começar com número negativo.
   - `--recorte x,y,l,a` recorta no fim.
   - Pele é protegida por padrão (não fica verde/laranja); `--sem-protecao-pele` desliga.
   - `--forca-fundo 0.6` (padrão) controla quanto da cor da referência vai para o fundo;
     fundos muito diferentes da referência (parede colorida, tecido rosa) pedem valores baixos.
   - `--lut estilo/fotos/NOME/foto.cube` exporta um LUT 3D do look (cor e tom) para usar em
     vídeo: `ffmpeg -i in.mp4 -vf lut3d=arquivo.cube out.mp4`, ou em Lightroom, DaVinci, CapCut, VN.
   - `--sem-mascara` trata a foto inteira como uma região (paisagens, prints).

4. **Conferir antes de entregar.** Abra a imagem de comparação (referências | antes | depois)
   e a máscara. Se a máscara pegou algo que não é o objeto (mão, roupa), rode de novo com
   `--excluir`. Problemas típicos: halo nas bordas, chiado (grão) demais, pele laranja.

5. **Entregar uma versão só**, a menos que o usuário peça variações. Explique em poucas
   linhas o que mudou e o que não dá para copiar (ex.: gato cinza não vira marrom só com filtro;
   o fundo da foto continua sendo outro lugar).

## Limites honestos

- A ferramenta copia **estatísticas** (cor, tons, textura); não muda o que está na cena.
- Referências muito pequenas ou muito comprimidas (JPEG de WhatsApp/Pinterest) podem ter a
  nitidez superestimada; se o resultado ficar "crocante" demais, use `--forca 0.6–0.8`.
