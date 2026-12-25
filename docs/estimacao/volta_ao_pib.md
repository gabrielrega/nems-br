# Volta da energia ao PIB (gerado)

Gerado por `scripts/calibrar_volta_pib.py`. Ganho de renda: variação do preço de cada produto (petróleo e derivados, ANP) vezes o comércio líquido, em % do PIB.

| ano | saldo externo, % do PIB | ganho de renda, % do PIB | PIB, % |
|---:|---:|---:|---:|
| 2005 | −0,2 | −0,12 | 3,2 |
| 2010 | 0,0 | 0,16 | 7,3 |
| 2015 | −0,0 | −0,02 | −3,6 |
| 2018 | 0,6 | 0,15 | 1,8 |
| 2020 | 0,9 | −0,29 | −3,3 |
| 2021 | 1,1 | 0,66 | 4,7 |
| 2022 | 1,1 | 0,24 | 3,0 |
| 2023 | 1,2 | −0,20 | 3,2 |
| 2024 | 1,4 | −0,03 | 3,4 |
| 2025 | 1,4 | −0,18 | 2,5 |

## A história brasileira não mede o efeito (2001 a 2025)

| regressão | coeficiente | erro-padrão | R² |
|---|---:|---:|---:|
| PIB contra ganho de renda | 3,3 | 3,1 | 5% |
| idem, sem 2020 e 2021 | −2,0 | 4,9 | 1% |
| resto do PIB contra extrativa | 2,5 | 3,9 | 2% |
| idem, sem 2020 e 2021 | 1,8 | 3,6 | 1% |

- **Preço.** O maior ganho, em 2021, foi de 0,66% do PIB, e o país só passou a exportador líquido relevante em 2017. O coeficiente é impreciso e absorve a queda e a volta da pandemia. O adotado vem do FMI (WP/11/283, painel de países): 1 ponto do PIB de choque muda o PIB em 0,13% no ano e mais 0,08% no seguinte.
- **Volume.** Se o petróleo tirasse recursos dos outros setores, o resto do PIB cresceria menos quando a extrativa cresce, com coeficiente perto de −1. Não há sinal disso, mas o erro também é grande. O modelo soma o valor adicionado do petróleo por inteiro, sem multiplicador.
