# Teste retroativo do gás e da rodada completa desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2012. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: gás isolado `20261226-120136-647778_retro2010_gas`; completa `20261226-120137-246579_retro2010_completa`; completa, E&P do modelo `20261226-120144-941622_retro2010_completa_ep`.

## Erro médio

| série | 2012 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 69,8 | 64,0 | 0,0% | 16,4% | 18,6% | 13,9% |
| demanda térmica | 18,5 | 20,6 | – | 41,4% | 43,7% | 35,4% |
| demanda não térmica | 51,3 | 43,4 | – | 8,2% | 8,0% | 5,9% |
| oferta nacional | 37,7 | 47,1 | 1,6% | 1,6% | 55,2% | 17,1% |
| importação | 32,1 | 16,9 | 2,5% | 41,8% | 62,1% | 35,6% |
| importação por gasoduto | 24,6 | 10,8 | 24,6% | 36,9% | 55,6% | 36,2% |
| importação de GNL | 7,5 | 6,1 | 57,8% | 116,4% | 99,5% | 46,1% |

## Trajetórias

| demanda do mercado | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 69,8 | 105,4 | 107,9 | 98,4 | 87,8 | 84,9 | 68,0 | 57,6 | 66,9 | 81,3 |
| completa, E&P do modelo | 69,8 | 105,4 | 107,9 | 102,1 | 90,0 | 87,4 | 71,6 | 63,5 | 67,5 | 83,7 |

| demanda térmica | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 18,5 | 39,2 | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 18,5 | 52,6 | 55,6 | 45,8 | 35,6 | 31,3 | 14,3 | 4,5 | 12,3 | 25,6 |
| completa, E&P do modelo | 18,5 | 52,6 | 55,6 | 49,4 | 37,9 | 33,9 | 18,1 | 10,6 | 13,0 | 28,2 |

| importação | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 32,1 | 46,9 | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 32,1 | 47,5 | 45,0 | 26,9 | 24,5 | 41,8 | 20,8 | 13,8 | 19,5 | 15,5 |
| completa | 32,1 | 60,2 | 62,6 | 45,7 | 38,5 | 40,1 | 26,3 | 15,3 | 25,8 | 32,8 |
| completa, E&P do modelo | 32,2 | 59,6 | 58,0 | 27,2 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 37,7 | 45,7 | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa, E&P do modelo | 37,6 | 45,8 | 49,9 | 74,8 | 90,0 | 87,4 | 71,6 | 63,5 | 67,5 | 83,7 |

## Carga e geração na rodada completa

| GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 58,1 | 61,4 | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 58,1 | 61,3 | 60,3 | 61,3 | 63,1 | 65,6 | 67,6 | 69,8 | 71,5 | 73,9 | 3,5% |
| hidráulica, realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 50,2 | 42,5 | 40,5 | 41,3 | 43,3 | 42,7 | 48,5 | 47,4 | 44,2 | 42,3 | 5,8% |
| gás, carvão e óleo, realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 5,2 | 14,6 | 14,2 | 11,4 | 9,3 | 8,5 | 3,2 | 1,4 | 2,8 | 5,4 | 24,7% |

## Consumo na rodada completa

| série | completa | completa, E&P do modelo |
|---|---:|---:|
| Residencial | 2,1% | 2,1% |
| Comercial | 2,8% | 2,8% |
| Público | 6,5% | 6,5% |
| Agropecuário | 5,3% | 5,3% |
| Industrial | 3,1% | 3,1% |
| Não energético | 4,2% | 4,2% |
| Setor energético | 6,7% | 7,4% |
| Transportes: gás natural e eletricidade | 12,1% | 11,7% |
| Rodoviário (TDM-BR) | 6,3% | 6,3% |
| Biomassa | 2,8% | 2,8% |
| Carvão e outros | 5,3% | 5,3% |
| Derivados de petróleo | 9,5% | 9,5% |
| Eletricidade | 1,5% | 1,1% |
| Gás natural | 8,9% | 8,8% |
| Consumo coberto (total) | 2,7% | 2,9% |
