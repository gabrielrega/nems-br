# Teste retroativo do despacho desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2010 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2010, que é o padrão da projeção. Erro médio: erro absoluto médio de 2011 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2010 mantido.

Rodadas: modelo `20261224-000721-576980_retro2010_eletricidade`; renováveis observadas `20261224-000722-519774_retro2010_eletricidade`; e reservatórios observados `20261224-000723-243846_retro2010_eletricidade`; renováveis observadas, afluência média `20261224-000724-063204_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2010 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 48,3 | 46,2 | 6,4% | 5,0% | 6,8% | 7,0% | 5,2% |
| gás | 2,8 | 4,3 | 35,6% | 33,0% | 39,3% | 44,0% | 48,2% |
| carvão | 0,7 | 1,2 | 40,0% | 37,5% | 43,0% | 47,1% | 50,3% |
| óleo | 0,4 | 0,0 | 80,1% | 57,9% | 76,3% | 76,3% | 76,3% |
| nuclear | 1,7 | 1,8 | 3,7% | 3,7% | 3,7% | 3,7% | 5,3% |
| biomassa | 0,3 | 3,0 | 42,8% | 0,0% | 0,0% | 0,0% | 84,4% |
| eólica | 0,2 | 13,2 | 25,4% | 2,8% | 2,8% | 2,8% | 97,0% |
| solar | 0,0 | 10,5 | 56,0% | 5,4% | 5,4% | 5,4% | 100,0% |
| gás, carvão e óleo | 3,8 | 5,5 | 36,9% | 33,9% | 40,4% | 45,6% | 49,9% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 48,3 | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 48,0 | 46,9 | 44,9 | 49,8 | 47,3 | 47,3 | 47,9 | 52,9 | 53,6 | 52,3 | 51,1 |
| renováveis observadas | 48,0 | 47,0 | 44,9 | 49,8 | 46,9 | 46,8 | 47,3 | 49,1 | 47,8 | 46,5 | 45,4 |
| e reservatórios observados | 48,0 | 51,6 | 50,0 | 48,5 | 50,3 | 50,3 | 47,9 | 49,1 | 49,2 | 50,6 | 49,7 |
| renováveis observadas, afluência média | 48,0 | 50,3 | 51,0 | 50,6 | 50,3 | 50,3 | 50,3 | 49,1 | 47,9 | 47,6 | 46,8 |

| gás, carvão e óleo, GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 3,8 | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 3,8 | 8,3 | 12,5 | 6,5 | 8,8 | 9,6 | 10,7 | 4,6 | 6,6 | 10,9 | 10,8 |
| renováveis observadas | 3,8 | 8,4 | 12,3 | 5,9 | 7,2 | 7,3 | 6,9 | 3,8 | 5,2 | 7,9 | 8,2 |
| e reservatórios observados | 3,8 | 3,8 | 7,2 | 7,1 | 3,8 | 3,8 | 6,3 | 3,8 | 3,8 | 3,8 | 3,8 |
| renováveis observadas, afluência média | 3,8 | 5,0 | 6,2 | 5,0 | 3,8 | 3,8 | 3,9 | 3,8 | 5,0 | 6,8 | 6,7 |

| armazenamento em 31/12, GW mês | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 131 | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 216 | 232 | 232 | 232 | 232 | 232 | 232 | 238 | 238 | 238 | 238 |
| renováveis observadas | 216 | 231 | 231 | 231 | 231 | 231 | 232 | 261 | 261 | 261 | 261 |
| e reservatórios observados | 216 | 132 | 63 | 84 | 68 | 86 | 95 | 187 | 220 | 183 | 162 |
| renováveis observadas, afluência média | 226 | 226 | 226 | 226 | 226 | 226 | 232 | 242 | 242 | 242 | 242 |

| CMO, R$ de 2025/MWh | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 164 | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 1024 | 1090 | 496 | 304 | 683 | 713 | 420 | 299 | 4174 | 3902 |
| renováveis observadas | 0 | 1024 | 1090 | 496 | 304 | 402 | 701 | 0 | 310 | 458 | 326 |
| e reservatórios observados | 0 | 0 | 727 | 520 | 0 | 0 | 893 | 0 | 0 | 0 | 0 |
| renováveis observadas, afluência média | 0 | 556 | 499 | 375 | 0 | 0 | 173 | 0 | 438 | 512 | 443 |
