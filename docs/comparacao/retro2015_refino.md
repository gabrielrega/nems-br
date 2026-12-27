# Teste retroativo do refino desde 2015 (fase 5, etapa 3)

Gerado por `scripts/comparar_refino.py`. Leitura em `docs/retro.md`.

LFMM-BR calibrado em 2015 e rodado até 2025 com a capacidade por refinaria, a fração de petróleo nacional e a produção de petróleo realizadas. Três versões: refino isolado, com a demanda de derivados realizada e a utilização de 2015; o mesmo com a utilização observada; e integrada, com a demanda e os preços do modelo. Erro médio: erro absoluto médio de 2016 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2015 mantido.

Rodadas: utilização do ano base `20261227-191336-545715_retro_refino`; utilização observada `20261227-191337-086341_retro_refino`; integrada `20261227-191337-430391_retro_oferta`.

Maior diferença no ano base: 0,02 (mil b/d ou mil m³, conforme a série).

## Carga das refinarias

Níveis em mil b/d. Só as refinarias que o modelo otimiza.

| série | 2015 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| total | 1931 | 1952 | 9,4% | 0,0% | 9,4% | 7,7% |
| petróleo nacional | 1605 | 1718 | 9,2% | 0,7% | 9,2% | 5,1% |
| petróleo importado | 274 | 193 | 8,3% | 0,7% | 8,3% | 66,5% |
| Lubnor | 8 | 8 | 14,9% | 0,0% | 14,9% | 7,1% |
| Potiguar | 34 | 32 | 34,7% | 0,0% | 34,7% | 13,8% |
| Recap | 41 | 58 | 22,9% | 0,0% | 22,9% | 22,9% |
| Reduc | 201 | 216 | 6,7% | 0,0% | 6,7% | 6,7% |
| Refap | 176 | 168 | 15,7% | 0,0% | 15,7% | 15,7% |
| Refmat | 261 | 262 | 11,2% | 0,0% | 11,2% | 11,2% |
| Regap | 153 | 153 | 6,1% | 0,0% | 6,1% | 6,1% |
| Repar | 198 | 202 | 11,5% | 0,0% | 11,5% | 11,5% |
| Replan | 395 | 396 | 12,7% | 0,0% | 12,7% | 12,7% |
| Revap | 245 | 207 | 11,5% | 0,0% | 11,5% | 11,8% |
| Rnest | 63 | 78 | 13,7% | 0,0% | 13,7% | 22,3% |
| Rpbc | 157 | 167 | 9,0% | 0,0% | 9,0% | 8,4% |

## Produção de derivados

Níveis em mil m³ por ano, com os outros produtores.

| série | 2015 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 49458 | 47350 | 14,5% | 4,4% | 14,5% | 11,6% |
| gasolina A | 26925 | 31402 | 4,7% | 6,8% | 11,5% | 8,6% |
| óleo combustível | 14339 | 17673 | 20,2% | 19,4% | 20,2% | 20,7% |
| GLP | 10341 | 11072 | 2,4% | 5,3% | 2,4% | 3,6% |
| nafta | 4609 | 5286 | 27,9% | 27,9% | 36,5% | 18,7% |
| QAV | 5657 | 5836 | 9,1% | 8,4% | 9,1% | 13,2% |
| coque | 4959 | 4571 | 11,0% | 7,8% | 11,0% | 8,5% |
| asfalto | 2015 | 2088 | 12,8% | 14,7% | 12,8% | 13,0% |

## Demanda de derivados

Consumo aparente, mil m³ por ano. No refino isolado, o erro da gasolina e do diesel vem do resíduo fixo entre as vendas e o consumo aparente.

| série | 2015 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 56316 | 63713 | 1,3% | 1,3% | 5,4% | 6,9% |
| gasolina A | 28785 | 33667 | 3,5% | 3,5% | 16,3% | 9,4% |
| GLP | 13505 | 13947 | 0,0% | 0,0% | 2,1% | 2,2% |

## Importação líquida

Importação menos exportação. Níveis e erros médios em mil b/d.

| série | 2015 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 118 | 282 | 112,2 | 39,1 | 117,5 | 104,5 |
| gasolina A | 32 | 39 | 19,1 | 18,0 | 33,0 | 14,5 |
| óleo combustível | -140 | -265 | 52,7 | 50,7 | 52,7 | 65,7 |
| GLP | 55 | 50 | 4,2 | 9,3 | 6,1 | 8,8 |
| nafta | 121 | 76 | 22,9 | 23,0 | 30,0 | 31,2 |
| QAV | -27 | -24 | 8,4 | 7,8 | 8,4 | 9,0 |
| coque | 44 | 48 | 8,7 | 6,2 | 8,7 | 8,3 |
| asfalto | -2 | 5 | 4,8 | 5,5 | 4,8 | 2,9 |
| petróleo | -413 | -1677 | 211,7 | 67,7 | 211,7 | 716,3 |

## Trajetórias

| mil b/d | 2015 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| carga total, realizado | 1931 | 1777 | 1678 | 1718 | 1880 | 1955 | 1952 |
| carga total, utilização do ano base | 1931 | 1965 | 1965 | 1974 | 1984 | 1984 | 1984 |
| carga total, utilização observada | 1931 | 1777 | 1678 | 1718 | 1880 | 1955 | 1952 |
| carga total, integrada | 1931 | 1965 | 1965 | 1974 | 1984 | 1984 | 1984 |
| importação líquida de diesel, realizado | 118 | 128 | 184 | 201 | 273 | 228 | 282 |
| importação líquida de diesel, utilização do ano base | 118 | 53 | 52 | 35 | 161 | 176 | 207 |
| importação líquida de diesel, utilização observada | 118 | 142 | 191 | 154 | 204 | 183 | 218 |
| importação líquida de diesel, integrada | 118 | 82 | 103 | 56 | 90 | 118 | 176 |
| importação líquida de gasolina, realizado | 32 | 38 | 27 | 27 | 65 | 13 | 39 |
| importação líquida de gasolina, utilização do ano base | 32 | 43 | 12 | -4 | 36 | 45 | 55 |
| importação líquida de gasolina, utilização observada | 32 | 62 | 41 | 28 | 50 | 51 | 58 |
| importação líquida de gasolina, integrada | 32 | 36 | 19 | 26 | -27 | -30 | -19 |

## Consumo na rodada integrada

Contra o BEN, com a carga das refinarias do modelo no setor energético.

| série | erro médio | em 2025 |
|---|---:|---:|
| Residencial | 1,9% | -3,1% |
| Comercial | 5,0% | 3,5% |
| Público | 3,9% | 9,3% |
| Agropecuário | 2,5% | 9,2% |
| Industrial | 2,9% | 4,0% |
| Não energético | 4,2% | 0,6% |
| Setor energético | 19,4% | 25,6% |
| Transportes: gás natural e eletricidade | 14,9% | 24,9% |
| Rodoviário (TDM-BR) | 4,4% | -5,5% |
| Biomassa | 8,6% | 7,9% |
| Carvão e outros | 3,6% | -6,6% |
| Derivados de petróleo | 3,9% | -1,6% |
| Eletricidade | 1,0% | -0,4% |
| Gás natural | 10,2% | 24,5% |
| Consumo coberto (total) | 2,9% | 2,2% |
