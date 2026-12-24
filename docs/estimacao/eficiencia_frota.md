# Eficiência dos veículos leves por safra (gerado)

Gerado por `scripts/avaliar_eficiencia.py`. Consumo por km de cada safra: Inventário de emissões veiculares (IEMA, MMA e CCAC, 2025), tabela 22.

## O consumo por km caiu, e o consumo por carro não

Índices, 2025 = 1. A frota é pesada pelo uso (FRT-4).

| | 2002 | 2010 | 2015 | 2020 | 2025 |
|---|---:|---:|---:|---:|---:|
| consumo por km, carros novos | 1,33 | 1,18 | 1,10 | 0,98 | 1,00 |
| consumo por km, frota | 1,20 | 1,17 | 1,12 | 1,06 | 1,00 |
| energia por veículo da frota Otto | 0,88 | 0,95 | 0,95 | 0,81 | 1,00 |
| uso implícito (energia / consumo por km) | 0,73 | 0,81 | 0,84 | 0,77 | 1,00 |

A frota melhorou 1,0% ao ano de 2010 a 2025. Posto na equação da intensidade de uso com coeficiente livre, o consumo por km sai com 0,03 (erro-padrão 0,14). Se a eficiência reduzisse a energia na mesma proporção, seria 1.

## Origem móvel

Erro médio da energia por veículo, %, partidas de 2010 a 2024, com renda, preços e consumo por km realizados e coeficientes só do passado.

| | 1 ano | 3 anos | 5 anos | 10 anos | todos |
|---|---:|---:|---:|---:|---:|
| sem a eficiência (adotada) | 2,5 | 3,1 | 3,5 | 2,7 | 3,2 |
| com a eficiência, coeficiente 1 | 2,9 | 4,1 | 4,4 | 8,2 | 5,2 |
| passeio aleatório | 2,6 | 5,6 | 6,9 | 4,9 | 5,4 |

## De onde vem o desvio da gasolina em 2035

Gasolina C: 36,5 milhões de tep no modelo e 29,6 no PDE, 23% a mais.

| fator | modelo | PDE | contribuição |
|---|---:|---:|---:|
| energia Otto, 2025 = 1 | 1,18 | 1,06 | 50% |
| hidratado na energia Otto | 31,5% | 36,6% | 37% |
| nível de 2025 | 45,2 | 44,0 | 13% |

No modelo, a energia Otto cresce 18%: a frota, 9%, e a energia por veículo, 8%, puxada pela renda.

O volume de hidratado é quase o mesmo: 16,8 milhões de tep no modelo e 17,1 no PDE. A parcela dele é menor porque o total é maior. O desvio nasce, então, quase todo na energia Otto.

## Cenários de eficiência

Entrada `ganho_eficiencia`, % ao ano nos carros novos. Referência: 1%, a hipótese da EPE.

| ganho dos carros novos | consumo por km da frota, 2035 (2050) | gasolina A, milhões de tep | emissões da gasolina, Mt | emissões totais, Mt |
|---|---:|---:|---:|---:|
| 0% | 0,94 (0,92) | 28,7 (41,2) | 85,3 (122,4) | 515,1 (659,4) |
| 1% | 0,90 (0,78) | 27,6 (34,8) | 81,9 (103,4) | 511,7 (640,3) |
| 2% | 0,87 (0,67) | 26,5 (29,4) | 78,8 (87,4) | 508,6 (624,3) |
| 3% | 0,84 (0,58) | 25,5 (24,9) | 75,9 (74,1) | 505,6 (610,9) |
