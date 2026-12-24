# Câmbio real: história e cenários (gerado)

Gerado por `scripts/calibrar_cambio.py`. R$ de 2025 por US$ de 2025, média do ano (BCB, IPCA e CPI-U).

| 1999 | 2002 | 2005 | 2008 | 2011 | 2015 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4,48 | 6,26 | 4,35 | 3,16 | 2,57 | 4,14 | 4,14 | 5,62 | 5,38 | 5,51 | 5,59 |

Em 2026, até o mês 11: média de 5,15; no último mês, 5,58. O nível de 2025 é mais fraco para o real do que o de 81% dos anos desde 1999.

## Cenários

| entrada `cenario_cambio` | de onde vem | nível | contra 2025 |
|---|---|---:|---:|
| `referencia` | nível de 2025, constante | 5,59 | 0% |
| `valorizado` | média de 1999 a 2025 | 4,22 | -24% |
| `desvalorizado` | maior média anual, 2002 | 6,26 | +12% |
| um número, como `4.8` | escolha de quem roda | – | – |

O câmbio fica no nível de 2025 até 2026 e chega ao do cenário em 2030 (hipótese).

## Por que a referência é constante

Erro médio, %, partidas de 2004 a 2024:

| regra | 1 ano | 3 anos | 5 anos | 10 anos | todos |
|---|---:|---:|---:|---:|---:|
| último nível | 10 | 20 | 27 | 33 | 27 |
| média | 28 | 33 | 35 | 26 | 28 |
| metade | 17 | 23 | 30 | 28 | 26 |
