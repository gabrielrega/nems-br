# Teste retroativo do gás e da rodada completa desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2012. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: gás isolado `20261224-002510-103394_retro2010_gas`; completa `20261224-002510-526588_retro2010_completa`; completa, E&P do modelo `20261224-002514-114559_retro2010_completa_ep`.

## Erro médio

| série | 2012 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 69,8 | 64,0 | 0,0% | 9,1% | 11,9% | 13,9% |
| demanda térmica | 18,5 | 20,6 | – | 27,8% | 30,1% | 35,4% |
| demanda não térmica | 51,3 | 43,4 | – | 6,6% | 6,4% | 5,9% |
| oferta nacional | 37,7 | 47,1 | 1,6% | 1,6% | 46,3% | 17,1% |
| importação | 32,1 | 16,9 | 2,5% | 24,9% | 62,4% | 35,6% |
| importação por gasoduto | 24,6 | 10,8 | 24,6% | 28,1% | 55,5% | 36,2% |
| importação de GNL | 7,5 | 6,1 | 57,8% | 79,3% | 95,1% | 46,1% |

## Trajetórias

| demanda do mercado | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 69,8 | 104,8 | 98,2 | 94,2 | 83,6 | 87,9 | 54,8 | 53,8 | 64,1 | 71,6 |
| completa, E&P do modelo | 69,8 | 104,7 | 99,2 | 97,6 | 88,4 | 93,0 | 54,7 | 53,7 | 69,2 | 76,8 |

| demanda térmica | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 18,5 | 39,2 | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 18,5 | 52,3 | 46,6 | 42,3 | 32,3 | 35,2 | 2,4 | 2,4 | 11,0 | 17,6 |
| completa, E&P do modelo | 18,5 | 52,3 | 47,5 | 45,7 | 37,3 | 40,4 | 2,4 | 2,4 | 16,3 | 23,0 |

| importação | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 32,1 | 46,9 | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 32,1 | 47,5 | 45,0 | 26,9 | 24,5 | 41,8 | 20,8 | 13,8 | 19,5 | 15,5 |
| completa | 32,1 | 59,6 | 52,9 | 41,4 | 34,3 | 43,1 | 13,1 | 11,6 | 23,0 | 23,1 |
| completa, E&P do modelo | 32,2 | 58,9 | 49,3 | 22,7 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 37,7 | 45,7 | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa, E&P do modelo | 37,6 | 45,8 | 49,9 | 74,8 | 88,4 | 93,0 | 54,7 | 53,7 | 69,2 | 76,8 |

## Carga e geração na rodada completa

| GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 58,1 | 61,4 | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 58,1 | 61,0 | 59,6 | 60,4 | 62,2 | 64,6 | 66,3 | 68,1 | 69,9 | 72,1 | 5,1% |
| hidráulica, realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 50,2 | 38,3 | 42,5 | 41,1 | 43,0 | 41,0 | 49,4 | 46,2 | 41,3 | 40,6 | 6,4% |
| gás, carvão e óleo, realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 5,2 | 16,8 | 11,5 | 10,7 | 8,7 | 9,3 | 1,0 | 1,0 | 4,2 | 5,5 | 23,5% |

## Consumo na rodada completa

| série | completa | completa, E&P do modelo |
|---|---:|---:|
| Residencial | 2,2% | 2,2% |
| Comercial | 2,8% | 2,8% |
| Público | 6,5% | 6,5% |
| Agropecuário | 5,3% | 5,3% |
| Industrial | 1,5% | 1,5% |
| Não energético | 4,2% | 4,2% |
| Setor energético | 6,7% | 7,4% |
| Transportes: gás natural e eletricidade | 12,3% | 11,8% |
| Rodoviário (TDM-BR) | 3,4% | 3,4% |
| Biomassa | 3,4% | 3,4% |
| Carvão e outros | 5,4% | 5,4% |
| Derivados de petróleo | 4,8% | 4,8% |
| Eletricidade | 3,0% | 1,8% |
| Gás natural | 7,3% | 7,1% |
| Consumo coberto (total) | 1,1% | 1,1% |
