# Preços ao consumidor: equações da projeção (gerado)

Gerado por `scripts/avaliar_precos.py`. De cada ano de partida (2010 a 2024),
projeta o preço real até 2025 com Brent, câmbio, misturas e oferta de etanol realizados. RMSE
relativo ao passeio aleatório (PA) e ao AR(1) da taxa de crescimento (AR); entre parênteses, o
p-valor do Diebold-Mariano (perda quadrática, Newey-West).

## Onde está o preço

| R$ de 2025/l | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gasolina A na refinaria | 3,59 | 3,16 | 3,09 | 3,14 | 3,96 | 3,36 | 4,62 | 4,01 | 3,74 |
| paridade da gasolina A | 2,17 | 3,00 | 2,84 | 1,56 | 2,50 | 1,93 | 3,94 | 3,00 | 2,55 |
| resto do preço da gasolina C | 2,39 | 2,37 | 2,24 | 2,35 | 2,36 | 2,28 | 2,16 | 2,21 | 2,34 |
| diesel A na refinaria | 3,17 | 2,93 | 3,22 | 3,17 | 3,53 | 2,89 | 5,47 | 4,08 | 3,80 |
| paridade do diesel A | 2,64 | 3,65 | 3,46 | 1,91 | 3,04 | 2,36 | 4,80 | 3,66 | 3,10 |
| resto do preço do diesel B | 1,68 | 1,58 | 1,61 | 1,75 | 1,89 | 2,10 | 2,66 | 2,72 | 2,86 |
| biodiesel no diesel B (fração) | 0,05 | 0,05 | 0,06 | 0,07 | 0,10 | 0,11 | 0,10 | 0,14 | 0,14 |

Refinaria: preço dos produtores e importadores (ANP), com Cide e PIS/Cofins e sem ICMS.
Paridade: Brent em reais vezes a razão de importação de 2025. O resto soma ICMS,
margens, frete e, no diesel, o biodiesel.

## Repasse da paridade à refinaria

refinaria(t) = c + λ · refinaria(t−1) + β · paridade(t), dados anuais. Os tributos federais estão no
preço da refinaria e mudaram várias vezes; não foram separados.

| produto | amostra | λ | β (erro-padrão) | longo prazo |
|---|---|---:|---:|---:|
| gasolina | 2003–2025 | 0,61 | 0,19 (0,15) | 0,49 |
| gasolina | 2003–2016 | 0,98 | -0,09 (0,12) | -4,86 |
| gasolina | 2017–2025 | -0,32 | 0,82 (0,08) | 0,62 |
| diesel | 2003–2025 | 0,36 | 0,47 (0,12) | 0,73 |
| diesel | 2003–2016 | 0,55 | 0,04 (0,12) | 0,08 |
| diesel | 2017–2025 | 0,08 | 0,83 (0,12) | 0,91 |

## Gasolina C

Com o preço realizado do etanol na mistura.

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 7,9 | 5,9 | -3,3 | 1,00 (–) | 0,96 (0,26) | 1,00 (–) | 0,66 (0,01) | 1,00 (–) | 0,49 (0,00) |
| AR(1) | 12,6 | 15,0 | -29,2 | 1,04 (0,26) | 1,00 (–) | 1,52 (0,01) | 1,00 (–) | 2,04 (0,00) | 1,00 (–) |
| repasse integral (modelo) | 7,1 | 8,1 | 4,7 | 0,83 (0,65) | 0,80 (0,59) | 0,99 (0,97) | 0,65 (0,13) | 0,77 (0,10) | 0,38 (0,00) |
| metade do repasse | 5,0 | 5,6 | 1,4 | 0,65 (0,24) | 0,62 (0,23) | 0,66 (0,20) | 0,43 (0,03) | 0,60 (0,01) | 0,29 (0,00) |
| ajuste parcial, amostra toda | 5,5 | 6,2 | 2,9 | 0,70 (0,14) | 0,67 (0,14) | 0,76 (0,28) | 0,50 (0,03) | 0,74 (0,01) | 0,36 (0,00) |
| ajuste parcial, só o passado | 6,8 | 5,2 | -2,8 | 0,78 (0,15) | 0,75 (0,14) | 0,94 (0,34) | 0,62 (0,02) | 1,00 (0,99) | 0,49 (0,00) |

## Diesel B

O custo do biodiesel usa o preço de 2025 (R$ 5,74/l, ANP) em todos os anos:
não há série da ANP antes de 2022.

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 14,5 | 10,9 | -23,1 | 1,00 (–) | 0,83 (0,12) | 1,00 (–) | 0,96 (0,07) | 1,00 (–) | 0,91 (0,00) |
| AR(1) | 17,2 | 10,9 | -21,7 | 1,20 (0,12) | 1,00 (–) | 1,04 (0,07) | 1,00 (–) | 1,10 (0,00) | 1,00 (–) |
| repasse integral (modelo) | 12,6 | 13,6 | -20,9 | 0,97 (0,93) | 0,81 (0,56) | 1,10 (0,85) | 1,06 (0,90) | 0,85 (0,51) | 0,77 (0,25) |
| repasse integral, com o custo do biodiesel | 10,7 | 10,4 | -12,0 | 0,96 (0,89) | 0,80 (0,51) | 0,94 (0,91) | 0,91 (0,84) | 0,62 (0,10) | 0,56 (0,04) |
| metade do repasse | 13,1 | 13,6 | -25,1 | 0,77 (0,25) | 0,64 (0,14) | 0,89 (0,70) | 0,86 (0,58) | 0,90 (0,37) | 0,81 (0,07) |
| ajuste parcial, amostra toda | 12,8 | 13,2 | -20,9 | 0,77 (0,24) | 0,64 (0,14) | 0,97 (0,95) | 0,94 (0,87) | 0,93 (0,69) | 0,85 (0,28) |
| ajuste parcial, só o passado | 14,2 | 13,5 | -24,7 | 0,85 (0,15) | 0,71 (0,12) | 0,99 (0,85) | 0,96 (0,17) | 1,11 (0,00) | 1,01 (0,52) |

## GLP

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 13,1 | 12,3 | -17,6 | 1,00 (–) | 0,92 (0,35) | 1,00 (–) | 0,82 (0,06) | 1,00 (–) | 0,72 (0,00) |
| AR(1) | 16,6 | 16,6 | -30,4 | 1,08 (0,35) | 1,00 (–) | 1,21 (0,06) | 1,00 (–) | 1,39 (0,00) | 1,00 (–) |
| repasse integral (modelo) | 10,0 | 11,7 | -12,0 | 1,13 (0,74) | 1,04 (0,91) | 1,01 (0,97) | 0,83 (0,52) | 0,82 (0,23) | 0,59 (0,01) |
| metade do repasse | 11,3 | 11,7 | -14,8 | 0,85 (0,49) | 0,78 (0,33) | 0,89 (0,58) | 0,73 (0,09) | 0,87 (0,12) | 0,63 (0,00) |

## Etanol hidratado

Equação do mercado (ETN-1) com a demanda realizada. Oferta: ATR da safra com a divisão entre açúcar
e etanol do ano de partida, mais o milho, menos a exportação líquida.

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 9,9 | 8,5 | -11,2 | 1,00 (–) | 0,93 (0,15) | 1,00 (–) | 0,86 (0,02) | 1,00 (–) | 0,78 (0,00) |
| AR(1) | 11,6 | 19,2 | -29,5 | 1,08 (0,15) | 1,00 (–) | 1,16 (0,02) | 1,00 (–) | 1,29 (0,00) | 1,00 (–) |
| elasticidade 0,75 (modelo) | 14,6 | 11,2 | -4,0 | 1,52 (0,08) | 1,40 (0,14) | 1,72 (0,01) | 1,48 (0,04) | 1,47 (0,05) | 1,14 (0,38) |
| elasticidade 1,5 | 11,3 | 8,3 | -7,7 | 1,10 (0,52) | 1,02 (0,92) | 1,15 (0,20) | 0,98 (0,90) | 1,09 (0,28) | 0,84 (0,07) |
| elasticidade 3 | 10,2 | 7,8 | -9,5 | 0,99 (0,94) | 0,92 (0,44) | 0,99 (0,91) | 0,86 (0,10) | 1,00 (0,89) | 0,77 (0,01) |
| razão fixa com a gasolina realizada | 4,9 | 8,5 | -8,2 | 0,50 (0,16) | 0,46 (0,11) | 0,26 (0,10) | 0,23 (0,06) | 0,34 (0,02) | 0,26 (0,00) |

A última linha não é uma previsão do modelo: usa o preço realizado da gasolina.
