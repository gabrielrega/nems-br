# Teste retroativo do gás e da rodada completa desde 2015 (fase 5, etapa 3)

Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.

NGMM-BR calibrado em 2015. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio aleatório: o valor de 2015 mantido.

Rodadas: gás isolado `20261227-191345-483323_retro_gas`; completa `20261227-191345-872165_retro_completa`; completa, E&P do modelo `20261227-191349-194334_retro_completa_ep`.

## Erro médio

| série | 2015 | 2025 | gás isolado | completa | completa, E&P do modelo | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | 90,3 | 64,0 | 0,0% | 7,9% | 7,4% | 29,4% |
| demanda térmica | 37,8 | 20,6 | – | 20,9% | 18,3% | 72,9% |
| demanda não térmica | 52,5 | 43,4 | – | 10,4% | 10,3% | 9,5% |
| oferta nacional | 45,6 | 47,1 | 1,9% | 1,9% | 32,4% | 6,8% |
| importação | 44,7 | 16,9 | 3,5% | 21,5% | 52,1% | 84,8% |
| importação por gasoduto | 27,7 | 10,8 | 31,0% | 42,8% | 46,3% | 64,7% |
| importação de GNL | 17,0 | 6,1 | 78,2% | 79,5% | 95,2% | 147,3% |

## Trajetórias

| demanda do mercado | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| gás isolado | 90,3 | 79,7 | 73,7 | 86,6 | 62,6 | 56,0 | 60,6 | 64,0 |
| completa | 90,3 | 82,2 | 74,2 | 76,7 | 61,7 | 60,9 | 66,9 | 74,5 |
| completa, E&P do modelo | 90,3 | 82,7 | 74,2 | 79,8 | 62,2 | 60,8 | 67,9 | 74,4 |

| demanda térmica | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 37,8 | 28,6 | 24,0 | 36,6 | 13,5 | 10,5 | 16,9 | 20,6 |
| completa | 37,8 | 29,7 | 22,2 | 23,1 | 8,1 | 8,1 | 12,5 | 19,0 |
| completa, E&P do modelo | 37,8 | 30,2 | 22,2 | 26,3 | 8,6 | 8,1 | 13,5 | 19,0 |

| importação | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 44,7 | 26,0 | 23,8 | 40,9 | 21,3 | 15,7 | 19,6 | 16,9 |
| gás isolado | 44,7 | 26,6 | 24,1 | 41,5 | 20,5 | 13,5 | 19,2 | 15,2 |
| completa | 44,7 | 29,1 | 24,6 | 31,6 | 19,7 | 18,3 | 25,6 | 25,7 |
| completa, E&P do modelo | 44,7 | 32,8 | 23,0 | 15,0 | 0,0 | 0,0 | 0,0 | 0,0 |

| oferta nacional | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 45,6 | 53,6 | 49,9 | 45,6 | 41,2 | 40,3 | 41,0 | 47,1 |
| gás isolado | 45,6 | 53,1 | 49,6 | 45,1 | 42,0 | 42,6 | 41,4 | 48,8 |
| completa | 45,6 | 53,1 | 49,6 | 45,1 | 42,0 | 42,6 | 41,4 | 48,8 |
| completa, E&P do modelo | 45,6 | 49,9 | 51,3 | 64,9 | 62,2 | 60,8 | 67,9 | 74,4 |

## Carga e geração na rodada completa

| GW médios | 2015 | 2017 | 2019 | 2021 | 2022 | 2023 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga, realizado | 61,2 | 62,7 | 64,6 | 68,5 | 68,8 | 73,7 | 79,0 | 79,7 | |
| carga, modelo | 61,2 | 62,1 | 64,5 | 66,9 | 69,0 | 72,0 | 74,4 | 76,8 | 2,0% |
| hidráulica, realizado | 43,5 | 45,1 | 46,8 | 42,6 | 50,0 | 50,5 | 48,8 | 46,2 | |
| hidráulica, modelo | 43,4 | 44,2 | 46,5 | 44,9 | 50,3 | 48,5 | 46,9 | 46,4 | 2,6% |
| gás, carvão e óleo, realizado | 12,3 | 8,9 | 7,1 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 | |
| gás, carvão e óleo, modelo | 12,2 | 9,3 | 7,5 | 7,7 | 2,9 | 2,9 | 3,8 | 5,2 | 15,4% |

## Consumo na rodada completa

| série | completa | completa, E&P do modelo |
|---|---:|---:|
| Residencial | 1,9% | 1,9% |
| Comercial | 5,0% | 5,0% |
| Público | 3,9% | 3,9% |
| Agropecuário | 2,5% | 2,5% |
| Industrial | 2,9% | 2,9% |
| Não energético | 4,2% | 4,2% |
| Setor energético | 19,4% | 22,0% |
| Transportes: gás natural e eletricidade | 14,8% | 14,7% |
| Rodoviário (TDM-BR) | 4,4% | 4,4% |
| Biomassa | 8,6% | 8,6% |
| Carvão e outros | 3,6% | 3,6% |
| Derivados de petróleo | 3,9% | 3,9% |
| Eletricidade | 1,0% | 1,5% |
| Gás natural | 10,3% | 11,6% |
| Consumo coberto (total) | 2,9% | 3,1% |
