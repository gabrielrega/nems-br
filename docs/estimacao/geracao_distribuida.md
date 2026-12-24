# Geração distribuída: histórico, mercado e difusão (gerado)

Gerado por `scripts/calibrar_renovaveis.py`. Capacidade do cadastro da ANEEL pela data de conexão; as conexões chegam ao cadastro com atraso, então o último ano está incompleto. Preço da Greener, tarifa real do IPCA, consumo do BEN (2026 repete 2025).

| ano | GW | retorno, anos | mercado de referência, GW |
|---|---:|---:|---:|
| 2015 | 0.0 | 13.6 | 2 |
| 2016 | 0.1 | 13.3 | 2 |
| 2017 | 0.3 | 11.8 | 4 |
| 2018 | 0.7 | 9.0 | 9 |
| 2019 | 2.4 | 7.1 | 17 |
| 2020 | 5.8 | 6.1 | 23 |
| 2021 | 11.4 | 5.3 | 29 |
| 2022 | 20.2 | 4.9 | 34 |
| 2023 | 28.9 | 4.4 | 44 |
| 2024 | 39.4 | 3.3 | 64 |
| 2025 | 49.7 | 3.2 | 68 |
| 2026 | 57.0 | 3.1 | 69 |

## O histórico não identifica o mercado

Ajuste de `p` e `q` com o mercado potencial fixo em cada valor (GW, antes do retorno). O erro é a soma dos quadrados dos acréscimos. O melhor ajuste é um mercado pequeno, quase esgotado, porque os acréscimos pararam de crescer em 2025; um mercado três vezes maior ajusta um pouco pior e leva a 2050 muito diferente. Por isso o mercado vem do consumo: a potência que geraria tudo o que residências, comércio, setor público e agropecuária consomem, vezes a parcela com telhado próprio (referência) ou a mesma acrescida da geração remota de hoje (amplo). A referência é a que erra menos na origem móvel, abaixo.

| potencial | p | q | erro |
|---:|---:|---:|---:|
| 150 | 0.061 | 0.776 | 0.085 |
| 200 | 0.078 | 0.427 | 0.226 |
| 300 | 0.061 | 0.222 | 0.305 |
| 400 | 0.048 | 0.166 | 0.324 |
| 600 | 0.033 | 0.123 | 0.336 |

## Origem móvel (2020 a 2025, até 2026)

Erro médio absoluto da capacidade, em %. Retorno e consumo observados.

| horizonte | difusão, referência | difusão, amplo | mesmo acréscimo do último ano | sem crescimento |
|---:|---:|---:|---:|---:|
| 1 | 10 | 14 | 8 | 30 |
| 2 | 21 | 37 | 15 | 51 |
| 3 | 34 | 71 | 21 | 65 |
| 4 | 41 | 108 | 28 | 76 |
| 5 | 30 | 117 | 43 | 84 |
| 6 | 21 | 106 | 54 | 90 |
| média | 24 | 58 | 20 | 56 |

## Comparação com o PDE 2035

O PDE não entra na calibração. Ele parte de 40.0 GW no fim de 2025 e põe 44.2 no fim de 2026. O cadastro da ANEEL tem 49.7 e 57.0 (até 23 de dezembro).
