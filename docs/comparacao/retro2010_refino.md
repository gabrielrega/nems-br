# Teste retroativo do refino desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_refino.py`. Leitura em `docs/retro.md`.

LFMM-BR calibrado em 2010 e rodado até 2025 com a capacidade por refinaria, a fração de petróleo nacional e a produção de petróleo realizadas. Três versões: refino isolado, com a demanda de derivados realizada e a utilização de 2010; o mesmo com a utilização observada; e integrada, com a demanda e os preços do modelo. Erro médio: erro absoluto médio de 2011 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2010 mantido.

Rodadas: utilização do ano base `20261226-143714-561210_retro2010_refino`; utilização observada `20261226-143715-695200_retro2010_refino`; integrada `20261226-143716-291077_retro2010_oferta`.

Maior diferença no ano base: 0,01 (mil b/d ou mil m³, conforme a série).

## Carga das refinarias

Níveis em mil b/d. Só as refinarias que o modelo otimiza.

| série | 2010 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| total | 1744 | 1952 | 9,1% | 0,0% | 9,1% | 7,0% |
| petróleo nacional | 1382 | 1718 | 9,5% | 0,6% | 9,5% | 12,5% |
| petróleo importado | 327 | 193 | 8,1% | 0,5% | 8,1% | 53,8% |
| Lubnor | 8 | 8 | 18,7% | 0,0% | 18,7% | 6,6% |
| Potiguar | 33 | 32 | 29,3% | 0,0% | 29,3% | 10,2% |
| Recap | 36 | 58 | 21,0% | 0,0% | 21,0% | 28,5% |
| Reduc | 222 | 216 | 12,5% | 0,0% | 12,5% | 9,6% |
| Refap | 149 | 168 | 13,0% | 0,0% | 13,0% | 9,8% |
| Refmat | 251 | 262 | 33,7% | 0,0% | 33,7% | 8,5% |
| Regap | 147 | 153 | 9,1% | 0,0% | 9,1% | 4,7% |
| Repar | 172 | 202 | 11,4% | 0,0% | 11,4% | 9,5% |
| Replan | 322 | 396 | 12,9% | 0,0% | 12,9% | 14,3% |
| Revap | 243 | 207 | 7,9% | 0,0% | 7,9% | 7,9% |
| Rnest | 0 | 78 | 9,9% | 0,0% | 9,9% | 100,0% |
| Rpbc | 161 | 167 | 8,6% | 0,0% | 8,6% | 8,0% |

## Produção de derivados

Níveis em mil m³ por ano, com os outros produtores.

| série | 2010 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 41429 | 47350 | 10,5% | 2,4% | 10,5% | 9,1% |
| gasolina A | 22533 | 31402 | 5,7% | 6,6% | 9,5% | 19,2% |
| óleo combustível | 13890 | 17673 | 14,3% | 13,5% | 14,3% | 16,5% |
| GLP | 9784 | 11072 | 10,0% | 5,1% | 10,0% | 4,2% |
| nafta | 7351 | 5286 | 40,7% | 12,4% | 33,7% | 46,0% |
| QAV | 4665 | 5836 | 20,4% | 21,7% | 20,4% | 19,3% |
| coque | 3057 | 4571 | 20,5% | 20,7% | 20,5% | 33,2% |
| asfalto | 2767 | 2088 | 28,7% | 22,3% | 28,7% | 22,5% |

## Demanda de derivados

Consumo aparente, mil m³ por ano. No refino isolado, o erro da gasolina e do diesel vem do resíduo fixo entre as vendas e o consumo aparente.

| série | 2010 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 49767 | 63713 | 1,5% | 1,5% | 5,9% | 12,6% |
| gasolina A | 22277 | 33667 | 2,0% | 2,0% | 12,3% | 26,0% |
| GLP | 12899 | 13947 | 0,0% | 0,0% | 2,1% | 5,4% |

## Importação líquida

Importação menos exportação. Níveis e erros médios em mil b/d.

| série | 2010 | 2025 | utilização do ano base | utilização observada | integrada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| diesel A | 144 | 282 | 86,3 | 27,7 | 95,1 | 62,5 |
| gasolina A | -4 | 39 | 27,6 | 32,4 | 30,9 | 42,2 |
| óleo combustível | -155 | -265 | 36,8 | 34,6 | 36,8 | 46,1 |
| GLP | 54 | 50 | 17,5 | 8,9 | 19,6 | 8,2 |
| nafta | 116 | 76 | 35,2 | 10,7 | 29,2 | 22,9 |
| QAV | -8 | -24 | 19,2 | 20,4 | 19,2 | 14,1 |
| coque | 64 | 48 | 16,1 | 16,3 | 16,1 | 19,9 |
| asfalto | 3 | 5 | 11,4 | 8,9 | 11,4 | 3,4 |
| petróleo | -293 | -1677 | 159,9 | 69,9 | 159,9 | 603,0 |

## Trajetórias

| mil b/d | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga total, realizado | 1744 | 1862 | 2049 | 1777 | 1678 | 1718 | 1880 | 1955 | 1952 |
| carga total, utilização do ano base | 1744 | 1747 | 1869 | 1994 | 1994 | 2003 | 2014 | 2014 | 2014 |
| carga total, utilização observada | 1744 | 1862 | 2049 | 1777 | 1678 | 1718 | 1880 | 1955 | 1952 |
| carga total, integrada | 1744 | 1747 | 1869 | 1994 | 1994 | 2003 | 2014 | 2014 | 2014 |
| importação líquida de diesel, realizado | 144 | 131 | 188 | 128 | 184 | 201 | 273 | 228 | 282 |
| importação líquida de diesel, utilização do ano base | 144 | 248 | 261 | 70 | 70 | 52 | 178 | 193 | 225 |
| importação líquida de diesel, utilização observada | 144 | 187 | 170 | 154 | 204 | 165 | 220 | 198 | 231 |
| importação líquida de diesel, integrada | 144 | 160 | 146 | 49 | 85 | 44 | 87 | 116 | 173 |
| importação líquida de gasolina, realizado | -4 | 63 | 32 | 38 | 27 | 27 | 65 | 13 | 39 |
| importação líquida de gasolina, utilização do ano base | -4 | 89 | 94 | 72 | 39 | 23 | 64 | 74 | 85 |
| importação líquida de gasolina, utilização observada | -4 | 73 | 71 | 88 | 64 | 46 | 76 | 77 | 86 |
| importação líquida de gasolina, integrada | -4 | 49 | 60 | 89 | 80 | 83 | 42 | 37 | 45 |

## Consumo na rodada integrada

Contra o BEN, com a carga das refinarias do modelo no setor energético.

| série | erro médio | em 2025 |
|---|---:|---:|
| Residencial | 3,2% | -3,4% |
| Comercial | 3,4% | -3,1% |
| Público | 5,2% | -4,3% |
| Agropecuário | 4,3% | 12,5% |
| Industrial | 2,0% | 3,7% |
| Não energético | 6,7% | 6,2% |
| Setor energético | 8,7% | 15,6% |
| Transportes: gás natural e eletricidade | 12,1% | 48,1% |
| Rodoviário (TDM-BR) | 4,0% | -5,6% |
| Biomassa | 5,7% | 4,8% |
| Carvão e outros | 6,1% | -10,6% |
| Derivados de petróleo | 4,2% | 3,2% |
| Eletricidade | 3,8% | -6,7% |
| Gás natural | 7,0% | 23,1% |
| Consumo coberto (total) | 1,7% | 1,4% |
