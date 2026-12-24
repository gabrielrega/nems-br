# Teste retroativo do despacho desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2012 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2012, que é o padrão da projeção. Erro médio: erro absoluto médio de 2013 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: modelo `20261224-121148-069315_retro2010_eletricidade`; renováveis observadas `20261224-121149-756916_retro2010_eletricidade`; e reservatórios observados `20261224-121151-041970_retro2010_eletricidade`; renováveis observadas, afluência média `20261224-121152-308547_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2012 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 50,2 | 46,2 | 4,3% | 4,4% | 5,1% | 6,2% | 8,0% |
| gás | 3,5 | 4,3 | 94,1% | 39,1% | 48,9% | 49,7% | 39,0% |
| carvão | 0,8 | 1,2 | 72,2% | 48,5% | 63,4% | 64,7% | 43,0% |
| óleo | 0,8 | 0,0 | 77,7% | 73,4% | 76,7% | 99,8% | 80,6% |
| nuclear | 1,8 | 1,8 | 4,2% | 4,2% | 4,2% | 4,2% | 5,6% |
| biomassa | 0,6 | 3,0 | 54,3% | 0,0% | 0,0% | 0,0% | 76,1% |
| eólica | 0,4 | 13,2 | 30,9% | 1,5% | 1,5% | 1,5% | 94,4% |
| solar | 0,0 | 10,5 | 56,0% | 3,3% | 3,3% | 3,3% | 100,0% |
| gás, carvão e óleo | 5,2 | 5,5 | 73,4% | 28,2% | 33,6% | 37,2% | 39,4% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 50,2 | 43,1 | 39,9 | 42,9 | 44,4 | 44,1 | 49,5 | 53,6 | 48,0 | 45,5 |
| renováveis observadas | 50,2 | 43,1 | 39,9 | 42,1 | 44,0 | 42,4 | 49,4 | 49,7 | 48,1 | 42,8 |
| e reservatórios observados | 50,2 | 43,3 | 41,0 | 43,0 | 45,2 | 39,7 | 46,0 | 51,7 | 44,3 | 43,5 |
| renováveis observadas, afluência média | 50,2 | 45,9 | 44,1 | 45,6 | 45,6 | 46,4 | 45,6 | 43,9 | 42,6 | 40,8 |

| gás, carvão e óleo, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 5,2 | 14,6 | 16,8 | 13,7 | 13,0 | 15,3 | 8,8 | 7,6 | 16,2 | 18,3 |
| renováveis observadas | 5,2 | 14,1 | 15,8 | 12,0 | 10,1 | 11,8 | 3,5 | 2,9 | 5,7 | 10,1 |
| e reservatórios observados | 5,2 | 14,0 | 14,7 | 11,1 | 8,9 | 14,5 | 6,9 | 1,0 | 9,4 | 9,4 |
| renováveis observadas, afluência média | 5,2 | 11,3 | 11,6 | 8,5 | 8,5 | 7,8 | 7,4 | 8,7 | 11,1 | 12,1 |

| armazenamento em 31/12, GW mês | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 149 | 42 | 75 | 96 | 98 | 79 | 115 | 132 | 87 | 71 |
| renováveis observadas | 149 | 42 | 75 | 115 | 117 | 113 | 147 | 208 | 155 | 144 |
| e reservatórios observados | 149 | 63 | 84 | 68 | 70 | 95 | 168 | 200 | 172 | 159 |
| renováveis observadas, afluência média | 213 | 95 | 113 | 127 | 127 | 131 | 131 | 144 | 132 | 132 |

| CMO, R$ de 2025/MWh | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 1242 | 882 | 608 | 590 | 732 | 382 | 340 | 663 | 853 |
| renováveis observadas | 0 | 1242 | 882 | 393 | 382 | 464 | 236 | 98 | 294 | 333 |
| e reservatórios observados | 0 | 1229 | 906 | 353 | 352 | 702 | 331 | 0 | 389 | 330 |
| renováveis observadas, afluência média | 0 | 608 | 393 | 322 | 363 | 336 | 362 | 382 | 489 | 422 |
