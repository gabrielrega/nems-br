# Emissões fugitivas (gerado)

Gerado por `scripts/calibrar_emissoes.py`. Inventário nacional (petróleo, gás e carvão) e produção de petróleo da ANP.

| ano | milhões de t de CO2 equivalente | kg por barril |
|---:|---:|---:|
| 2005 | 18,6 | 31,2 |
| 2016 | 21,4 | 23,3 |
| 2020 | 20,7 | 19,3 |
| 2022 | 22,8 | 20,7 |

A emissão sobe 0,26% para cada 1% de petróleo a mais. De 2022 a 2025, isso leva 22,8 a 24,2 milhões de t.

Erro ao prever cada ano do inventário a partir do anterior, com a elasticidade estimada sem ele:

| regra | erro médio |
|---|---:|
| emissão constante | 8,3% |
| proporcional ao petróleo | 20,6% |
| com a elasticidade (adotada) | 6,5% |

São só quatro anos de inventário: o número é frágil.
