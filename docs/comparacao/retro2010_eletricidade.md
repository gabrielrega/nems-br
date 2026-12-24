# Teste retroativo do despacho desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2010 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2010, que é o padrão da projeção. Erro médio: erro absoluto médio de 2011 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2010 mantido.

Rodadas: modelo `20261224-121120-645619_retro2010_eletricidade`; renováveis observadas `20261224-121122-517970_retro2010_eletricidade`; e reservatórios observados `20261224-121124-171917_retro2010_eletricidade`; renováveis observadas, afluência média `20261224-121125-706258_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2010 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 48,3 | 46,2 | 3,4% | 3,5% | 3,3% | 6,3% | 5,2% |
| gás | 2,8 | 4,3 | 73,1% | 30,3% | 35,8% | 47,9% | 48,2% |
| carvão | 0,7 | 1,2 | 56,3% | 49,7% | 38,5% | 75,4% | 50,3% |
| óleo | 0,4 | 0,0 | 83,7% | 81,2% | 77,3% | 99,9% | 76,3% |
| nuclear | 1,7 | 1,8 | 3,7% | 3,7% | 3,7% | 3,7% | 5,3% |
| biomassa | 0,3 | 3,0 | 42,8% | 0,0% | 0,0% | 0,0% | 84,4% |
| eólica | 0,2 | 13,2 | 25,4% | 1,9% | 1,9% | 1,9% | 97,0% |
| solar | 0,0 | 10,5 | 56,0% | 3,8% | 3,8% | 3,8% | 100,0% |
| gás, carvão e óleo | 3,8 | 5,5 | 54,9% | 24,0% | 24,3% | 41,0% | 49,9% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 48,3 | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 48,0 | 48,5 | 43,3 | 41,3 | 43,2 | 44,9 | 44,7 | 49,6 | 52,8 | 50,5 | 46,0 |
| renováveis observadas | 48,0 | 48,7 | 43,2 | 40,8 | 42,2 | 45,1 | 44,1 | 48,1 | 50,2 | 48,2 | 43,8 |
| e reservatórios observados | 48,0 | 48,5 | 44,0 | 41,2 | 43,9 | 46,1 | 40,2 | 47,3 | 51,9 | 45,8 | 44,6 |
| renováveis observadas, afluência média | 48,0 | 47,2 | 45,8 | 44,0 | 45,2 | 45,4 | 45,2 | 45,0 | 44,0 | 43,3 | 40,7 |

| gás, carvão e óleo, GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 3,8 | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 3,8 | 6,7 | 14,1 | 15,0 | 12,8 | 11,9 | 14,0 | 8,0 | 7,4 | 12,7 | 16,8 |
| renováveis observadas | 3,8 | 6,7 | 14,0 | 14,8 | 11,9 | 9,0 | 10,1 | 4,8 | 2,6 | 5,7 | 9,3 |
| e reservatórios observados | 3,8 | 6,8 | 13,2 | 14,4 | 10,2 | 8,0 | 14,0 | 5,6 | 0,9 | 8,2 | 8,4 |
| renováveis observadas, afluência média | 3,8 | 8,2 | 11,4 | 11,7 | 8,9 | 8,7 | 9,0 | 7,9 | 8,8 | 10,7 | 12,3 |

| armazenamento em 31/12, GW mês | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 131 | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 216 | 107 | 47 | 66 | 84 | 88 | 77 | 125 | 149 | 85 | 72 |
| renováveis observadas | 216 | 103 | 47 | 70 | 102 | 112 | 98 | 161 | 212 | 165 | 154 |
| e reservatórios observados | 216 | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 195 | 165 | 155 |
| renováveis observadas, afluência média | 226 | 84 | 76 | 91 | 125 | 122 | 125 | 128 | 143 | 129 | 131 |

| CMO, R$ de 2025/MWh | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 164 | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 505 | 1249 | 1030 | 669 | 609 | 757 | 374 | 279 | 628 | 917 |
| renováveis observadas | 0 | 505 | 1249 | 875 | 501 | 459 | 603 | 190 | 59 | 245 | 298 |
| e reservatórios observados | 0 | 593 | 1237 | 875 | 411 | 341 | 702 | 338 | 0 | 285 | 298 |
| renováveis observadas, afluência média | 0 | 690 | 780 | 628 | 358 | 406 | 351 | 374 | 350 | 533 | 504 |
