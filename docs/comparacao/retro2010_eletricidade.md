# Teste retroativo do despacho desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.

EMM-BR calibrado em 2010 (ONS) e rodado até 2025 com a carga, a capacidade e a afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo observado; e, por fim, a afluência realizada pela média de longo termo de 2010, que é o padrão da projeção. Erro médio: erro absoluto médio de 2011 a 2025 sobre a média do realizado. Passeio aleatório: o valor de 2010 mantido.

Rodadas: modelo `20261224-002449-208272_retro2010_eletricidade`; renováveis observadas `20261224-002450-186504_retro2010_eletricidade`; e reservatórios observados `20261224-002450-941193_retro2010_eletricidade`; renováveis observadas, afluência média `20261224-002451-988349_retro2010_eletricidade`.

## Erro médio da geração

| fonte (GW médios) | 2010 | 2025 | modelo | renováveis observadas | e reservatórios observados | renováveis observadas, afluência média | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|---:|
| hidráulica | 48,3 | 46,2 | 5,7% | 5,6% | 3,3% | 6,7% | 5,2% |
| gás | 2,8 | 4,3 | 71,5% | 43,1% | 28,9% | 50,9% | 48,2% |
| carvão | 0,7 | 1,2 | 59,9% | 51,7% | 56,1% | 82,9% | 50,3% |
| óleo | 0,4 | 0,0 | 88,3% | 89,1% | 77,3% | 99,9% | 76,3% |
| nuclear | 1,7 | 1,8 | 3,7% | 3,7% | 3,7% | 3,7% | 5,3% |
| biomassa | 0,3 | 3,0 | 42,8% | 0,0% | 0,0% | 0,0% | 84,4% |
| eólica | 0,2 | 13,2 | 25,4% | 1,9% | 1,9% | 1,9% | 97,0% |
| solar | 0,0 | 10,5 | 56,0% | 3,8% | 3,8% | 3,8% | 100,0% |
| gás, carvão e óleo | 3,8 | 5,5 | 61,5% | 37,7% | 24,3% | 44,2% | 49,9% |

Na solar, a base é nula: o passeio aleatório é zero e erra 100%.

## Trajetórias

| geração hidráulica, GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 48,3 | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 |
| modelo | 48,0 | 41,7 | 39,0 | 42,4 | 41,9 | 43,9 | 41,7 | 53,4 | 54,7 | 45,3 | 44,6 |
| renováveis observadas | 48,0 | 41,7 | 39,0 | 42,4 | 41,9 | 43,9 | 41,7 | 52,1 | 51,9 | 44,0 | 42,8 |
| e reservatórios observados | 48,0 | 48,5 | 44,0 | 41,2 | 43,9 | 46,1 | 40,2 | 47,3 | 51,9 | 45,8 | 44,6 |
| renováveis observadas, afluência média | 48,0 | 45,2 | 45,2 | 45,2 | 45,2 | 45,2 | 45,2 | 45,2 | 43,4 | 41,8 | 40,9 |

| gás, carvão e óleo, GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 3,8 | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| modelo | 3,8 | 13,5 | 14,7 | 13,8 | 14,2 | 13,0 | 16,9 | 4,1 | 5,5 | 18,0 | 18,1 |
| renováveis observadas | 3,8 | 13,6 | 14,7 | 13,3 | 12,2 | 10,2 | 12,5 | 0,9 | 0,9 | 10,0 | 10,2 |
| e reservatórios observados | 3,8 | 6,8 | 13,2 | 14,4 | 10,2 | 8,0 | 14,0 | 5,6 | 0,9 | 8,2 | 8,4 |
| renováveis observadas, afluência média | 3,8 | 10,1 | 12,0 | 10,4 | 8,9 | 8,9 | 9,0 | 7,7 | 9,4 | 12,1 | 12,1 |

| armazenamento em 31/12, GW mês | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 131 | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 174 | 153 | 131 |
| modelo | 216 | 131 | 131 | 135 | 135 | 135 | 135 | 135 | 135 | 135 | 135 |
| renováveis observadas | 216 | 131 | 131 | 135 | 135 | 135 | 135 | 150 | 162 | 162 | 162 |
| e reservatórios observados | 216 | 88 | 63 | 84 | 68 | 70 | 95 | 168 | 195 | 165 | 155 |
| renováveis observadas, afluência média | 226 | 131 | 131 | 131 | 131 | 131 | 131 | 131 | 154 | 158 | 158 |

| CMO, R$ de 2025/MWh | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 164 | 339 | 1469 | 917 | 525 | 280 | 678 | 33 | 0 | 108 | 234 |
| modelo | 0 | 1506 | 8217 | 875 | 863 | 679 | 1642 | 1038 | 795 | 1358 | 755 |
| renováveis observadas | 0 | 1506 | 8217 | 875 | 515 | 679 | 893 | 0 | 0 | 683 | 641 |
| e reservatórios observados | 0 | 878 | 1231 | 875 | 525 | 679 | 893 | 1038 | 0 | 683 | 641 |
| renováveis observadas, afluência média | 0 | 878 | 834 | 593 | 530 | 700 | 921 | 1132 | 740 | 747 | 641 |
