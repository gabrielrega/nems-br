# WHAM contra o IEO2023 (W2)

Gerado por `scripts/comparar_wham.py`. Produção em milhões de b/d (petróleo) e bilhões de pés cúbicos por dia (gás, com as perdas). As demandas e o Brent são os de cada caso da EIA; a produção dos EUA vem do AEO2023 nos dois lados, então não testa nada.

## Produção mundial de petróleo, nos três casos de preço

| Caso | Série | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---:|---:|---:|---:|---:|
| Referência | Brent, US$ de 2015/b | 76 | 79 | 81 | 83 | 88 |
| | Modelo | 80,3 | 79,3 | 81,8 | 84,5 | 92,3 |
| | EIA | 81,3 | 80,7 | 82,7 | 85,4 | 92,7 |
| | Opep do Oriente Médio, modelo | 20,5 | 16,0 | 18,4 | 21,2 | 28,5 |
| | Opep do Oriente Médio, EIA | 21,4 | 19,6 | 20,8 | 21,8 | 28,3 |
| Preço alto | Brent, US$ de 2015/b | 148 | 154 | 161 | 162 | 162 |
| | Modelo | 76,9 | 76,7 | 78,0 | 80,5 | 86,8 |
| | EIA | 78,2 | 78,8 | 79,8 | 81,7 | 88,2 |
| | Opep do Oriente Médio, modelo | 14,7 | 8,1 | 9,5 | 12,4 | 23,7 |
| | Opep do Oriente Médio, EIA | 15,7 | 10,7 | 12,6 | 15,4 | 25,1 |
| Preço baixo | Brent, US$ de 2015/b | 38 | 39 | 41 | 42 | 42 |
| | Modelo | 80,4 | 82,8 | 85,2 | 88,5 | 97,5 |
| | EIA | 80,1 | 81,7 | 83,9 | 87,3 | 96,2 |
| | Opep do Oriente Médio, modelo | 23,5 | 23,5 | 26,1 | 30,2 | 40,5 |
| | Opep do Oriente Médio, EIA | 24,2 | 24,1 | 26,3 | 29,5 | 38,9 |

Maior diferença do mundo, de 2023 a 2050: referência, −2,1% em 2027; preço alto, −2,7% em 2030; preço baixo, 1,7% em 2031.

## Petróleo por região, caso de referência

| Região | 2035, modelo | EIA | com os tetos da EIA | 2050, modelo | EIA | com os tetos da EIA |
|---|---:|---:|---:|---:|---:|---:|
| AFR | 8,0 | 7,4 | 7,4 | 8,2 | 7,9 | 7,9 |
| ANZ | 0,6 | 0,3 | 0,3 | 0,7 | 0,3 | 0,3 |
| BRZ | 4,0 | 3,2 | 4,5 | 4,0 | 4,5 | 4,5 |
| CAN | 4,9 | 5,4 | 5,3 | 4,9 | 5,3 | 5,3 |
| CHI | 4,2 | 4,2 | 4,2 | 4,2 | 4,2 | 4,2 |
| CSA | 4,0 | 4,6 | 3,6 | 4,2 | 5,3 | 3,8 |
| EUR | 4,0 | 3,6 | 3,6 | 4,0 | 3,6 | 3,6 |
| IND | 0,7 | 0,6 | 0,6 | 0,7 | 0,6 | 0,6 |
| MID | 21,1 | 23,5 | 22,4 | 31,2 | 31,0 | 32,1 |
| MXC | 2,0 | 1,8 | 1,8 | 2,0 | 1,8 | 1,8 |
| OAS | 2,0 | 1,7 | 1,7 | 2,0 | 1,7 | 1,7 |
| RUS | 10,6 | 10,3 | 10,3 | 10,6 | 10,3 | 10,3 |
| URA | 2,6 | 2,9 | 2,7 | 2,4 | 2,9 | 2,4 |
| USA | 13,2 | 13,2 | 13,2 | 13,2 | 13,2 | 13,2 |
| **Mundo** | 81,8 | 82,7 | 81,7 | 92,3 | 92,7 | 91,9 |

Diferença regional média de 2025 a 2050 (soma das diferenças absolutas sobre a produção do mundo): **6,7%**; com os tetos da EIA, 4,3%; com a capacidade de refino fictícia do pacote, 7,3%.

## Gás natural por região, caso de referência

| Região | 2035, modelo | EIA | com os tetos da EIA | 2050, modelo | EIA | com os tetos da EIA |
|---|---:|---:|---:|---:|---:|---:|
| USA | 108,4 | 108,4 | 108,4 | 115,4 | 115,4 | 115,4 |
| CAN | 23,7 | 16,7 | 21,9 | 24,8 | 20,5 | 21,8 |
| MXC | 7,6 | 4,2 | 4,4 | 11,6 | 4,2 | 4,4 |
| EUR | 17,5 | 17,3 | 17,5 | 15,0 | 14,9 | 15,1 |
| JPN | 0,3 | 0,3 | 0,3 | 0,3 | 0,3 | 0,3 |
| ANZ | 14,9 | 14,4 | 15,3 | 21,5 | 17,9 | 19,6 |
| RUS | 65,9 | 65,8 | 60,6 | 74,7 | 74,4 | 59,7 |
| URA | 22,9 | 21,3 | 22,2 | 29,0 | 24,4 | 24,8 |
| CHI | 22,9 | 22,4 | 22,8 | 31,2 | 27,6 | 28,0 |
| IND | 6,6 | 5,4 | 6,1 | 7,2 | 9,1 | 9,5 |
| OAS | 27,0 | 25,4 | 29,9 | 30,7 | 26,6 | 29,9 |
| MID | 83,6 | 103,6 | 93,7 | 91,9 | 139,3 | 145,3 |
| AFR | 30,7 | 30,4 | 31,9 | 45,6 | 36,8 | 38,7 |
| BRZ | 4,6 | 2,8 | 2,9 | 7,9 | 2,9 | 3,0 |
| CSA | 18,1 | 14,0 | 15,7 | 28,4 | 18,2 | 18,3 |
| **Mundo** | 454,4 | 452,4 | 453,6 | 535,1 | 532,4 | 533,7 |

Diferença regional média de 2025 a 2050 (soma das diferenças absolutas sobre a produção do mundo): **11,5%**; com os tetos da EIA, 7,0%; com a capacidade de refino fictícia do pacote, 11,6%.

## Preços, caso de referência

US$ de 2015 por milhão de Btu. A diferença é a média, fora os EUA e em módulo, de 2025 a 2050. A variação compara o quanto o preço muda de 2025 a 2050 no modelo e na EIA.

| Produto | Diferença média | Maior região | Brasil 2035, modelo | EIA | Variação 2025–2050, modelo | EIA |
|---|---:|---|---:|---:|---:|---:|
| Gasolina | 5,1% | AFR (28%) | 34,4 | 35,6 | 6,9% | 5,8% |
| Diesel | 5,9% | AFR (34%) | 23,1 | 23,7 | 8,5% | 7,3% |
| Querosene de aviação | 4,6% | AFR (27%) | 32,4 | 33,4 | 5,9% | 6,0% |
| GLP | 25,8% | MID (47%) | 37,0 | 40,1 | 9,2% | 6,3% |
| Gás no atacado | 12,1% | CSA (42%) | 7,9 | 9,5 | 14,3% | 13,0% |

**GLP:** no original, o ajuste de 2021 é calculado sobre um preço que já traz o diferencial do GLP para a gasolina (−56 US$/b), e depois somado a um preço sem ele. Nas regiões com GLP calibrado, o preço da EIA sai 56 US$/b acima do observado que ela usou. O porte não repete isso. Repetindo, a diferença média do GLP cairia para 4,1%.

## O que explica as diferenças

- **Tetos de produção.** Os do pacote são fictícios, em poucos degraus iguais. No gás, o da Opep do Oriente Médio fica abaixo do que ela já produz em 2022: a produção dela congela e o aumento vai para as outras regiões. O teto fictício do petróleo do Brasil é 4,0 milhões de b/d, e a EIA chega a 4,5.
- **Repartição do gás.** A regra da EIA divide o aumento por igual entre as regiões que não estão no teto; errar quem está no teto muda todas as outras.
- **Preço do gás.** Vem do Brent dividido por uma razão por região, que no pacote também é fictícia.
- **O que resta com os tetos da EIA** não foi decomposto. Candidatos: as capacidades de refino e a repartição da demanda e dos preços entre as sub-regiões (África, por exemplo), que aqui usa o PIB dos países que estão no restart.

## Demanda não atendida

Preço baixo: 19 casos, o maior dem_CHI lpg_rf em 2050, 1,29.
