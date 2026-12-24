# Teste retroativo do gás e da rodada completa desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2010. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2010 mantido.

Rodadas: gás isolado `20261224-000232-579912_retro2010_gas`; completa `20261224-000233-003841_retro2010_completa`; completa, E&P do modelo `20261224-000237-177260_retro2010_completa_ep`.

## Erro médio

| série | 2010 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 57,4 | 64,0 | 0,0% | 15,1% | 14,5% | 21,5% |
| demanda térmica | 13,3 | 20,6 | – | 33,0% | 31,1% | 48,3% |
| demanda não térmica | 44,1 | 43,4 | – | 10,3% | 10,4% | 10,7% |
| oferta nacional | 26,7 | 47,1 | 4,4% | 4,4% | 22,2% | 39,4% |
| importação | 30,7 | 16,9 | 6,8% | 32,5% | 66,8% | 30,8% |
| importação por gasoduto | 23,9 | 10,8 | 26,7% | 28,1% | 60,8% | 29,0% |
| importação de GNL | 6,9 | 6,1 | 54,2% | 83,2% | 87,3% | 46,7% |

## Trajetórias

| demanda do mercado | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 57,4 | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 57,4 | 69,8 | 92,7 | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 57,4 | 68,8 | 83,9 | 59,8 | 60,2 | 64,1 | 58,7 | 58,4 | 57,6 | 59,0 | 66,7 |
| completa, E&P do modelo | 57,4 | 68,8 | 84,6 | 61,1 | 62,3 | 64,5 | 58,6 | 58,3 | 57,5 | 59,5 | 67,0 |

| demanda térmica | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 13,3 | 18,5 | 39,2 | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 13,3 | 24,4 | 38,4 | 15,2 | 15,7 | 19,9 | 13,4 | 13,3 | 13,3 | 13,3 | 20,2 |
| completa, E&P do modelo | 13,3 | 24,4 | 39,1 | 16,5 | 17,8 | 20,4 | 13,4 | 13,3 | 13,3 | 14,0 | 20,7 |

| importação | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 30,7 | 32,1 | 46,9 | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 30,7 | 33,9 | 49,6 | 47,1 | 29,4 | 26,8 | 43,9 | 22,8 | 15,8 | 21,4 | 17,8 |
| completa | 30,7 | 32,8 | 40,8 | 16,6 | 9,9 | 17,2 | 16,0 | 18,6 | 17,3 | 19,8 | 20,4 |
| completa, E&P do modelo | 30,7 | 28,3 | 41,1 | 15,0 | 3,8 | 3,3 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 26,7 | 37,7 | 45,7 | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 26,7 | 35,9 | 43,1 | 43,2 | 50,3 | 47,0 | 42,7 | 39,8 | 40,3 | 39,2 | 46,2 |
| completa | 26,7 | 35,9 | 43,1 | 43,2 | 50,3 | 47,0 | 42,7 | 39,8 | 40,3 | 39,2 | 46,2 |
| completa, E&P do modelo | 26,7 | 40,5 | 43,5 | 46,1 | 58,5 | 61,2 | 58,6 | 58,3 | 57,5 | 59,5 | 67,0 |

## Carga e geração na rodada completa

| GW médios | 2010 | 2012 | 2014 | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 54,1 | 58,1 | 61,4 | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 54,1 | 56,6 | 59,4 | 58,1 | 58,9 | 60,7 | 63,1 | 64,8 | 66,5 | 68,3 | 70,4 | 6,4% |
| hidráulica, realizado | 48,3 | 50,2 | 44,7 | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 48,0 | 46,5 | 44,5 | 48,3 | 45,0 | 44,0 | 44,2 | 45,1 | 42,4 | 40,9 | 39,8 | 7,2% |
| gás, carvão e óleo, realizado | 3,8 | 5,2 | 12,5 | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 3,8 | 7,4 | 10,7 | 4,2 | 5,3 | 6,1 | 4,5 | 3,8 | 3,8 | 3,8 | 5,5 | 35,3% |

## Consumo na rodada completa

| série | completa | completa, E&P do modelo |
|---|---:|---:|
| Residencial | 3,2% | 3,2% |
| Comercial | 3,4% | 3,4% |
| Público | 5,2% | 5,2% |
| Agropecuário | 4,3% | 4,3% |
| Industrial | 1,1% | 1,1% |
| Não energético | 6,7% | 6,7% |
| Setor energético | 8,8% | 10,8% |
| Transportes: gás natural e eletricidade | 12,1% | 11,7% |
| Rodoviário (TDM-BR) | 4,0% | 4,0% |
| Biomassa | 5,3% | 5,3% |
| Carvão e outros | 6,2% | 6,2% |
| Derivados de petróleo | 3,3% | 3,3% |
| Eletricidade | 5,6% | 4,4% |
| Gás natural | 5,8% | 5,7% |
| Consumo coberto (total) | 1,0% | 1,0% |
