# Teste retroativo do refino desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_refino.py`. Leitura em `docs/retro.md`.

LFMM-BR calibrado em 2012 e rodado até 2025 com a capacidade por refinaria, a fração de petróleo nacional e a produção de petróleo realizadas. Três versões: refino isolado, com a demanda de derivados realizada e a utilização de 2012; o mesmo com a utilização observada; e integrada, com a demanda e os preços do modelo. Erro médio: erro absoluto médio de 2013 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: utilização do ano base `20261222-173458-729618_retro2010_refino`; utilização observada `20261222-173459-471643_retro2010_refino`; integrada `20261222-173459-971213_retro2010_oferta`.

Maior diferença no ano base: 0,02 (mil b/d ou mil m³, conforme a série).

## Carga das refinarias

Níveis em mil b/d. Só as refinarias que o modelo otimiza.

| série | 2012 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| total | 1862 | 1952 | 14,5% | 0,0% | 14,5% | 6,4% |
| petróleo nacional | 1486 | 1718 | 15,3% | 0,6% | 15,3% | 7,3% |
| petróleo importado | 348 | 193 | 12,5% | 0,6% | 12,5% | 73,4% |
| Lubnor | 8 | 8 | 19,4% | 0,0% | 19,4% | 7,0% |
| Potiguar | 36 | 32 | 33,9% | 0,0% | 33,9% | 17,5% |
| Recap | 53 | 58 | 17,0% | 0,0% | 17,0% | 7,9% |
| Reduc | 227 | 216 | 16,2% | 0,0% | 16,2% | 12,5% |
| Refap | 157 | 168 | 13,7% | 0,0% | 13,7% | 10,6% |
| Refmat | 238 | 262 | 30,8% | 0,0% | 30,8% | 9,1% |
| Regap | 147 | 153 | 9,7% | 0,0% | 9,7% | 4,7% |
| Repar | 199 | 202 | 11,4% | 0,0% | 11,4% | 9,3% |
| Replan | 395 | 396 | 13,9% | 0,0% | 13,9% | 10,5% |
| Revap | 244 | 207 | 9,5% | 0,0% | 9,5% | 9,5% |
| Rnest | 0 | 78 | 14,7% | 0,0% | 14,7% | 100,0% |
| Rpbc | 157 | 167 | 8,6% | 0,0% | 8,6% | 8,1% |

## Produção de derivados

Níveis em mil m³ por ano, com os outros produtores.

| série | 2012 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 45504 | 47350 | 15,7% | 2,6% | 15,7% | 6,5% |
| gasolina A | 27000 | 31402 | 7,5% | 8,3% | 7,5% | 8,1% |
| óleo combustível | 13691 | 17673 | 15,9% | 15,6% | 15,9% | 18,8% |
| GLP | 10357 | 11072 | 17,0% | 6,2% | 17,0% | 3,2% |
| nafta | 6406 | 5286 | 59,8% | 40,7% | 59,8% | 32,7% |
| QAV | 5423 | 5836 | 10,9% | 14,3% | 10,9% | 12,1% |
| coque | 4452 | 4571 | 12,9% | 6,0% | 12,9% | 4,6% |
| asfalto | 2570 | 2088 | 24,7% | 12,7% | 24,7% | 19,4% |

## Demanda de derivados

Consumo aparente, mil m³ por ano. No refino isolado, o erro da gasolina e do diesel vem do resíduo fixo entre as vendas e o consumo aparente.

| série | 2012 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 53153 | 63713 | 5,6% | 5,6% | 9,8% | 8,0% |
| gasolina A | 30658 | 33667 | 2,6% | 2,6% | 15,4% | 7,8% |
| GLP | 12846 | 13947 | 0,0% | 0,0% | 2,3% | 6,4% |

## Importação líquida

Importação menos exportação. Níveis e erros médios em mil b/d.

| série | 2012 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 131 | 282 | 167,5 | 70,6 | 208,9 | 79,1 |
| gasolina A | 63 | 39 | 35,0 | 31,1 | 65,7 | 27,9 |
| óleo combustível | -181 | -265 | 41,5 | 40,7 | 41,5 | 52,4 |
| GLP | 43 | 50 | 29,9 | 10,8 | 34,4 | 18,0 |
| nafta | 105 | 76 | 49,7 | 33,9 | 49,7 | 28,0 |
| QAV | -20 | -24 | 10,2 | 13,5 | 10,2 | 8,3 |
| coque | 58 | 48 | 10,3 | 4,8 | 10,3 | 16,6 |
| asfalto | -0 | 5 | 9,7 | 5,0 | 9,7 | 1,7 |
| petróleo | -237 | -1677 | 192,8 | 106,8 | 192,8 | 728,7 |

## Trajetórias

| mil b/d | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| carga total, realizado | 1862 | 2049 | 1777 | 1678 | 1718 | 1880 | 1955 | 1952 |
| carga total, utilização do ano base | 1862 | 1981 | 2115 | 2115 | 2124 | 2135 | 2135 | 2135 |
| carga total, utilização observada | 1862 | 2049 | 1777 | 1678 | 1718 | 1880 | 1955 | 1952 |
| carga total, integrada | 1862 | 1981 | 2115 | 2115 | 2124 | 2135 | 2135 | 2135 |
| importação líquida de diesel, realizado | 131 | 188 | 128 | 184 | 201 | 273 | 228 | 282 |
| importação líquida de diesel, utilização do ano base | 131 | 148 | -41 | -43 | -38 | 66 | 85 | 112 |
| importação líquida de diesel, utilização observada | 131 | 116 | 96 | 139 | 126 | 162 | 147 | 178 |
| importação líquida de diesel, integrada | 131 | 109 | -26 | -51 | -75 | -19 | 9 | 39 |
| importação líquida de gasolina, realizado | 63 | 32 | 38 | 27 | 27 | 65 | 13 | 39 |
| importação líquida de gasolina, utilização do ano base | 63 | 66 | 22 | -35 | -71 | 8 | 24 | 44 |
| importação líquida de gasolina, utilização observada | 63 | 49 | 96 | 59 | 23 | 70 | 69 | 85 |
| importação líquida de gasolina, integrada | 63 | 88 | 135 | 126 | 135 | 57 | 61 | 80 |

## Consumo na rodada integrada

Contra o BEN, com a carga das refinarias do modelo no setor energético.

| série | erro médio | em 2025 |
|---|---:|---:|
| Residencial | 2,2% | -5,6% |
| Comercial | 2,8% | -1,1% |
| Público | 6,5% | -5,2% |
| Agropecuário | 5,3% | 13,5% |
| Industrial | 1,5% | 2,0% |
| Não energético | 4,2% | 1,2% |
| Setor energético | 6,7% | 5,0% |
| Transportes: gás natural e eletricidade | 12,8% | 45,7% |
| Rodoviário (TDM-BR) | 3,4% | -6,1% |
| Biomassa | 3,4% | -3,5% |
| Carvão e outros | 5,4% | -9,7% |
| Derivados de petróleo | 4,8% | 3,9% |
| Eletricidade | 3,0% | -6,4% |
| Gás natural | 7,3% | 21,4% |
| Consumo coberto (total) | 1,1% | -0,6% |
