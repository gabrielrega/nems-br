# Teste retroativo do despacho desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2012 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2012, que é o padrão da projeção. Erro médio: erro absoluto médio de 2013 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: modelo `20261224-000725-931124_retro2010_eletricidade`; renováveis observadas `20261224-000726-841915_retro2010_eletricidade`; e reservatórios observados `20261224-000727-532825_retro2010_eletricidade`; renováveis observadas, afluência média `20261224-000728-312173_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2012 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 50,2 | 46,2 | 8,7% | 5,3% | 6,8% | 7,0% | 8,0% |
| gás | 3,5 | 4,3 | 39,0% | 30,8% | 39,0% | 39,0% | 39,0% |
| carvão | 0,8 | 1,2 | 43,6% | 29,2% | 31,9% | 45,4% | 43,0% |
| óleo | 0,8 | 0,0 | 80,0% | 80,0% | 80,0% | 80,0% | 80,6% |
| nuclear | 1,8 | 1,8 | 4,2% | 4,2% | 4,2% | 4,2% | 5,6% |
| biomassa | 0,6 | 3,0 | 54,3% | 0,0% | 0,0% | 0,0% | 76,1% |
| eólica | 0,4 | 13,2 | 30,9% | 2,9% | 2,9% | 2,9% | 94,4% |
| solar | 0,0 | 10,5 | 56,0% | 5,9% | 5,9% | 5,9% | 100,0% |
| gás, carvão e óleo | 5,2 | 5,5 | 39,7% | 33,7% | 37,0% | 40,3% | 39,4% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 50,2 | 45,8 | 51,5 | 49,6 | 48,0 | 48,9 | 53,2 | 55,5 | 53,0 | 51,0 |
| renováveis observadas | 50,2 | 45,8 | 50,5 | 48,1 | 46,4 | 47,3 | 47,8 | 47,7 | 47,2 | 45,5 |
| e reservatórios observados | 50,2 | 50,8 | 50,4 | 48,9 | 48,9 | 48,0 | 47,8 | 47,7 | 49,3 | 48,5 |
| renováveis observadas, afluência média | 50,2 | 52,0 | 50,5 | 48,9 | 48,9 | 49,0 | 47,8 | 47,7 | 48,6 | 47,8 |

| gás, carvão e óleo, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 5,2 | 11,9 | 5,2 | 6,9 | 9,5 | 10,4 | 5,2 | 5,7 | 11,2 | 12,8 |
| renováveis observadas | 5,2 | 11,4 | 5,2 | 6,0 | 7,7 | 6,9 | 5,2 | 5,2 | 7,4 | 8,2 |
| e reservatórios observados | 5,2 | 6,4 | 5,3 | 5,2 | 5,2 | 6,2 | 5,2 | 5,2 | 5,2 | 5,2 |
| renováveis observadas, afluência média | 5,2 | 5,2 | 5,2 | 5,2 | 5,2 | 5,2 | 5,2 | 5,2 | 5,9 | 5,9 |

| armazenamento em 31/12, GW mês | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 149 | 185 | 190 | 199 | 219 | 219 | 247 | 247 | 247 | 247 |
| renováveis observadas | 149 | 188 | 193 | 210 | 231 | 239 | 259 | 259 | 259 | 259 |
| e reservatórios observados | 149 | 63 | 84 | 86 | 102 | 95 | 189 | 231 | 183 | 162 |
| renováveis observadas, afluência média | 213 | 217 | 218 | 235 | 240 | 240 | 240 | 240 | 240 | 240 |

| CMO, R$ de 2025/MWh | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 530 | 0 | 202 | 263 | 533 | 0 | 258 | 377 | 411 |
| renováveis observadas | 0 | 530 | 0 | 201 | 247 | 330 | 0 | 0 | 277 | 209 |
| e reservatórios observados | 0 | 341 | 351 | 0 | 0 | 341 | 0 | 0 | 0 | 0 |
| renováveis observadas, afluência média | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 195 | 195 |
