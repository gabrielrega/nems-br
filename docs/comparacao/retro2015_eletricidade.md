# Teste retroativo do despacho desde 2015 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2015 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2015, que é o padrão da projeção. Erro médio: erro absoluto médio de 2016 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2015 mantido.

Rodadas: modelo `20261227-170500-166447_retro_eletricidade`; renováveis observadas `20261227-170501-472633_retro_eletricidade`; e reservatórios observados `20261227-170502-574287_retro_eletricidade`; renováveis observadas, afluência média `20261227-170503-378534_retro_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2015 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 43,5 | 46,2 | 4,1% | 2,2% | 2,3% | 5,4% | 7,7% |
| gás | 8,1 | 4,3 | 32,6% | 24,4% | 24,4% | 37,1% | 71,4% |
| carvão | 2,0 | 1,2 | 70,1% | 37,5% | 34,1% | 46,4% | 51,2% |
| óleo | 2,1 | 0,0 | 66,5% | 73,9% | 73,9% | 74,0% | 349,7% |
| nuclear | 1,7 | 1,8 | 3,8% | 3,8% | 3,8% | 3,8% | 5,0% |
| biomassa | 1,5 | 3,0 | 26,8% | 0,0% | 0,0% | 0,0% | 44,3% |
| eólica | 2,2 | 13,2 | 18,3% | 3,8% | 3,8% | 3,8% | 71,9% |
| solar | 0,0 | 10,5 | 56,0% | 6,5% | 6,5% | 6,5% | 100,0% |
| gás, carvão e óleo | 12,3 | 5,5 | 35,6% | 19,4% | 20,4% | 40,1% | 87,4% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 43,4 | 44,6 | 47,8 | 47,0 | 50,8 | 54,3 | 51,9 | 48,0 |
| renováveis observadas | 43,4 | 43,5 | 46,6 | 45,7 | 50,1 | 50,1 | 49,8 | 46,0 |
| e reservatórios observados | 43,4 | 45,6 | 48,1 | 42,2 | 48,7 | 50,1 | 46,5 | 45,8 |
| renováveis observadas, afluência média | 43,4 | 47,9 | 49,3 | 49,9 | 49,0 | 47,5 | 47,1 | 45,7 |

| gás, carvão e óleo, GW médios | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 12,2 | 10,6 | 8,1 | 10,5 | 5,4 | 4,5 | 9,8 | 13,1 |
| renováveis observadas | 12,2 | 10,6 | 7,5 | 8,5 | 2,9 | 2,9 | 5,0 | 8,1 |
| e reservatórios observados | 12,2 | 8,5 | 6,0 | 12,0 | 4,3 | 2,9 | 8,2 | 8,4 |
| renováveis observadas, afluência média | 12,2 | 6,2 | 4,8 | 4,3 | 4,0 | 5,5 | 7,7 | 8,5 |

| armazenamento em 31/12, GW mês | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 87 | 116 | 119 | 97 | 148 | 184 | 116 | 95 |
| renováveis observadas | 87 | 130 | 141 | 128 | 186 | 237 | 173 | 150 |
| e reservatórios observados | 87 | 68 | 70 | 95 | 168 | 200 | 171 | 158 |
| renováveis observadas, afluência média | 197 | 151 | 148 | 158 | 162 | 173 | 157 | 150 |

| CMO, R$ de 2025/MWh | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 570 | 524 | 754 | 392 | 171 | 587 | 862 |
| renováveis observadas | 0 | 444 | 351 | 453 | 157 | 27 | 275 | 435 |
| e reservatórios observados | 0 | 406 | 316 | 1136 | 305 | 0 | 507 | 435 |
| renováveis observadas, afluência média | 0 | 312 | 322 | 268 | 259 | 275 | 373 | 435 |
