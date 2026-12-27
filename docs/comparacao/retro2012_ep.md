# Teste retroativo do E&P desde 2012 (fase 5, etapa 3)

Gerado por `scripts/comparar_ep.py`. Leitura em `docs/retro.md`.

HSM-BR com a referência do PDE 2021, que começa em 2012, na escala da ANP de 2012, e o Brent realizado. Depois de 2021, a referência é a extrapolação que a projeção usa depois de 2035. Erro médio: erro absoluto médio sobre a média do realizado.

Rodadas: E&P isolado `20261227-191312-966431_retro_ep`; integrada com o E&P do modelo `20261227-191313-141358_retro_oferta_ep`; integrada com a produção realizada `20261227-191315-323028_retro_oferta`.

## Erro médio

| série | anos | modelo | sem resposta ao preço | só a reserva do PDE | passeio aleatório |
|---|---|---:|---:|---:|---:|
| petróleo | 2013–2021, horizonte do PDE | 39,3% | 42,6% | 8,1% | 19,9% |
| petróleo | 2022–2025, extrapolação | 62,1% | 73,9% | 30,6% | 39,2% |
| petróleo | todos | 47,7% | 54,1% | 16,4% | 27,0% |
| gás disponível | 2013–2021, horizonte do PDE | 58,3% | 62,3% | 6,1% | 19,0% |
| gás disponível | 2022–2025, extrapolação | 177,7% | 198,2% | 15,9% | 13,3% |
| gás disponível | todos | 93,3% | 102,2% | 8,9% | 17,3% |

## Trajetórias

| petróleo, mil b/d | 2012 | 2013 | 2016 | 2019 | 2021 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| realizado | 2061 | 2024 | 2510 | 2788 | 2905 | 3022 | 3770 |
| modelo | 2061 | 2057 | 3149 | 4489 | 4675 | 4948 | 6101 |
| sem resposta ao preço | 2061 | 2057 | 3151 | 4636 | 4977 | 5342 | 6438 |
| só a reserva do PDE | 2042 | 2026 | 2286 | 2457 | 2329 | 2337 | 2364 |
| passeio aleatório | 2061 | 2061 | 2061 | 2061 | 2061 | 2061 | 2061 |

| gás disponível, milhões de m³/d | 2012 | 2013 | 2016 | 2019 | 2021 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| realizado | 46,4 | 52,1 | 56,3 | 60,8 | 55,2 | 51,5 | 59,8 |
| modelo | 46,4 | 50,5 | 77,3 | 118,7 | 123,9 | 132,3 | 166,7 |
| sem resposta ao preço | 46,4 | 50,5 | 77,4 | 122,8 | 132,1 | 143,1 | 176,1 |
| só a reserva do PDE | 45,9 | 49,8 | 56,9 | 62,5 | 60,3 | 60,9 | 63,1 |
| passeio aleatório | 46,4 | 46,4 | 46,4 | 46,4 | 46,4 | 46,4 | 46,4 |

| Brent esperado, US$/b | 2012 | 2013 | 2016 | 2019 | 2021 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| realizado | 70 | 75 | 95 | 83 | 64 | 57 | 70 |
| PDE | 70 | 75 | 96 | 110 | 104 | 100 | 99 |

## Rodada integrada

O que muda quando a produção de petróleo sai do modelo, e não da ANP.

| exportação líquida de petróleo, mil b/d | 2012 | 2013 | 2016 | 2019 | 2021 | 2022 | 2025 | erro médio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 237 | -24 | 618 | 983 | 1160 | 1071 | 1677 | |
| com a produção realizada | 237 | 120 | 448 | 717 | 835 | 940 | 1688 | 193 |
| com o E&P do modelo | 237 | 153 | 1087 | 2418 | 2604 | 2866 | 4019 | 1207 |

| consumo, erro médio | com a produção realizada | com o E&P do modelo |
|---|---:|---:|
| Setor energético | 7,0% | 8,1% |
| Eletricidade | 1,0% | 0,9% |
| Gás natural | 9,3% | 10,9% |
| Consumo coberto (total) | 2,9% | 3,2% |
