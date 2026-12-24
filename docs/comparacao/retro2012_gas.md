# Teste retroativo do gás e da rodada completa desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2012. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2012 mantido.

Rodadas: gás isolado `20261224-000247-946375_retro2010_gas`; completa `20261224-000248-347350_retro2010_completa`; completa, E&P do modelo `20261224-000251-785338_retro2010_completa_ep`.

## Erro médio

| série | 2012 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 69,8 | 64,0 | 0,0% | 12,7% | 12,6% | 13,9% |
| demanda térmica | 18,5 | 20,6 | – | 29,1% | 28,7% | 35,4% |
| demanda não térmica | 51,3 | 43,4 | – | 6,6% | 6,4% | 5,9% |
| oferta nacional | 37,7 | 47,1 | 1,6% | 1,6% | 44,9% | 17,1% |
| importação | 32,1 | 16,9 | 2,5% | 31,2% | 72,4% | 35,6% |
| importação por gasoduto | 24,6 | 10,8 | 24,6% | 38,3% | 68,8% | 36,2% |
| importação de GNL | 7,5 | 6,1 | 57,8% | 80,1% | 88,9% | 46,1% |

## Trajetórias

| demanda do mercado | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 69,8 | 91,5 | 70,3 | 70,4 | 78,3 | 71,3 | 71,0 | 70,0 | 71,6 | 73,1 |
| completa, E&P do modelo | 69,8 | 92,0 | 70,3 | 70,3 | 78,2 | 71,1 | 70,8 | 69,8 | 71,4 | 73,7 |

| demanda térmica | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 18,5 | 39,2 | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 18,5 | 38,9 | 18,5 | 18,5 | 27,0 | 18,5 | 18,5 | 18,5 | 18,5 | 19,0 |
| completa, E&P do modelo | 18,5 | 39,4 | 18,5 | 18,5 | 27,0 | 18,5 | 18,5 | 18,5 | 18,5 | 19,9 |

| importação | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 32,1 | 46,9 | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 32,1 | 47,5 | 45,0 | 26,9 | 24,5 | 41,8 | 20,8 | 13,8 | 19,5 | 15,5 |
| completa | 32,1 | 46,3 | 25,0 | 17,7 | 29,1 | 26,5 | 29,2 | 27,8 | 30,5 | 24,6 |
| completa, E&P do modelo | 32,2 | 46,1 | 20,4 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 37,7 | 45,7 | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa | 37,7 | 45,2 | 45,3 | 52,7 | 49,3 | 44,8 | 41,7 | 42,3 | 41,1 | 48,5 |
| completa, E&P do modelo | 37,6 | 45,8 | 49,9 | 70,3 | 78,2 | 71,1 | 70,8 | 69,8 | 71,4 | 73,7 |

## Carga e geração na rodada completa

| GW médios | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 58,1 | 61,4 | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 58,1 | 61,0 | 59,6 | 60,4 | 62,2 | 64,6 | 66,3 | 68,1 | 69,9 | 72,1 | 5,1% |
| hidráulica, realizado | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 50,2 | 45,8 | 48,8 | 45,9 | 44,3 | 44,7 | 45,2 | 42,5 | 41,2 | 41,1 | 7,6% |
| gás, carvão e óleo, realizado | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 5,2 | 11,0 | 5,2 | 5,9 | 7,4 | 5,5 | 5,2 | 5,2 | 5,2 | 5,9 | 30,6% |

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
| Transportes: gás natural e eletricidade | 12,8% | 12,1% |
| Rodoviário (TDM-BR) | 3,4% | 3,4% |
| Biomassa | 3,4% | 3,4% |
| Carvão e outros | 5,4% | 5,4% |
| Derivados de petróleo | 4,8% | 4,8% |
| Eletricidade | 3,0% | 1,8% |
| Gás natural | 7,3% | 7,1% |
| Consumo coberto (total) | 1,1% | 1,1% |
