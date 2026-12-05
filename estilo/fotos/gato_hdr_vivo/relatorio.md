# Análise de estilo

Referências: gato_rua.jpg, gato_close.jpg  
Gerado em 2026-12-05

## 1. Exposição e tons (curva)

- **Exposição média:** L=49/100 → equilibrada.
- **Ponto de preto** (1% mais escuro): L=0 → pretos profundos.
- **Ponto de branco** (1% mais claro): L=95 → brancos limpos.
- **Contraste global** (desvio de L): 25.5 → alto.
- **Curva (sombras/médios/luzes):** 10%=12, 25%=29, 50%=49, 75%=70, 90%=81.

## 2. Cor

- **Saturação média (croma):** 9.8 → apagada.
- **Sombras:** quente (amarelo/laranja) (a=+2.1, b=+6.6).
- **Médios:** quente (amarelo/laranja) (a=+2.2, b=+9.3).
- **Luzes:** quente (amarelo/laranja) (a=+1.3, b=+8.4).
- **Cores dominantes:** rgb(211, 203, 199) (29%), rgb(168, 153, 132) (21%), rgb(71, 57, 40) (21%), rgb(120, 117, 115) (19%), rgb(165, 158, 150) (18%), rgb(25, 21, 14) (17%) (ver paleta.png)

## 3. Objeto principal × fundo

- **Objeto:** brilho L=46, saturação 11.3, cor quente (amarelo/laranja) (a=+3.1, b=+11.3).
- **Fundo:** brilho L=46, saturação 8.4, cor quente (amarelo/laranja) (a=-0.0, b=+7.8).
- **Separação de luz:** objeto 0 pontos mais escuro que o fundo.
- **Desfoque do fundo:** o fundo tem 64% do detalhe do objeto → desfoque leve.

## 4. Textura e nitidez (medidas no objeto, com ele em 600 px)

- **Detalhe fino / nitidez:** 7.73 → super nítida (sharpen forte).
- **Textura (pelos, poros):** 8.66 → muito marcada (look HDR).
- **Claridade (contraste local):** 10.20 → muito alta (HDR).
- **Grão/ruído:** 1.50 → visível.

## 5. Vinheta

- Bordas com 128% do brilho do centro → bordas mais claras.

## Como o ajuste é aplicado

1. Separa objeto e fundo (IA local `rembg`).
2. **Curva de tons:** casa o histograma de luminosidade da foto com o da referência, separado para objeto e fundo.
3. **Cor:** casa média e variação de cor em sombras, médios e luzes (balanço de branco, saturação e split toning).
4. **Textura:** reforça ou suaviza detalhe fino, textura e claridade até igualar a referência.
5. **Desfoque do fundo:** desfoca o fundo (sem halo) até a mesma proporção de nitidez fundo/objeto.
6. **Vinheta e grão** iguais aos da referência.
7. Opcional: mantém a cor original dos olhos, recorta e exporta um LUT `.cube` para usar em vídeo/Lightroom/celular.
