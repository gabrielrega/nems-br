# Carros eletrificados: ritmo de difusão (gerado)

Gerado por `scripts/calibrar_eletrificados.py`. Participação dos elétricos e híbridos plug-in nas vendas de carros (IEA, 2012–2025). Uma equação para os países que já passaram de 3%: variação anual do logito = a + b · logito.

- a = 0.236 (erro-padrão 0.053), b = -0.082 (0.025), 174 observações de 32 países.
- Ritmos lento e rápido: `a` somado ao primeiro e ao terceiro quartil dos resíduos médios de cada país (-0.146 e +0.072).
- O Brasil fica fora da estimação.

## Origem móvel (2018 a 2024, até 2025)

Erro médio absoluto e viés da participação, em pontos percentuais.

| horizonte | caminho | viés | mesmo passo do último ano | viés | sem crescimento |
|---:|---:|---:|---:|---:|---:|
| 1 | 4.8 | 1.2 | 4.9 | -0.0 | 5.9 |
| 2 | 9.8 | 4.4 | 8.8 | 1.3 | 10.7 |
| 3 | 15.4 | 7.8 | 12.9 | 1.2 | 15.8 |
| 4 | 20.8 | 9.8 | 17.2 | 0.8 | 21.1 |
| 5 | 18.1 | 3.6 | 19.3 | -5.5 | 28.3 |
| 6 | 14.5 | -6.7 | 21.7 | -17.3 | 34.0 |
| 7 | 14.6 | -5.0 | 22.8 | -18.7 | 37.5 |

Até quatro anos à frente, o caminho não ganha da reta, e superestima em 1 a 10 pontos: as vendas pararam em vários países em 2023 e 2024. A partir de cinco anos, erra menos.

## Caminho do Brasil, % das vendas de leves (sem a resposta à gasolina)

| ano | lento | referência | rápido |
|---|---:|---:|---:|
| 2026 | 15 | 15 | 15 |
| 2028 | 21 | 26 | 29 |
| 2030 | 28 | 40 | 46 |
| 2035 | 44 | 67 | 77 |
| 2040 | 56 | 81 | 89 |
| 2050 | 68 | 91 | 95 |

Observado: 1.0% em 2022, 2.4% em 2023, 5.0% em 2024, 7.1% em 2025, 14.6% em 2026 (2026 até novembro).

## Eletricidade

Consumo que a frota estimada daria com 0.17 kWh/km nos elétricos, contra o do transporte rodoviário no BEN, 10³ tep. A quilometragem por idade é a do inventário do MMA. O modelo parte do BEN e usa a frota para o crescimento.

| ano | frota | BEN |
|---|---:|---:|
| 2021 | 5 | 4 |
| 2022 | 9 | 8 |
| 2023 | 16 | 15 |
| 2024 | 36 | 32 |
| 2025 | 70 | 64 |

## Comparação com o PDE 2035

O PDE não entra na calibração. Ele põe os eletrificados em 8% da frota em 2035, o que o modelo antigo traduzia em 15% das vendas daquele ano. Em 2026, até novembro, os eletrificados já são 21% das vendas.
