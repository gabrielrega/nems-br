# Teste retroativo do E&P desde 2015 (fase 5, etapa 3)

Gerado por `scripts/comparar_ep.py`. Leitura em `docs/retro.md`.

HSM-BR com a referência do PDE 2024, que começa em 2015, na escala da ANP de 2015, e o Brent realizado. Depois de 2024, a referência é a extrapolação que a projeção usa depois de 2035. Erro médio: erro absoluto médio sobre a média do realizado.

Rodadas: E&P isolado `20261227-191340-245453_retro_ep`; integrada com o E&P do modelo `20261227-191340-407527_retro_oferta_ep`; integrada com a produção realizada `20261227-191342-177142_retro_oferta`.

## Erro médio

| série | anos | modelo | sem resposta ao preço | só a reserva do PDE | passeio aleatório |
|---|---|---:|---:|---:|---:|
| petróleo | 2016–2024, horizonte do PDE | 29,3% | 30,5% | 16,7% | 16,1% |
| petróleo | 2025–2025, extrapolação | 37,4% | 40,6% | 0,1% | 35,3% |
| petróleo | todos | 30,3% | 31,7% | 14,6% | 18,5% |
| gás disponível | 2016–2024, horizonte do PDE | 36,4% | 38,5% | 15,2% | 6,6% |
| gás disponível | 2025–2025, extrapolação | 80,3% | 87,5% | 3,3% | 6,6% |
| gás disponível | todos | 41,0% | 43,6% | 13,9% | 6,6% |

## Trajetórias

| petróleo, mil b/d | 2015 | 2016 | 2019 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| realizado | 2437 | 2510 | 2788 | 3022 | 3358 | 3770 |
| modelo | 2437 | 2651 | 3365 | 4342 | 4845 | 5179 |
| sem resposta ao preço | 2437 | 2651 | 3366 | 4392 | 4973 | 5300 |
| só a reserva do PDE | 2437 | 2651 | 3298 | 3740 | 3683 | 3766 |
| passeio aleatório | 2437 | 2437 | 2437 | 2437 | 2437 | 2437 |

| gás disponível, milhões de m³/d | 2015 | 2016 | 2019 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| realizado | 55,9 | 56,3 | 60,8 | 51,5 | 50,6 | 59,8 |
| modelo | 55,9 | 61,9 | 62,8 | 82,3 | 99,4 | 107,9 |
| sem resposta ao preço | 55,9 | 61,9 | 62,9 | 83,6 | 104,0 | 112,2 |
| só a reserva do PDE | 55,9 | 61,9 | 60,5 | 66,5 | 58,3 | 57,8 |
| passeio aleatório | 55,9 | 55,9 | 55,9 | 55,9 | 55,9 | 55,9 |

| Brent esperado, US$/b | 2015 | 2016 | 2019 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| realizado | 92 | 95 | 83 | 57 | 61 | 70 |
| PDE | 92 | 95 | 90 | 79 | 92 | 97 |

## Rodada integrada

O que muda quando a produção de petróleo sai do modelo, e não da ANP.

| exportação líquida de petróleo, mil b/d | 2015 | 2016 | 2019 | 2022 | 2024 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|
| realizado | 413 | 618 | 983 | 1071 | 1459 | 1677 | |
| com a produção realizada | 413 | 457 | 725 | 949 | 1285 | 1697 | 212 |
| com o E&P do modelo | 413 | 597 | 1302 | 2269 | 2772 | 3106 | 754 |

| consumo, erro médio | com a produção realizada | com o E&P do modelo |
|---|---:|---:|
| Setor energético | 19,4% | 22,0% |
| Eletricidade | 1,0% | 1,5% |
| Gás natural | 10,2% | 11,6% |
| Consumo coberto (total) | 2,9% | 3,1% |
