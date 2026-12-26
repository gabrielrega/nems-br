# Teste retroativo do despacho desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2012 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2012, que é o padrão da projeção. Erro médio: erro absoluto médio de 2013 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: modelo `20261226-115048-925642_retro2010_eletricidade`; renováveis observadas `20261226-115050-388044_retro2010_eletricidade`; e reservatórios observados `20261226-115051-664986_retro2010_eletricidade`; renováveis observadas, afluência média `20261226-115052-642000_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2012 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 50,2 | 46,2 | 4,2% | 4,6% | 5,1% | 6,1% | 8,0% |
| gás | 3,5 | 4,3 | 94,0% | 40,7% | 48,9% | 49,8% | 39,0% |
| carvão | 0,8 | 1,2 | 74,3% | 48,9% | 63,4% | 64,0% | 43,0% |
| óleo | 0,8 | 0,0 | 69,6% | 69,9% | 76,7% | 99,8% | 80,6% |
| nuclear | 1,8 | 1,8 | 4,2% | 4,2% | 4,2% | 4,2% | 5,6% |
| biomassa | 0,6 | 3,0 | 54,3% | 0,0% | 0,0% | 0,0% | 76,1% |
| eólica | 0,4 | 13,2 | 30,9% | 1,5% | 1,5% | 1,5% | 94,4% |
| solar | 0,0 | 10,5 | 56,0% | 3,3% | 3,3% | 3,3% | 100,0% |
| gás, carvão e óleo | 5,2 | 5,5 | 73,3% | 28,2% | 33,6% | 36,8% | 39,4% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 50,2 | 42,9 | 40,5 | 42,9 | 44,4 | 44,1 | 49,5 | 53,2 | 48,0 | 45,5 |
| renováveis observadas | 50,2 | 43,1 | 40,5 | 41,5 | 44,0 | 42,9 | 48,8 | 49,7 | 48,2 | 42,4 |
| e reservatórios observados | 50,2 | 43,3 | 41,0 | 43,0 | 45,2 | 39,7 | 46,0 | 51,7 | 44,3 | 43,5 |
| renováveis observadas, afluência média | 50,2 | 45,9 | 44,1 | 45,3 | 45,4 | 46,3 | 45,5 | 43,8 | 42,6 | 40,2 |

| gás, carvão e óleo, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 5,2 | 14,8 | 16,1 | 13,7 | 13,0 | 15,3 | 8,8 | 8,0 | 16,2 | 18,3 |
| renováveis observadas | 5,2 | 14,1 | 15,1 | 12,6 | 10,1 | 11,3 | 4,2 | 2,9 | 5,6 | 10,5 |
| e reservatórios observados | 5,2 | 14,0 | 14,7 | 11,1 | 8,9 | 14,5 | 6,9 | 1,0 | 9,4 | 9,4 |
| renováveis observadas, afluência média | 5,2 | 11,3 | 11,6 | 8,8 | 8,7 | 7,9 | 7,4 | 8,8 | 11,1 | 12,7 |

| armazenamento em 31/12, GW mês | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 149 | 45 | 70 | 91 | 92 | 74 | 110 | 132 | 87 | 71 |
| renováveis observadas | 149 | 45 | 70 | 115 | 115 | 107 | 150 | 210 | 156 | 148 |
| e reservatórios observados | 149 | 63 | 84 | 68 | 70 | 95 | 168 | 200 | 172 | 159 |
| renováveis observadas, afluência média | 213 | 92 | 110 | 130 | 124 | 126 | 127 | 141 | 130 | 137 |

| CMO, R$ de 2025/MWh | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 1242 | 882 | 608 | 590 | 765 | 455 | 340 | 664 | 853 |
| renováveis observadas | 0 | 1242 | 882 | 424 | 408 | 464 | 242 | 89 | 289 | 333 |
| e reservatórios observados | 0 | 1229 | 906 | 353 | 352 | 702 | 331 | 0 | 389 | 330 |
| renováveis observadas, afluência média | 0 | 608 | 448 | 330 | 363 | 360 | 362 | 382 | 489 | 422 |
