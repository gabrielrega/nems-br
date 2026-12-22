# Cocção nas casas: GLP e lenha (gerado)

Gerado por `scripts/avaliar_coccao.py`. De cada ano de partida (2010 a 2024),
projeta o consumo até 2025 com os motores realizados. RMSE relativo ao passeio aleatório (PA) e ao
AR(1) da taxa de crescimento (AR); entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). Elasticidades ao preço do GLP fixas nas do modelo: GLP -0,15,
lenha 0,20. "Lenha" inclui o carvão vegetal.

## O que os dados medem

| 2010 = 1 | 2002 | 2006 | 2010 | 2014 | 2018 | 2021 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GLP por habitante | 1,09 | 0,95 | 1,00 | 1,01 | 0,98 | 0,96 | 0,95 |
| lenha por habitante | 1,17 | 1,18 | 1,00 | 0,82 | 0,93 | 0,94 | 0,80 |
| PIB per capita | 0,81 | 0,87 | 1,00 | 1,06 | 1,00 | 1,01 | 1,12 |
| preço real do GLP | 0,93 | 1,03 | 1,00 | 0,91 | 1,06 | 1,19 | 1,24 |
| moradores por domicílio | 1,10 | 1,05 | 1,00 | 0,95 | 0,90 | 0,86 | 0,82 |

- Cozinha-se para pessoas, não para casas. As famílias encolheram, e o GLP por domicílio caiu sem
  que o consumo por habitante mudasse muito.
- **A lenha do BEN é uma estimativa.** Segundo a EPE (Nota Técnica DEA-SEE 016/2021), o balanço
  supõe estável a energia útil para cozinhar por habitante e obtém a lenha por correlação com o GLP
  e o gás natural, com apoio em dados do IBGE. O erro da lenha mede a distância a essa estimativa, e
  GLP e lenha não são evidências independentes.

## GLP

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 1,9 | 3,1 | -3,6 | 1,00 (–) | 0,92 (0,53) | 1,00 (–) | 0,67 (0,23) | 1,00 (–) | 0,51 (0,05) |
| AR(1) | 3,3 | 3,0 | 7,2 | 1,08 (0,53) | 1,00 (–) | 1,49 (0,23) | 1,00 (–) | 1,97 (0,05) | 1,00 (–) |
| por domicílio (antes) | 7,3 | 13,3 | 24,8 | 1,19 (0,32) | 1,10 (0,51) | 3,06 (0,00) | 2,05 (0,00) | 4,33 (0,00) | 2,20 (0,00) |
| por habitante (adotada) | 1,3 | 1,4 | 2,1 | 0,76 (0,01) | 0,70 (0,11) | 0,63 (0,03) | 0,42 (0,04) | 0,57 (0,02) | 0,29 (0,01) |

A versão adotada não tem coeficiente estimado: muda só a escala.

## Lenha e carvão vegetal

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 8,6 | 10,3 | 14,7 | 1,00 (–) | 0,89 (0,32) | 1,00 (–) | 0,58 (0,06) | 1,00 (–) | 0,35 (0,01) |
| AR(1) | 14,6 | 13,7 | -17,7 | 1,12 (0,32) | 1,00 (–) | 1,72 (0,06) | 1,00 (–) | 2,88 (0,01) | 1,00 (–) |
| por domicílio (antes) | 12,1 | 31,5 | 60,1 | 1,03 (0,72) | 0,91 (0,57) | 1,07 (0,81) | 0,62 (0,20) | 1,02 (0,93) | 0,35 (0,02) |
| por habitante | 8,1 | 17,5 | 31,0 | 0,96 (0,33) | 0,86 (0,26) | 0,85 (0,37) | 0,49 (0,07) | 0,58 (0,02) | 0,20 (0,01) |
| por habitante e renda, amostra toda (adotada) | 6,2 | 12,5 | 11,3 | 0,95 (0,75) | 0,85 (0,33) | 0,83 (0,29) | 0,48 (0,04) | 0,67 (0,09) | 0,23 (0,01) |
| por habitante e renda, só o passado | 6,3 | 14,8 | 20,6 | 0,99 (0,91) | 0,88 (0,41) | 0,80 (0,17) | 0,46 (0,04) | 0,63 (0,06) | 0,22 (0,01) |
| por habitante e tendência, amostra toda | 8,8 | 8,3 | -1,6 | 0,93 (0,20) | 0,82 (0,07) | 1,03 (0,74) | 0,60 (0,05) | 1,33 (0,00) | 0,46 (0,02) |
| por habitante e tendência, só o passado | 11,6 | 8,7 | -3,2 | 0,98 (0,80) | 0,87 (0,10) | 1,44 (0,10) | 0,83 (0,25) | 2,10 (0,00) | 0,73 (0,12) |
| resíduo do GLP e do gás realizados | 12,1 | 17,5 | 34,9 | 1,19 (0,50) | 1,06 (0,83) | 1,15 (0,69) | 0,67 (0,32) | 0,94 (0,81) | 0,33 (0,02) |

Elasticidade-renda com a amostra toda: -1,49 em níveis. Em
primeiras diferenças é -0,59 (erro-padrão 0,28):
a resposta em um ano é menor.

## Gás natural

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 16,4 | 32,4 | -49,9 | 1,00 (–) | 1,25 (0,35) | 1,00 (–) | 1,48 (0,12) | 1,00 (–) | 1,68 (0,00) |
| AR(1) | 15,9 | 26,7 | 63,7 | 0,80 (0,35) | 1,00 (–) | 0,68 (0,12) | 1,00 (–) | 0,60 (0,00) | 1,00 (–) |
| por domicílio (mantida) | 10,1 | 21,3 | -33,1 | 0,81 (0,01) | 1,01 (0,97) | 0,58 (0,00) | 0,86 (0,57) | 0,58 (0,00) | 0,96 (0,72) |
| por habitante | 14,6 | 28,9 | -45,2 | 0,93 (0,00) | 1,16 (0,50) | 0,87 (0,00) | 1,28 (0,31) | 0,87 (0,00) | 1,46 (0,00) |

Depende da rede de distribuição, não do tamanho da família: fica por domicílio.

## Conferência com a PNAD Contínua

| | 2016 | 2017 | 2018 | 2019 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| domicílios que usam lenha ou carvão (%) | 15,9 | 17,5 | 19,8 | 19,3 | 17,3 | 15,4 | 14,2 | 13,3 |
| BEN, lenha por domicílio, na escala de 2016 | 15,9 | 16,5 | 18,0 | 17,2 | 17,1 | 16,8 | 14,6 | 14,1 |

Correlação dos logs: 0,91, em 8 anos. As duas séries sobem até 2018 e caem depois. A
EPE pode usar a própria PNAD no balanço, então a conferência é parcial.
