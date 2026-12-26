# O diesel de cada região (gerado)

Gerado por `scripts/avaliar_diesel_regional.py`.

O modelo dava a todas as regiões o crescimento nacional do diesel. O Centro-Oeste foi de 11,4% das vendas em 2010 para 15,0% em 2025, e o Sudeste, de 43,8% para 38,8%.

**Regra (TDM-11).** A parcela da região anda com a área plantada (peso 0,3, IBGE, PAM) e com o PIB dela (peso 0,7, IBGE). Os pesos são os da agropecuária e dos serviços na TDM-8. O total do país não muda.

## Erro das parcelas

Média das cinco regiões, um a quinze anos à frente.

| | partidas de 2002 a 2007, até 2010 | partidas de 2010 a 2024 | Centro-Oeste, idem | p, 5 anos à frente |
|---|---:|---:|---:|---:|
| parcela fixa (antes) | 4,4% | 4,6% | 7,8% | – |
| atividade realizada | 3,6% | 4,0% | 3,0% | 0,04 |
| atividade prevista (adotada) | – | 3,9% | 4,4% | 0,18 |

Na linha da previsão, a área e o PIB regionais também são previstos, com os dados até a partida: tendência de dez anos, amortecida em 0,9, a mesma da TDM-10. Com menos de dez anos de PIB regional antes de 2010, ela não é testada nas partidas antigas.

Outros pesos da área, com a atividade realizada:

| peso | partidas de 2002 a 2007 | partidas de 2010 a 2024 |
|---:|---:|---:|
| 0,2 | 3,5% | 3,6% |
| 0,3 | 3,6% | 4,0% |
| 0,4 | 3,9% | 4,5% |

## Parcelas em 2025 e na projeção, %

| | Norte | Nordeste | Centro-Oeste | Sudeste | Sul |
|---|---:|---:|---:|---:|---:|
| 2010 | 9,9 | 15,7 | 11,4 | 43,8 | 19,2 |
| 2025, observado | 10,0 | 16,1 | 15,0 | 38,8 | 20,1 |
| 2025, de 2010, atividade realizada | 12,9 | 14,4 | 14,4 | 39,6 | 18,8 |
| 2025, de 2010, atividade prevista | 10,3 | 15,8 | 12,5 | 43,3 | 18,1 |
| 2035 | 11,4 | 15,5 | 16,1 | 37,3 | 19,7 |
| 2050 | 12,0 | 15,2 | 16,6 | 36,7 | 19,5 |

## Ressalvas

- Grãos em toneladas e valor adicionado da agropecuária também foram testados no lugar da área. Os grãos erram mais nas partidas recentes; o valor adicionado erra parecido, mas acaba em 2021. A escolha da área foi feita depois de ver os dois períodos.
- O PIB regional do IBGE vai até 2023. Em 2024 e 2025 fica a parcela de 2023 (realizada) ou a tendência (prevista).
- As parcelas do PIB são a preços correntes: o preço do petróleo pesa no Norte e no Sudeste. O Norte fica superestimado com a atividade realizada.

## O que foi testado e não entrou (26/12/2026)

- **Etanol por região:** trocar a constante do ano base pela média da região baixa o erro médio de 23,0% para 21,5%, sem significância, e piora um ano à frente. Fica como está.
- **Troca de combustíveis na indústria:** levar adiante a tendência das parcelas das fontes erra mais que as parcelas fixas nas partidas de 1984 a 2007. Seria escolhida só por acertar a queda do óleo combustível depois de 2010. Em 2025 ele é 0,7% da energia da indústria e pesa pouco daqui para a frente.
