# Ponta do sistema (gerado)

Gerado por `scripts/avaliar_ponta.py`. A hora crítica do mês é a de maior carga líquida (carga menos eólica e solar), nos dados por hora do ONS.

## Quantos anos usar

Razão entre a carga da hora crítica de cada mês e a carga média do ano, prevista de 1 a 5 anos antes com a carga média conhecida. Erro em %.

| regra | anos previstos | erro médio | viés |
|---|---|---:|---:|
| último ano | 2014 a 2026 | 3,8 | 1,3 |
| média de 2 anos | 2014 a 2026 | 3,6 | 1,6 |
| média de 3 anos | 2014 a 2026 | 3,5 | 1,7 |
| média de 4 anos (adotada) | 2014 a 2026 | 3,6 | 1,8 |
| média de 8 anos | 2014 a 2026 | 4,0 | 2,1 |
| último ano | 2021 a 2026 | 4,5 | 2,2 |
| média de 2 anos | 2021 a 2026 | 4,3 | 2,6 |
| média de 3 anos | 2021 a 2026 | 4,3 | 2,9 |
| média de 4 anos (adotada) | 2021 a 2026 | 4,3 | 3,1 |
| média de 8 anos | 2021 a 2026 | 4,4 | 3,6 |

## A hora crítica mudou

| | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| carga da hora crítica do ano ÷ carga média | 1,32 | 1,36 | 1,34 | 1,39 | 1,36 | 1,23 | 1,28 | 1,29 | 1,22 | 1,27 | 1,28 |
| hora mais comum de dezembro a março | 15h | 14h | 14h | 14h | 14h | 15h | 18h | 20h | 20h | 20h | 20h |

## Balanço na hora crítica, GW

Folga = potência que havia (hidrelétricas em operação, térmicas disponíveis, eólica e solar das 10 horas críticas) menos a carga com 5% de reserva. Não conta PCH nem bagaço, que somam de 3 a 7 GW. A hidrelétrica em operação é um piso: máquina parada por falta de carga não aparece.

| | jan | fev | mar | abr | mai | jun | jul | ago | set | out | nov | dez |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 1,8 | 6,4 | 9,3 | 7,2 | 6,1 | -1,0 | -3,9 | -3,2 | -5,1 | -0,7 | 1,1 | 8,4 |
| 2022 | 9,1 | 10,9 | 17,5 | 15,2 | 15,4 | 10,5 | 12,0 | 9,0 | 13,9 | 12,5 | 12,8 | 16,9 |
| 2023 | 19,1 | 19,3 | 15,5 | 15,7 | 16,8 | 14,7 | 16,1 | 11,2 | 10,2 | 10,1 | 1,9 | 1,8 |
| 2024 | 9,5 | 11,9 | 15,9 | 14,5 | 12,4 | 11,3 | 7,2 | 7,4 | 1,2 | 2,2 | 7,6 | 8,2 |
| 2025 | 9,8 | 12,8 | 14,1 | 11,1 | 14,9 | 16,0 | 14,2 | 10,3 | 12,9 | 12,1 | 11,5 | 15,2 |
| 2026 | 16,3 | 12,1 | 13,6 | 18,2 | 16,6 | 16,9 | 13,7 | 15,5 | 14,3 | 10,2 | 13,5 | 17,3 |

## Hidrelétrica na ponta, GW

Maior soma da potência em operação em uma hora do mês.

| | jan | fev | mar | abr | mai | jun | jul | ago | set | out | nov | dez |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 69,2 | 74,3 | 76,1 | 70,7 | 70,5 | 62,1 | 57,9 | 57,3 | 58,3 | 56,9 | 64,5 | 68,2 |
| 2022 | 77,1 | 78,3 | 79,7 | 80,3 | 75,1 | 73,3 | 71,7 | 69,3 | 70,7 | 70,3 | 73,9 | 78,5 |
| 2023 | 81,7 | 83,7 | 85,2 | 84,4 | 79,9 | 76,1 | 71,9 | 73,8 | 75,9 | 75,2 | 74,0 | 74,1 |
| 2024 | 80,4 | 90,8 | 90,5 | 87,9 | 81,2 | 75,8 | 69,2 | 65,0 | 66,5 | 67,9 | 74,2 | 78,2 |
| 2025 | 88,3 | 90,2 | 85,9 | 85,2 | 81,2 | 77,8 | 73,9 | 69,4 | 71,2 | 73,2 | 78,1 | 80,9 |
| 2026 | 88,0 | 91,7 | 90,7 | 91,4 | 88,4 | 86,2 | 82,4 | 81,7 | 79,1 | 79,4 | 82,1 | 88,0 |
| `seca` (adotado): o pior de 2023 a 2026 | 80,4 | 83,7 | 85,2 | 84,4 | 79,9 | 75,8 | 69,2 | 65,0 | 66,5 | 67,9 | 74,0 | 74,1 |
| `media`: a média de 2023 a 2026 | 84,6 | 89,1 | 88,0 | 87,2 | 82,7 | 79,0 | 74,4 | 72,5 | 73,2 | 73,9 | 77,1 | 80,3 |
| `crise`: 2021 | 69,2 | 74,3 | 76,1 | 70,7 | 70,5 | 62,1 | 57,9 | 57,3 | 58,3 | 56,9 | 64,5 | 68,2 |
