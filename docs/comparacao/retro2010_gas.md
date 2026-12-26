# Teste retroativo do gás e da rodada completa desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2010. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2010 mantido.

Rodadas: gás isolado `20261225-203348-524544_retro2010_gas`; completa `20261225-203349-192477_retro2010_completa`; completa, E&P do modelo `20261225-203357-635412_retro2010_completa_ep`.

## Erro médio

| série | 2010 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 57,4 | 64,0 | 0,0% | 5,3% | 5,3% | 21,5% |
| demanda térmica | 13,3 | 20,6 | – | 21,5% | 23,1% | 48,3% |
| demanda não térmica | 44,1 | 43,4 | – | 9,2% | 9,2% | 10,7% |
| oferta nacional | 26,7 | 47,1 | 4,4% | 4,4% | 23,5% | 39,4% |
| importação | 30,7 | 16,9 | 6,8% | 13,4% | 36,6% | 30,8% |
| importação por gasoduto | 23,9 | 10,8 | 26,7% | 25,6% | 29,6% | 29,0% |
| importação de GNL | 6,9 | 6,1 | 54,2% | 57,6% | 76,3% | 46,7% |

## Trajetórias

| demanda do mercado | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 57,4 | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 57,4 | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 57,4 | 66,7 | 89,0 | 90,5 | 80,8 | 72,6 | 79,7 | 56,8 | 52,4 | 57,4 | 69,8 |
| completa, E&P do modelo | 57,4 | 68,3 | 89,6 | 90,5 | 84,0 | 73,3 | 79,6 | 59,1 | 52,4 | 58,0 | 71,3 |

| demanda térmica | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 13,3 | 18,5 | 39,2 | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 13,3 | 21,9 | 42,8 | 44,9 | 35,1 | 27,2 | 33,2 | 10,1 | 6,4 | 10,0 | 21,4 |
| completa, E&P do modelo | 13,3 | 23,5 | 43,4 | 44,9 | 38,3 | 28,0 | 33,2 | 12,5 | 6,4 | 10,7 | 23,1 |

| importação | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 30,7 | 32,1 | 46,9 | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 30,7 | 33,9 | 49,6 | 47,1 | 29,4 | 26,8 | 43,9 | 22,8 | 15,8 | 21,4 | 17,8 |
| completa | 30,7 | 30,8 | 45,9 | 47,3 | 30,5 | 25,7 | 37,0 | 17,0 | 12,2 | 18,2 | 23,5 |
| completa, E&P do modelo | 30,7 | 27,8 | 46,0 | 44,4 | 25,4 | 12,1 | 13,2 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 26,7 | 37,7 | 45,7 | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 26,7 | 35,9 | 43,1 | 43,2 | 50,3 | 47,0 | 42,7 | 39,8 | 40,3 | 39,2 | 46,2 |
| completa | 26,7 | 35,9 | 43,1 | 43,2 | 50,3 | 47,0 | 42,7 | 39,8 | 40,3 | 39,2 | 46,2 |
| completa, E&P do modelo | 26,7 | 40,5 | 43,5 | 46,1 | 58,5 | 61,2 | 66,5 | 59,1 | 52,4 | 58,0 | 71,3 |

## Carga e geração na rodada completa

| GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 54,1 | 58,1 | 61,4 | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 54,1 | 57,0 | 60,2 | 59,2 | 60,1 | 61,9 | 64,4 | 66,4 | 68,5 | 70,3 | 72,5 | 4,6% |
| hidráulica, realizado | 48,3 | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 48,0 | 47,9 | 43,3 | 40,6 | 41,7 | 45,3 | 42,6 | 48,0 | 45,9 | 43,4 | 41,6 | 5,4% |
| gás, carvão e óleo, realizado | 3,8 | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 3,8 | 6,4 | 12,7 | 13,0 | 9,8 | 6,2 | 7,4 | 2,6 | 1,8 | 2,6 | 5,0 | 15,7% |

## Consumo na rodada completa

| série | completa | completa, E&P do modelo |
|---|---:|---:|
| Residencial | 3,2% | 3,2% |
| Comercial | 3,4% | 3,4% |
| Público | 5,2% | 5,2% |
| Agropecuário | 4,3% | 4,3% |
| Industrial | 2,0% | 2,0% |
| Não energético | 6,7% | 6,7% |
| Setor energético | 8,7% | 10,8% |
| Transportes: gás natural e eletricidade | 12,0% | 11,6% |
| Rodoviário (TDM-BR) | 4,0% | 4,0% |
| Biomassa | 5,7% | 5,7% |
| Carvão e outros | 6,1% | 6,1% |
| Derivados de petróleo | 4,2% | 4,2% |
| Eletricidade | 3,8% | 2,6% |
| Gás natural | 7,0% | 6,9% |
| Consumo coberto (total) | 1,7% | 1,9% |
