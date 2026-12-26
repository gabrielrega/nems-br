# Duas regras que faltavam nas demandas (gerado)

Gerado por `scripts/avaliar_demandas_fase5.py`.

## Divisão regional (TDM-10)

O modelo repartia o consumo Otto pela população de cada região. O Nordeste e o Norte ganharam participação bem além disso: foram de 20,4% em 2010 para 24,7% em 2025. A nova regra leva adiante a tendência da parcela de cada região, perdendo força a cada ano.

A janela, o amortecimento e a fração foram escolhidos só com partidas de 1999 a 2007 e alvos até 2010. O teste usa partidas de 2010 em diante.

| erro médio das parcelas | regra escolhida (janela, amortecimento, fração) | seleção: fixa | seleção: regra | teste: fixa | teste: regra | p, 5 anos à frente |
|---|---|---:|---:|---:|---:|---:|
| Otto | 10 anos, 0,9, 1,0 | 5,9% | 4,5% | 3,8% | 3,1% | 0,22 |
| diesel | 10 anos, 1,0, 0,5 | 4,0% | 3,9% | 4,6% | 4,9% | 0,70 |

**Entra só no ciclo Otto.** No diesel ela não reduz o erro do teste, e a divisão fica como estava.

## Segmento industrial "outros" (DEM-14)

De 2010 a 2025 a produção física atribuída ao segmento caiu 24% e o consumo subiu 30%. O segmento reúne o que o BEN não classifica nos outros dez, e por isso passa a seguir o PIB, sem coeficiente estimado.

| motor | erro médio, partidas de 2010 a 2024 |
|---|---:|
| produção física | 16,0% |
| PIB | 6,6% |
| constante | 11,0% |

- **A escolha foi feita depois de ver o erro.** De 2002 a 2010 os dois motores não se distinguiam: o consumo subiu 31%, a produção 24% e o PIB 37%. Quem estivesse em 2010 não saberia qual usar.
- O PIB ainda fica abaixo do consumo, que cresce mais que a economia desde 2020.
