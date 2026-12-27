# Teste retroativo do gás e da rodada completa desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2012. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: gás isolado `20261227-191318-888865_retro_gas`; completa `20261227-191319-283105_retro_completa`; completa, E&P do modelo `20261227-191323-101976_retro_completa_ep`.

## Erro médio

| série | 2012 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 69,8 | 64,0 | 0,0% | 17,3% | 19,5% | 13,9% |
| demanda térmica | 18,5 | 20,6 | – | 41,5% | 45,0% | 35,4% |
| demanda não térmica | 51,3 | 43,4 | – | 7,5% | 7,4% | 5,9% |
| oferta nacional | 37,7 | 47,1 | 1,6% | 1,6% | 56,7% | 17,1% |
| importação | 32,1 | 16,9 | 2,5% | 44,2% | 62,1% | 35,6% |
| importação por gasoduto | 24,6 | 10,8 | 24,6% | 39,2% | 55,6% | 36,2% |
| importação de GNL | 7,5 | 6,1 | 57,8% | 119,6% | 99,6% | 46,1% |

## Trajetórias

| demanda do mercado | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 69,8 | 105,3 | 107,5 | 99,8 | 89,5 | 86,3 | 68,3 | 62,9 | 67,3 | 84,2 |
| completa, E&P do modelo | 69,8 | 105,4 | 107,5 | 101,5 | 91,3 | 90,2 | 73,7 | 65,0 | 69,1 | 84,1 |

| demanda térmica | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 18,5 | 39,2 | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 18,5 | 52,6 | 55,6 | 47,7 | 37,9 | 33,2 | 15,1 | 10,4 | 13,0 | 28,9 |
| completa, E&P do modelo | 18,5 | 52,6 | 55,6 | 49,4 | 39,8 | 37,1 | 20,6 | 12,7 | 15,0 | 28,9 |

| importação | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 32,1 | 46,9 | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 32,1 | 47,5 | 45,0 | 26,9 | 24,5 | 41,8 | 20,8 | 13,8 | 19,5 | 15,5 |
| completa | 32,1 | 60,2 | 62,2 | 47,1 | 40,3 | 41,5 | 26,6 | 20,7 | 26,2 | 35,7 |
| completa, E&P do modelo | 32,2 | 59,5 | 57,7 | 26,7 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 37,7 | 45,7 | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa, E&P do modelo | 37,6 | 45,8 | 49,9 | 74,8 | 91,3 | 90,2 | 73,7 | 65,0 | 69,1 | 84,1 |

## Carga e geração na rodada completa

| GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 58,1 | 61,4 | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 58,1 | 61,4 | 60,3 | 61,1 | 63,4 | 65,7 | 67,9 | 70,8 | 73,3 | 75,7 | 2,9% |
| hidráulica, realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 50,2 | 42,6 | 40,5 | 41,3 | 43,5 | 43,0 | 48,7 | 47,3 | 45,6 | 43,3 | 5,4% |
| gás, carvão e óleo, realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 5,2 | 14,6 | 14,2 | 11,2 | 9,3 | 8,4 | 3,4 | 2,5 | 3,0 | 6,0 | 23,3% |

## Consumo na rodada completa

| série | completa | completa, E&P do modelo |
|---|---:|---:|
| Residencial | 1,5% | 1,5% |
| Comercial | 2,8% | 2,8% |
| Público | 4,7% | 4,7% |
| Agropecuário | 5,3% | 5,3% |
| Industrial | 3,1% | 3,1% |
| Não energético | 4,2% | 4,2% |
| Setor energético | 7,0% | 8,1% |
| Transportes: gás natural e eletricidade | 12,2% | 11,9% |
| Rodoviário (TDM-BR) | 6,3% | 6,3% |
| Biomassa | 2,8% | 2,8% |
| Carvão e outros | 5,3% | 5,3% |
| Derivados de petróleo | 9,5% | 9,5% |
| Eletricidade | 1,0% | 0,9% |
| Gás natural | 9,3% | 10,8% |
| Consumo coberto (total) | 2,8% | 3,2% |
