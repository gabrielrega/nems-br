# Escolha da equação dos flex (gerado)

Gerado por `scripts/avaliar_flex.py`. Cada versão projeta a parcela do etanol hidratado na energia
Otto do Brasil a partir de cada ano de partida, com preços e frota realizados e constantes
regionais calibradas no ano de partida. RMSE relativo ao passeio aleatório; p-valor do
Diebold-Mariano (perda quadrática, Newey-West) contra ele.

## Participação implícita do etanol no consumo dos flex

| versão | 2008 | 2009 | 2010 | 2011 | 2012 | 2015 | 2019 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| estoque (antes) | 1,04 | 0,94 | 0,65 | 0,39 | 0,29 | 0,37 | 0,41 | 0,26 | 0,32 | 0,30 |
| uso | 0,90 | 0,80 | 0,55 | 0,33 | 0,25 | 0,32 | 0,36 | 0,24 | 0,29 | 0,28 |
| uso, carros a etanol à parte | 0,77 | 0,72 | 0,50 | 0,29 | 0,22 | 0,31 | 0,36 | 0,23 | 0,29 | 0,27 |

Um valor acima de 1 é impossível: os flex não consomem mais etanol do que combustível.

## Coeficientes da amostra toda (2010–2025), partidas de 2009 a 2024

| versão | erro médio (%) | partida em 2010 (%) | RMSE relativo, 1 ano (p) | RMSE relativo, 3 anos (p) | RMSE relativo, 5 anos (p) |
|---|---:|---:|---:|---:|---:|
| passeio aleatório | 22,1 | 28,3 | 1,00 (–) | 1,00 (–) | 1,00 (–) |
| AR(1) | 27,5 | 28,3 | 1,03 (0,72) | 1,39 (0,29) | 2,35 (0,18) |
| estoque (antes) | 34,2 | 70,2 | 0,91 (0,67) | 1,13 (0,43) | 1,20 (0,54) |
| uso | 31,6 | 60,1 | 0,88 (0,56) | 1,12 (0,50) | 1,22 (0,52) |
| uso, carros a etanol à parte | 27,9 | 44,6 | 0,82 (0,40) | 1,00 (0,99) | 1,06 (0,79) |
| uso, carros a etanol à parte, inércia (adotada) | 18,0 | 11,8 | 0,53 (0,03) | 0,59 (0,10) | 0,75 (0,32) |

## Coeficientes só com os anos até a partida, partidas de 2013 a 2024

| versão | erro médio (%) | RMSE relativo, 1 ano (p) | RMSE relativo, 3 anos (p) | RMSE relativo, 5 anos (p) |
|---|---:|---:|---:|---:|
| passeio aleatório | 18,6 | 1,00 (–) | 1,00 (–) | 1,00 (–) |
| AR(1) | 16,7 | 0,98 (0,74) | 0,89 (0,46) | 1,09 (0,46) |
| estoque (antes) | 57,6 | 2,46 (0,04) | 2,79 (0,05) | 1,47 (0,31) |
| uso | 52,7 | 2,23 (0,04) | 2,53 (0,04) | 1,39 (0,37) |
| uso, carros a etanol à parte | 50,8 | 2,15 (0,05) | 2,47 (0,04) | 1,38 (0,38) |
| uso, carros a etanol à parte, inércia (adotada) | 31,7 | 1,00 (1,00) | 1,52 (0,15) | 0,95 (0,92) |

Na segunda tabela nada do futuro entra na estimação; na primeira, os coeficientes conhecem os anos
que preveem.
