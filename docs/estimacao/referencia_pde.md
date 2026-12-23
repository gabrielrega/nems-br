# O PDE como referência do E&P (gerado)

Gerado por `scripts/avaliar_ep.py`. Cada edição do PDE publicada desde 2010 parte do nível da ANP no seu primeiro ano e segue o crescimento que previa, como a projeção faz com o PDE 2035. RMSE do log relativo ao passeio aleatório (PA) e ao AR(1) na taxa de crescimento (AR); entre parênteses, o p-valor do Diebold-Mariano (perda quadrática, Newey-West). São poucas edições, com horizontes que se sobrepõem e sem edição começando em 2018, 2019 e 2023: os p-valores dizem pouco, sobretudo a 8 anos. O PDE 2030 fica fora das tabelas de origem móvel porque começa no mesmo ano que o PDE 2031.

O desconto multiplica o crescimento previsto (em log) pela razão entre o realizado e o previsto nas edições anteriores, com os dados até a partida.

## Petróleo

| versão | erro médio (%) | viés (%) | PA, 1 ano | AR, 1 ano | PA, 3 anos | AR, 3 anos | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 16,2 | -15,9 | 1,00 (–) | 1,19 (0,35) | 1,00 (–) | 1,80 (0,04) | 1,00 (–) | 3,31 (0,00) | 1,00 (–) | 3,67 (0,00) |
| AR(1) | 6,3 | 2,5 | 0,84 (0,35) | 1,00 (–) | 0,56 (0,04) | 1,00 (–) | 0,30 (0,00) | 1,00 (–) | 0,27 (0,00) | 1,00 (–) |
| tendência dos dez anos anteriores | 6,4 | 0,7 | 0,81 (0,22) | 0,96 (0,33) | 0,58 (0,04) | 1,04 (0,37) | 0,31 (0,00) | 1,04 (0,69) | 0,29 (0,00) | 1,07 (0,18) |
| PDE da época (o modelo) | 31,2 | 31,0 | 1,01 (0,98) | 1,20 (0,34) | 1,42 (0,45) | 2,56 (0,13) | 1,60 (0,07) | 5,28 (0,01) | 1,45 (0,10) | 5,32 (0,00) |
| PDE com o desconto das edições anteriores | 15,6 | -3,8 | 0,88 (0,43) | 1,06 (0,73) | 1,22 (0,62) | 2,19 (0,13) | 0,97 (0,88) | 3,20 (0,07) | 0,94 (0,72) | 3,44 (0,01) |
| média do PDE com o passeio aleatório | 7,1 | 4,0 | 0,58 (0,08) | 0,69 (0,02) | 0,66 (0,23) | 1,19 (0,43) | 0,42 (0,00) | 1,38 (0,12) | 0,32 (0,00) | 1,19 (0,06) |

Previsões: 12 a 1 ano, 11 a 3 anos, 9 a 5 anos, 8 a 8 anos.

Erro de cada edição, em %:

| edição | primeiro ano | erro a 1 ano | a 3 | a 5 | a 8 | crescimento realizado / previsto |
|---|---:|---:|---:|---:|---:|---:|
| PDE 2019 | 2010 | 8 | 57 | 49 | 74 | 0,28 |
| PDE 2020 | 2011 | 8 | 42 | 57 | 91 | 0,29 |
| PDE 2021 | 2012 | 2 | 13 | 42 | 65 | 0,39 |
| PDE 2022 | 2013 | 14 | 16 | 53 | 80 | 0,42 |
| PDE 2023 | 2014 | 1 | 4 | 30 | 42 | 0,49 |
| PDE 2024 | 2015 | 6 | 24 | 33 | 39 | 0,41 |
| PDE 2026 | 2016 | 2 | 5 | 16 | 36 | 0,55 |
| PDE 2027 | 2017 | 11 | 15 | 32 | 23 | 0,48 |
| PDE 2029 | 2020 | 7 | 1 | 3 | – | 0,74 |
| PDE 2030 | 2021 | -0 | -2 | – | – | 1,40 |
| PDE 2031 | 2021 | 3 | 6 | – | – | 0,97 |
| PDE 2032 | 2022 | -2 | 10 | – | – | 0,65 |
| PDE 2034 | 2024 | 4 | – | – | – | 0,75 |

## Gás disponível

| versão | erro médio (%) | viés (%) | PA, 1 ano | AR, 1 ano | PA, 3 anos | AR, 3 anos | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 14,6 | -8,2 | 1,00 (–) | 0,96 (0,79) | 1,00 (–) | 0,90 (0,75) | 1,00 (–) | 0,72 (0,48) | 1,00 (–) | 0,44 (0,06) |
| AR(1) | 38,3 | 32,9 | 1,04 (0,79) | 1,00 (–) | 1,11 (0,75) | 1,00 (–) | 1,39 (0,48) | 1,00 (–) | 2,29 (0,06) | 1,00 (–) |
| tendência dos dez anos anteriores | 33,9 | 29,8 | 0,91 (0,60) | 0,87 (0,40) | 0,98 (0,96) | 0,88 (0,04) | 1,30 (0,60) | 0,94 (0,08) | 2,16 (0,09) | 0,94 (0,08) |
| PDE da época (o modelo) | 39,4 | 37,3 | 0,88 (0,60) | 0,85 (0,36) | 0,80 (0,61) | 0,72 (0,04) | 1,35 (0,34) | 0,97 (0,88) | 2,48 (0,00) | 1,08 (0,62) |
| PDE com o desconto das edições anteriores | 29,4 | 26,7 | 0,87 (0,40) | 0,83 (0,26) | 0,68 (0,39) | 0,61 (0,01) | 1,05 (0,91) | 0,76 (0,19) | 2,00 (0,03) | 0,87 (0,40) |
| média do PDE com o passeio aleatório | 17,8 | 10,8 | 0,78 (0,12) | 0,75 (0,11) | 0,64 (0,26) | 0,58 (0,01) | 0,74 (0,50) | 0,54 (0,05) | 1,20 (0,58) | 0,52 (0,02) |

Previsões: 12 a 1 ano, 11 a 3 anos, 9 a 5 anos, 8 a 8 anos.

Erro de cada edição, em %:

| edição | primeiro ano | erro a 1 ano | a 3 | a 5 | a 8 | crescimento realizado / previsto |
|---|---:|---:|---:|---:|---:|---:|
| PDE 2019 | 2010 | 7 | 6 | 6 | 30 | 0,76 |
| PDE 2020 | 2011 | -5 | -0 | 22 | 67 | 0,51 |
| PDE 2021 | 2012 | -3 | 10 | 42 | 135 | 0,27 |
| PDE 2022 | 2013 | 12 | 27 | 66 | 151 | 0,11 |
| PDE 2023 | 2014 | 5 | 7 | 45 | 134 | -0,01 |
| PDE 2024 | 2015 | 10 | 8 | 40 | 88 | -0,10 |
| PDE 2026 | 2016 | -6 | 11 | 27 | 49 | -0,05 |
| PDE 2027 | 2017 | 22 | 47 | 59 | 35 | -0,82 |
| PDE 2029 | 2020 | -6 | -5 | -21 | – | 0,13 |
| PDE 2030 | 2021 | 3 | 1 | – | – | 0,63 |
| PDE 2031 | 2021 | 7 | 16 | – | – | -0,90 |
| PDE 2032 | 2022 | 5 | -4 | – | – | 0,62 |
| PDE 2034 | 2024 | -9 | – | – | – | 2,37 |

## Petróleo por classe

Último ano da edição, ou 2025. Mil b/d, na escala da ANP do primeiro ano.

| edição | ano | realizado | reserva | demais classes | total |
|---|---:|---:|---:|---:|---:|
| PDE 2019 | 2019 | 2788 | 2036 | 2614 | 4651 |
| PDE 2020 | 2020 | 2940 | 1981 | 3536 | 5517 |
| PDE 2021 | 2021 | 2905 | 2329 | 2648 | 4977 |
| PDE 2022 | 2022 | 3022 | 2563 | 2665 | 5228 |
| PDE 2023 | 2023 | 3402 | 1956 | 2368 | 4324 |
| PDE 2024 | 2024 | 3358 | 3683 | 1290 | 4973 |
| PDE 2026 | 2025 | 3770 | 3858 | 918 | 4775 |
| PDE 2027 | 2025 | 3770 | 4557 | 95 | 4652 |
| PDE 2029 | 2025 | 3770 | 3640 | 257 | 3897 |

As classes mudam de edição para edição: o que era contingente vira reserva quando a empresa declara o campo comercial. Em 2010 o pré-sal era quase todo contingente.

## Gás: produção e reinjeção

Milhões de m³ por dia, na escala da própria EPE. O disponível é o que sobra depois da reinjeção, da queima e do consumo próprio.

| edição | ano | bruto previsto | bruto realizado | disponível / bruto: previsto | realizado |
|---|---:|---:|---:|---:|---:|
| PDE 2019 | 2010 | 80 | 63 | 72% | 55% |
| PDE 2019 | 2019 | 231 | 123 | 59% | 50% |
| PDE 2020 | 2011 | 89 | 66 | 78% | 61% |
| PDE 2020 | 2020 | 240 | 127 | 76% | 43% |
| PDE 2021 | 2012 | 84 | 71 | 69% | 66% |
| PDE 2021 | 2021 | 236 | 134 | 70% | 41% |
| PDE 2022 | 2013 | 81 | 77 | 69% | 68% |
| PDE 2022 | 2022 | 225 | 138 | 66% | 37% |

Em 2025, a parte disponível foi de 33%.

## O que isso diz da projeção

| petróleo, mil b/d | 2025 | 2026 | 2028 | 2030 | 2035 |
|---|---:|---:|---:|---:|---:|
| PDE 2035 (a projeção, com o Brent do PDE) | 3770 | 4278 | 4676 | 4859 | 4782 |
| desconto de todas as edições (0,40) | 3770 | 3965 | 4108 | 4171 | 4145 |
| desconto das edições desde 2020 (0,84) | 3770 | 4190 | 4513 | 4660 | 4598 |
| tendência de 2015 a 2025 | 3770 | 3938 | 4297 | 4689 | 5831 |

Realizado em 2026 até o mês 10: média de 4371, 2,2% em relação à projeção do ano.

| gás disponível, milhões de m³/d | 2025 | 2026 | 2028 | 2030 | 2035 |
|---|---:|---:|---:|---:|---:|
| PDE 2035 (a projeção, com o Brent do PDE) | 59,8 | 68,5 | 86,4 | 103,7 | 117,4 |
| desconto de todas as edições (0,28) | 59,8 | 62,2 | 66,4 | 69,9 | 72,4 |
| desconto das edições desde 2020 (0,35) | 59,8 | 62,7 | 68,1 | 72,6 | 75,9 |
| tendência de 2015 a 2025 | 59,8 | 60,3 | 61,1 | 61,9 | 64,0 |

Realizado em 2026 até o mês 10: média de 65,9, -3,8% em relação à projeção do ano.
