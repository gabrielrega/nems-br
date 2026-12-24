# Teste retroativo do despacho desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2012 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2012, que é o padrão da projeção. Erro médio: erro absoluto médio de 2013 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: modelo `20261224-002505-873365_retro2010_eletricidade`; renováveis observadas `20261224-002506-846486_retro2010_eletricidade`; e reservatórios observados `20261224-002507-539288_retro2010_eletricidade`; renováveis observadas, afluência média `20261224-002508-287326_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2012 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 50,2 | 46,2 | 5,5% | 5,6% | 5,1% | 6,0% | 8,0% |
| gás | 3,5 | 4,3 | 83,7% | 48,8% | 45,3% | 44,4% | 39,0% |
| carvão | 0,8 | 1,2 | 80,9% | 61,1% | 68,6% | 72,2% | 43,0% |
| óleo | 0,8 | 0,0 | 106,8% | 87,4% | 76,7% | 99,8% | 80,6% |
| nuclear | 1,8 | 1,8 | 4,2% | 4,2% | 4,2% | 4,2% | 5,6% |
| biomassa | 0,6 | 3,0 | 54,3% | 0,0% | 0,0% | 0,0% | 76,1% |
| eólica | 0,4 | 13,2 | 30,9% | 1,5% | 1,5% | 1,5% | 94,4% |
| solar | 0,0 | 10,5 | 56,0% | 3,3% | 3,3% | 3,3% | 100,0% |
| gás, carvão e óleo | 5,2 | 5,5 | 73,9% | 36,2% | 33,6% | 35,9% | 39,4% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 50,2 | 38,3 | 42,5 | 41,1 | 43,1 | 41,2 | 52,2 | 54,6 | 44,3 | 44,0 |
| renováveis observadas | 50,2 | 38,3 | 42,5 | 41,1 | 43,1 | 41,2 | 52,0 | 51,7 | 42,6 | 41,8 |
| e reservatórios observados | 50,2 | 43,3 | 41,0 | 43,0 | 45,2 | 39,7 | 46,0 | 51,7 | 44,3 | 43,5 |
| renováveis observadas, afluência média | 50,2 | 45,6 | 45,6 | 45,6 | 45,6 | 45,6 | 45,6 | 43,2 | 41,6 | 40,8 |

| gás, carvão e óleo, GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 5,2 | 16,8 | 14,2 | 15,5 | 14,3 | 18,1 | 6,1 | 6,6 | 19,8 | 19,8 |
| renováveis observadas | 5,2 | 16,8 | 13,2 | 13,1 | 11,0 | 13,0 | 1,0 | 1,0 | 11,1 | 11,1 |
| e reservatórios observados | 5,2 | 14,0 | 14,7 | 11,1 | 8,9 | 14,5 | 6,9 | 1,0 | 9,4 | 9,4 |
| renováveis observadas, afluência média | 5,2 | 11,6 | 10,1 | 8,5 | 8,5 | 8,6 | 7,3 | 9,4 | 12,1 | 12,1 |

| armazenamento em 31/12, GW mês | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 149 | 88 | 90 | 90 | 90 | 90 | 90 | 94 | 94 | 94 |
| renováveis observadas | 149 | 88 | 90 | 90 | 90 | 90 | 93 | 130 | 130 | 130 |
| e reservatórios observados | 149 | 63 | 84 | 68 | 70 | 95 | 168 | 200 | 172 | 159 |
| renováveis observadas, afluência média | 213 | 88 | 88 | 88 | 88 | 88 | 88 | 116 | 122 | 122 |

| CMO, R$ de 2025/MWh | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 9713 | 883 | 814 | 1031 | 1346 | 715 | 551 | 8419 | 1025 |
| renováveis observadas | 0 | 9713 | 883 | 353 | 447 | 584 | 0 | 0 | 489 | 419 |
| e reservatórios observados | 0 | 1229 | 906 | 353 | 447 | 584 | 687 | 0 | 489 | 419 |
| renováveis observadas, afluência média | 0 | 546 | 393 | 353 | 461 | 602 | 678 | 485 | 489 | 422 |
