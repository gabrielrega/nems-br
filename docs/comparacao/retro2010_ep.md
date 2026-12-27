# Teste retroativo do E&P desde 2010 (fase 5, etapa 3)

Gerado por `scripts/comparar_ep.py`. Leitura em `docs/retro.md`.

HSM-BR com a referência do PDE 2019, que começa em 2010, na escala da ANP de 2010, e o Brent realizado. Depois de 2019, a referência é a extrapolação que a projeção usa depois de 2035. Erro médio: erro absoluto médio sobre a média do realizado.

Rodadas: E&P isolado `20261227-191242-517050_retro_ep`; integrada com o E&P do modelo `20261227-191242-690971_retro_oferta_ep`; integrada com a produção realizada `20261227-191245-139023_retro_oferta`.

## Erro médio

| série | anos | modelo | sem resposta ao preço | só a reserva do PDE | passeio aleatório |
|---|---|---:|---:|---:|---:|
| petróleo | 2011–2019, horizonte do PDE | 53,7% | 53,5% | 15,1% | 13,8% |
| petróleo | 2020–2025, extrapolação | 59,8% | 74,5% | 48,5% | 36,4% |
| petróleo | todos | 56,6% | 63,5% | 30,9% | 24,6% |
| gás disponível | 2011–2019, horizonte do PDE | 15,5% | 15,4% | 27,5% | 36,8% |
| gás disponível | 2020–2025, extrapolação | 74,7% | 93,6% | 63,7% | 36,1% |
| gás disponível | todos | 39,1% | 46,5% | 41,9% | 36,5% |

## Trajetórias

| petróleo, mil b/d | 2010 | 2013 | 2016 | 2019 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| realizado | 2055 | 2024 | 2510 | 2788 | 3022 | 3770 |
| modelo | 2055 | 3177 | 4023 | 4523 | 4960 | 5894 |
| sem resposta ao preço | 2055 | 3177 | 3967 | 4651 | 5487 | 6377 |
| só a reserva do PDE | 2013 | 2668 | 2525 | 2036 | 1707 | 1431 |
| passeio aleatório | 2055 | 2055 | 2055 | 2055 | 2055 | 2055 |

| gás disponível, milhões de m³/d | 2010 | 2013 | 2016 | 2019 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| realizado | 34,5 | 52,1 | 56,3 | 60,8 | 51,5 | 59,8 |
| modelo | 34,5 | 55,5 | 69,3 | 79,2 | 89,8 | 110,7 |
| sem resposta ao preço | 34,5 | 55,5 | 68,3 | 81,9 | 101,0 | 121,1 |
| só a reserva do PDE | 34,0 | 47,7 | 40,1 | 27,6 | 20,3 | 15,0 |
| passeio aleatório | 34,5 | 34,5 | 34,5 | 34,5 | 34,5 | 34,5 |

| Brent esperado, US$/b | 2010 | 2013 | 2016 | 2019 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| realizado | 52 | 75 | 95 | 83 | 57 | 70 |
| PDE | 52 | 75 | 81 | 101 | 104 | 105 |

## Rodada integrada

O que muda quando a produção de petróleo sai do modelo, e não da ANP.

| exportação líquida de petróleo, mil b/d | 2010 | 2013 | 2016 | 2019 | 2022 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|
| realizado | 293 | -24 | 618 | 983 | 1071 | 1677 | |
| com a produção realizada | 293 | 174 | 514 | 783 | 1006 | 1754 | 160 |
| com o E&P do modelo | 293 | 1327 | 2026 | 2518 | 2944 | 3878 | 1483 |

| consumo, erro médio | com a produção realizada | com o E&P do modelo |
|---|---:|---:|
| Setor energético | 9,0% | 13,0% |
| Eletricidade | 3,6% | 2,4% |
| Gás natural | 7,5% | 9,9% |
| Consumo coberto (total) | 1,8% | 2,1% |
