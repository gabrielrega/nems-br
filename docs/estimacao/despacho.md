# Despacho do EMM-BR (gerado)

Gerado por `scripts/avaliar_despacho.py`. De cada ano de partida (2010 a
2024), o EMM-BR é calibrado naquele ano e roda até 2025 com a carga, a afluência, a
capacidade e a geração de eólica, solar e biomassa realizadas. RMSE relativo ao passeio
aleatório (PA) e ao AR(1) (AR), em log; entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). A oito anos sobram 8 previsões, que se sobrepõem: esses p-valores dizem
pouco.
As versões do modelo conhecem a afluência e a carga do futuro; o passeio aleatório, não. Um RMSE
relativo perto de 1 é, portanto, um resultado ruim.

## Água

| % da ENA bruta | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | média 2013–2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| água não usada, SE | 27 | 13 | 9 | 21 | 18 | 15 | 17 | 13 | 24 | 11 | 22 | 15 |
| água não usada, S | 23 | 5 | 21 | 5 | -1 | 6 | -3 | 15 | 41 | 16 | 6 | 12 |
| água não usada, NE | 21 | 28 | 33 | 27 | 31 | 24 | 24 | 32 | 39 | 25 | 33 | 31 |
| água não usada, N | 21 | 16 | 26 | -3 | 36 | 34 | 18 | 37 | 33 | 15 | 28 | 21 |
| ENA sobre a MLT, SIN | 104 | 90 | 83 | 89 | 87 | 80 | 73 | 98 | 103 | 77 | 79 | 86 |

Água não usada: 1 − (geração hidráulica + ganho de armazenamento) / ENA bruta.

## Geração hidráulica

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 6,3 | 5,3 | 4,5 | 1,00 (–) | 1,05 (0,69) | 1,00 (–) | 1,00 (0,99) | 1,00 (–) | 1,05 (0,80) |
| AR(1) | 5,5 | 4,4 | 2,2 | 0,95 (0,69) | 1,00 (–) | 1,00 (0,99) | 1,00 (–) | 0,96 (0,80) | 1,00 (–) |
| de origem | 6,7 | 5,2 | -2,2 | 1,08 (0,42) | 1,14 (0,49) | 1,52 (0,08) | 1,52 (0,11) | 1,14 (0,32) | 1,19 (0,53) |
| de antes | 4,1 | 5,5 | -7,3 | 1,20 (0,65) | 1,27 (0,55) | 0,64 (0,02) | 0,64 (0,12) | 0,54 (0,01) | 0,56 (0,02) |
| de antes, piso fora do mérito | 3,7 | 5,5 | -7,3 | 1,24 (0,59) | 1,31 (0,48) | 0,54 (0,00) | 0,54 (0,04) | 0,53 (0,01) | 0,56 (0,02) |
| de antes, gás em degraus | 4,1 | 5,5 | -7,3 | 1,20 (0,65) | 1,27 (0,55) | 0,64 (0,02) | 0,64 (0,12) | 0,54 (0,01) | 0,56 (0,02) |
| de antes, valor da água | 4,1 | 4,2 | -8,1 | 0,89 (0,74) | 0,94 (0,83) | 0,77 (0,00) | 0,78 (0,07) | 0,65 (0,06) | 0,68 (0,01) |
| projeção | 2,8 | 3,5 | -5,3 | 0,73 (0,39) | 0,76 (0,32) | 0,64 (0,00) | 0,64 (0,00) | 0,45 (0,00) | 0,47 (0,02) |
| de antes, reservatórios observados | 3,2 | 3,3 | -3,4 | 0,59 (0,17) | 0,63 (0,07) | 0,49 (0,00) | 0,49 (0,04) | 0,43 (0,00) | 0,45 (0,02) |
| projeção, reservatórios observados | 3,0 | 3,3 | -3,4 | 0,60 (0,18) | 0,63 (0,08) | 0,38 (0,00) | 0,38 (0,01) | 0,44 (0,00) | 0,46 (0,03) |

## Térmicas despacháveis (gás, carvão e óleo)

| de 2012, GW médios | 2012 | 2014 | 2016 | 2018 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 5,2 | 12,5 | 7,7 | 7,0 | 6,3 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| de origem | 5,2 | 11,4 | 5,2 | 5,2 | 7,3 | 6,9 | 5,2 | 5,2 | 7,4 | 8,2 |
| de antes | 5,2 | 16,8 | 8,2 | 6,7 | 8,7 | 13,0 | 1,0 | 1,0 | 11,1 | 11,1 |
| de antes, piso fora do mérito | 5,2 | 16,8 | 8,2 | 6,7 | 8,7 | 13,0 | 1,0 | 1,0 | 11,1 | 11,1 |
| de antes, gás em degraus | 5,2 | 16,8 | 8,2 | 6,7 | 8,7 | 13,0 | 1,0 | 1,0 | 11,1 | 11,1 |
| de antes, valor da água | 5,2 | 14,1 | 12,4 | 5,5 | 9,8 | 10,6 | 2,8 | 1,0 | 6,7 | 11,0 |
| projeção | 5,2 | 14,1 | 12,4 | 7,6 | 9,5 | 11,8 | 3,5 | 2,9 | 5,7 | 10,1 |
| de antes, reservatórios observados | 5,2 | 14,0 | 8,8 | 8,4 | 8,6 | 14,5 | 6,9 | 1,0 | 9,4 | 9,4 |
| projeção, reservatórios observados | 5,2 | 14,0 | 8,8 | 8,4 | 8,6 | 14,5 | 6,9 | 1,0 | 9,4 | 9,4 |

O PA e o AR(1) erram muito em log porque a série vai de 2,5 (2011) a 12,5 GW médios (2014). Na
versão de origem, a geração não pode cair abaixo da do ano de partida.

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 61,5 | 43,1 | -30,7 | 1,00 (–) | 0,71 (0,24) | 1,00 (–) | 0,73 (0,32) | 1,00 (–) | 1,11 (0,40) |
| AR(1) | 45,3 | 67,6 | -90,3 | 1,41 (0,24) | 1,00 (–) | 1,37 (0,32) | 1,00 (–) | 0,90 (0,40) | 1,00 (–) |
| de origem | 65,8 | 37,9 | 51,7 | 0,88 (0,21) | 0,63 (0,16) | 0,97 (0,77) | 0,71 (0,38) | 0,94 (0,51) | 1,04 (0,86) |
| de antes | 38,6 | 49,9 | 84,9 | 0,95 (0,85) | 0,67 (0,29) | 0,50 (0,06) | 0,36 (0,19) | 0,55 (0,00) | 0,61 (0,04) |
| de antes, piso fora do mérito | 34,3 | 49,9 | 84,9 | 1,04 (0,88) | 0,74 (0,39) | 0,40 (0,03) | 0,29 (0,16) | 0,43 (0,00) | 0,48 (0,01) |
| de antes, gás em degraus | 38,6 | 49,9 | 84,9 | 0,95 (0,85) | 0,67 (0,29) | 0,50 (0,06) | 0,36 (0,19) | 0,55 (0,00) | 0,61 (0,04) |
| de antes, valor da água | 31,3 | 37,0 | 92,0 | 0,91 (0,76) | 0,65 (0,26) | 0,45 (0,02) | 0,32 (0,16) | 0,46 (0,00) | 0,51 (0,00) |
| projeção | 19,9 | 26,1 | 68,0 | 0,52 (0,08) | 0,37 (0,07) | 0,32 (0,01) | 0,23 (0,13) | 0,27 (0,00) | 0,29 (0,00) |
| de antes, reservatórios observados | 31,2 | 30,8 | 52,3 | 0,58 (0,10) | 0,41 (0,07) | 0,40 (0,03) | 0,29 (0,17) | 0,38 (0,00) | 0,43 (0,01) |
| projeção, reservatórios observados | 27,1 | 30,8 | 52,3 | 0,59 (0,11) | 0,42 (0,07) | 0,27 (0,01) | 0,19 (0,13) | 0,32 (0,00) | 0,35 (0,00) |
