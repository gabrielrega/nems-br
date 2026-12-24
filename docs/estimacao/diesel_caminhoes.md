# O diesel dos caminhões e a atividade (gerado)

Gerado por `scripts/avaliar_diesel.py`. Erro médio, %, partidas de 2008 a 2024, com a atividade realizada.

## BEN, rodoviário

| | 1 ano | 3 anos | 5 anos | 10 anos | todos |
|---|---:|---:|---:|---:|---:|
| passeio aleatório | 3,5 | 9,0 | 11,5 | 15,7 | 12,7 |
| PIB, ajuste parcial (TDM-6, fase 2) | 2,9 | 5,9 | 7,5 | 11,1 | 8,5 |
| PIB, proporcional | 1,6 | 3,8 | 5,7 | 8,4 | 6,2 |
| 30% agropecuária, 70% transformação | 3,0 | 7,4 | 10,4 | 17,3 | 12,4 |
| 30% agropecuária, 70% serviços (adotada) | 2,1 | 4,5 | 5,4 | 3,1 | 4,0 |

Melhores pesos da grade, em agropecuária/transformação/extrativa/serviços: 30/0/0/70 (4,0%); 40/0/0/60 (4,1%); 30/0/10/60 (4,2%).

Com os pesos escolhidos só com o passado (partidas de 2014 a 2024), o erro é 3,7%, contra 3,6% do PIB.

## ANP, diesel B

| | 1 ano | 3 anos | 5 anos | 10 anos | todos |
|---|---:|---:|---:|---:|---:|
| passeio aleatório | 3,8 | 9,7 | 11,8 | 15,4 | 12,9 |
| PIB, ajuste parcial (TDM-6, fase 2) | 3,1 | 6,6 | 7,5 | 10,3 | 8,4 |
| PIB, proporcional | 1,7 | 4,3 | 5,7 | 8,1 | 6,3 |
| 30% agropecuária, 70% transformação | 2,8 | 7,6 | 10,3 | 17,0 | 12,4 |
| 30% agropecuária, 70% serviços (adotada) | 2,3 | 5,1 | 5,9 | 3,4 | 4,5 |

Melhores pesos da grade, em agropecuária/transformação/extrativa/serviços: 30/0/0/70 (4,5%); 20/0/0/80 (4,6%); 40/0/0/60 (4,6%).

Com os pesos escolhidos só com o passado (partidas de 2014 a 2024), o erro é 4,2%, contra 3,7% do PIB.

## A parcela das rodovias

A última medida do país é de 2021: rodovias com 68,5% das toneladas-quilômetro e ferrovias com 15,1% (ONTL, notas fiscais). As de outros anos usam outros métodos e não formam série. A produção das ferrovias existe por ano (ANTT); a carga total aqui segue a atividade.

| ano | ferrovias, bilhões de tku | por unidade de atividade, 2025 = 1 | parcela das ferrovias |
|---:|---:|---:|---:|
| 2006 | 238 | 0,93 | 13,3% |
| 2010 | 278 | 0,92 | 13,2% |
| 2015 | 332 | 1,00 | 14,3% |
| 2018 | 407 | 1,19 | 17,1% |
| 2020 | 365 | 1,07 | 15,3% |
| 2022 | 371 | 1,03 | 14,7% |
| 2025 | 408 | 1,00 | 14,3% |

Partidas de 2016 a 2024: manter a última parcela erra 0,9 ponto, e seguir a tendência de 10 anos, 1,8.

| erro do diesel, partidas de 2008 a 2024 | parcela constante | parcela que se observou |
|---|---:|---:|
| BEN, rodoviário | 4,0% | 4,1% |
| ANP, diesel B | 4,5% | 4,4% |

## O que fica na TDM-8

- Elasticidade 1, como no NEMS. Estimada nas variações anuais de 1997 a 2025: 1,03 (erro-padrão 0,16).
- O diesel por unidade de PIB subiu 16% de 2010 a 2025. Não há ganho de eficiência no agregado.
- Parcela das rodovias na carga: constante. A entrada `ferrovia: pde` põe a do PDE 2035 (figura 2-5), que vai de 69,9% em 2025 a 66,7% em 2035, e serve só de comparação. Vale para os caminhões, 78% do diesel rodoviário em 2024 (inventário do MMA).
