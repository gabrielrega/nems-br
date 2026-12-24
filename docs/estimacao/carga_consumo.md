# Da eletricidade consumida à carga do SIN (gerado)

Gerado por `scripts/avaliar_carga.py`. GW médios. O consumo é o final do BEN, com a autoprodução; a carga é a do ONS. A parte fora do SIN é o consumo mais as perdas menos a carga: autoprodução que não passa pela rede e sistemas isolados.

| | 2006 | 2010 | 2015 | 2020 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| consumo final | 44,5 | 53,1 | 60,5 | 62,5 | 66,9 | 70,4 | 74,3 | 76,3 |
| perdas | 8,1 | 9,8 | 10,4 | 12,1 | 11,9 | 12,2 | 12,8 | 13,2 |
| fora do SIN | 5,1 | 8,8 | 9,7 | 11,2 | 10,0 | 8,9 | 8,1 | 9,8 |
| carga | 47,5 | 54,1 | 61,2 | 63,4 | 68,8 | 73,7 | 79,0 | 79,7 |
| carga / consumo | 1,066 | 1,019 | 1,011 | 1,014 | 1,029 | 1,047 | 1,063 | 1,045 |

Desde 2021 a carga inclui as usinas pequenas e, desde 2023, a geração distribuída.

## Teste

Origem móvel, até 10 anos à frente, com o consumo realizado. Erros da carga em %.

### 2006 a 2020, sem quebra na carga

| regra | erro médio | viés | a 1 ano | de 5 a 10 anos |
|---|---:|---:|---:|---:|
| razão parada (adotada) | 2,3 | 1,1 | 1,1 | 2,7 |
| perdas em % e parte fora do SIN paradas | 3,4 | 2,5 | 1,4 | 4,3 |
| perdas em % paradas, parte fora do SIN segue a indústria | 2,7 | 2,0 | 1,1 | 3,4 |
| tendência de 4 anos da razão | 4,4 | -3,6 | 1,4 | 7,4 |

### 2006 a 2025, com as quebras de 2021 e 2023

| regra | erro médio | viés | a 1 ano | de 5 a 10 anos |
|---|---:|---:|---:|---:|
| razão parada (adotada) | 2,4 | -0,1 | 1,4 | 2,9 |
| perdas em % e parte fora do SIN paradas | 2,7 | 1,4 | 1,5 | 3,1 |
| perdas em % paradas, parte fora do SIN segue a indústria | 2,5 | 0,7 | 1,3 | 3,0 |
| tendência de 4 anos da razão | 4,5 | -3,3 | 1,7 | 6,7 |

## O que isso muda

- **Adotada: a razão de 2025, parada.** É a de menor erro médio nas duas amostras. A do PDE sobe 0,9% até 2030 e 3,1% até 2035; no histórico, a tendência da razão é a pior regra.
- As regras que separam perdas e autoprodução fazem mais sentido, mas não ganham. Se a autoprodução parar de crescer, a razão sobe, e a carga fica subestimada.
- **2026.** A carga medida até 22 de dezembro cresceu 3,3% (82,3 GW médios). No despacho, 2026 usa a carga medida; de 2027 em diante, a das demandas.
