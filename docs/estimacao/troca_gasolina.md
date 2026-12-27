# Nafta que passa para a gasolina (gerado)

Gerado por `scripts/avaliar_troca_gasolina.py`. Equação REF-11 em `docs/rastreabilidade/lfmm.md`.

Com a carga certa, os rendimentos fixos erravam a gasolina para menos e a nafta para mais: as refinarias passaram nafta para a gasolina quando a demanda dela subiu. A parcela da nafta na soma das duas passou de 34% em 2001 para 10% em 2017 e estava em 15% em 2025.

    s(t) = s(base) + b · [x(t) − x(base)],  com x = demanda de gasolina A / (gasolina A + nafta)

| ano base | b, com os anos até ele | piso e máximo observado |
|---|---:|---:|
| 2010 | -0,39 | 5% a 35% |
| 2012 | -0,39 | 5% a 35% |
| 2015 | -0,46 | 5% a 35% |
| 2025 | -0,47 | 5% a 35% |

## Origem móvel, partidas de 2008 a 2024

Erro médio da parcela, em pontos percentuais: 3,1 com b só do passado, 2,4 com a amostra toda e 6,1 no passeio aleatório. A demanda e a soma das duas são as realizadas.

| anos à frente | RMSE relativo ao passeio aleatório, b do passado | p (Diebold-Mariano) |
|---:|---:|---:|
| 1 | 0,83 | 0,28 |
| 3 | 0,61 | 0,03 |
| 5 | 0,42 | 0,07 |
| 8 | 0,35 | 0,16 |

- A forma foi escolhida depois de ver o erro do teste desde 2010; os coeficientes de cada partida só usam o passado.
- **O teto é a maior parcela já observada**, a de 2001. O piso de 5% é hipótese e não é alcançado. Na projeção a demanda de gasolina cai, e as refinarias devolvem nafta, até o que o país consome (hipótese).
- A troca é de um para um em volume, sem a perda da reforma catalítica.
