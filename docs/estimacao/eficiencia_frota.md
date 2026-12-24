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

## Gasolina em 2035, modelo e PDE

| | modelo | PDE |
|---|---:|---:|
| gasolina C, milhões de tep | 28,6 | 29,6 |
| etanol hidratado, milhões de tep | 16,9 | 17,1 |
| energia Otto, 2025 = 1 | 1,01 | 1,06 |

No modelo, a energia Otto varia 1% até 2035: a frota Otto efetiva, -8%, por causa dos carros elétricos, e a energia por veículo, 9%, puxada pela renda. A proximidade com o PDE é coincidência: ele tem muito menos elétricos e um uso que cresce menos.

## Cenários de eficiência

Entrada `ganho_eficiencia`, % ao ano nos carros novos. Referência: 1%, a hipótese da EPE.

| ganho dos carros novos | consumo por km da frota, 2035 (2050) | gasolina A, milhões de tep | emissões da gasolina, Mt | emissões totais, Mt |
|---|---:|---:|---:|---:|
| 0% | 0,93 (0,90) | 22,3 (17,5) | 66,3 (52,0) | 510,7 (672,2) |
| 1% | 0,91 (0,79) | 21,6 (15,4) | 64,2 (45,8) | 508,6 (665,9) |
| 2% | 0,88 (0,69) | 21,0 (13,7) | 62,3 (40,8) | 506,6 (660,8) |
| 3% | 0,86 (0,61) | 20,4 (12,3) | 60,5 (36,6) | 504,8 (656,6) |
