# Oferta de etanol (gerado)

Gerado por `scripts/calibrar_etanol.py`.

| | 2005 | 2010 | 2015 | 2018 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| preço do hidratado, R$ de 2025/l | 4,05 | 3,81 | 3,79 | 4,21 | 4,02 | 5,33 | 5,07 | 4,09 | 4,08 | 4,29 |
| etanol de cana, bilhões de l | 16,9 | 27,6 | 30,5 | 32,4 | 29,7 | 26,8 | 27,4 | 29,7 | 29,3 | 27,3 |
| etanol de milho, bilhões de l | 0,0 | 0,0 | 0,0 | 0,9 | 2,9 | 4,4 | 5,1 | 7,4 | 8,8 | 10,9 |

Desde 2005 o consumo cresceu 2,6 vezes, e o preço real, em 25 anos, voltou sempre para perto de R$ 4,08. É o sinal de uma oferta que cresce ao mesmo custo.

## Preço

Partidas de 2008 a 2024, até 10 anos à frente. As duas regras de oferta conhecem a demanda realizada. Erro em %.

| regra | média | 1 ano | 5 anos | 10 anos |
|---|---:|---:|---:|---:|
| preço do último ano | 9,3 | 6,3 | 7,2 | 12,6 |
| preço médio até a partida | 7,5 | 6,3 | 7,5 | 10,0 |
| média, com o desvio que se desfaz | 7,6 | 6,8 | 7,5 | 10,0 |
| oferta que responde ao preço (adotada) | 14,7 | 16,0 | 14,8 | 14,8 |
| oferta com a tendência de 5 anos, sem olhar a demanda | 37,3 | 14,9 | 32,0 | 67,0 |

- **A tendência que não olha a demanda** é o que a fase 5 fazia com o PDE. É a pior regra.
- **A regra adotada perde para o preço médio** quando a demanda é a realizada, porque ela já carrega os choques de safra. Fica porque o preço médio não responde ao petróleo nem à demanda; sem choques, as duas chegam ao mesmo lugar.
- Desvio do preço que sobra depois de um ano: 36%. Com a elasticidade de 0,75, a oferta cresce 0,48% para cada 1% de preço acima do de longo prazo.
- 2026: a produção da ANP até o mês 11 está 8,8% acima da de 2025, e o preço real, em R$ 4,14.

## Cana e milho

| etanol de cana | erro, % |
|---|---:|
| último ano | 9,7 |
| média de 3 anos | 9,5 |
| média de 5 anos (adotada) | 8,8 |
| tendência de 5 anos | 14,1 |
| segue a demanda | 12,2 |

A cana fica no máximo em 28,1 bilhões de litros, e o milho cobre o resto. Quando a demanda cai, as duas caem na mesma proporção (hipótese).
