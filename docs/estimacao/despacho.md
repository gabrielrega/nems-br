# Despacho do EMM-BR (gerado)

Gerado por `scripts/avaliar_despacho.py`. De cada ano de partida (2010 a
2024), o EMM-BR é calibrado naquele ano e roda até 2025 com a carga, a afluência, a
capacidade e a geração de eólica, solar e biomassa realizadas. RMSE relativo ao passeio
aleatório (PA) e ao AR(1) (AR), em log; entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). A oito anos sobram 8 previsões, que se sobrepõem: esses p-valores dizem
pouco. Antes de 2013 o AR(1) não tem amostra e é o passeio aleatório.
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
| passeio aleatório | 6,3 | 5,3 | 4,5 | 1,00 (–) | 0,91 (0,51) | 1,00 (–) | 0,91 (0,21) | 1,00 (–) | 0,75 (0,04) |
| AR(1) | 6,1 | 5,3 | 4,5 | 1,10 (0,51) | 1,00 (–) | 1,10 (0,21) | 1,00 (–) | 1,33 (0,04) | 1,00 (–) |
| equação da projeção | 6,7 | 5,1 | -1,8 | 1,11 (0,28) | 1,01 (0,94) | 1,45 (0,14) | 1,32 (0,14) | 1,17 (0,31) | 0,87 (0,10) |
| água não usada | 7,5 | 11,7 | -16,1 | 1,55 (0,21) | 1,41 (0,29) | 1,35 (0,13) | 1,23 (0,14) | 1,30 (0,01) | 0,98 (0,74) |
| água não usada e piso mínimo | 4,6 | 11,7 | -16,1 | 1,28 (0,60) | 1,16 (0,71) | 0,82 (0,06) | 0,74 (0,07) | 0,71 (0,15) | 0,53 (0,07) |
| equação da projeção, reservatórios observados | 6,4 | 7,0 | 7,7 | 1,16 (0,12) | 1,06 (0,66) | 1,20 (0,12) | 1,09 (0,18) | 1,17 (0,09) | 0,88 (0,10) |
| água não usada e piso mínimo, reservatórios observados | 3,8 | 11,2 | -12,2 | 0,73 (0,35) | 0,67 (0,18) | 0,75 (0,05) | 0,68 (0,06) | 0,65 (0,08) | 0,48 (0,05) |

## Térmicas despacháveis (gás, carvão e óleo)

| de 2012, GW médios | 2012 | 2014 | 2016 | 2018 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| realizado | 5,2 | 12,5 | 7,7 | 7,0 | 6,3 | 11,1 | 3,8 | 3,3 | 4,7 | 5,5 |
| equação da projeção | 5,2 | 11,4 | 5,2 | 5,2 | 7,3 | 6,9 | 5,2 | 5,2 | 7,4 | 8,2 |
| água não usada | 7,8 | 16,8 | 8,5 | 7,1 | 9,2 | 13,3 | 5,2 | 5,2 | 12,3 | 12,4 |
| água não usada e piso mínimo | 7,8 | 16,8 | 8,5 | 7,1 | 9,2 | 13,3 | 2,1 | 2,1 | 11,6 | 11,7 |
| equação da projeção, reservatórios observados | 5,2 | 6,4 | 5,2 | 5,2 | 5,2 | 6,2 | 5,2 | 5,2 | 5,2 | 5,2 |
| água não usada e piso mínimo, reservatórios observados | 7,8 | 14,3 | 9,1 | 8,8 | 9,0 | 14,9 | 7,5 | 2,1 | 10,0 | 10,0 |

O PA e o AR(1) erram muito em log porque a série vai de 2,5 (2011) a 12,5 GW médios (2014). Nas
versões com piso no ano de partida, a geração não pode cair abaixo dela.

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 61,5 | 43,1 | -30,7 | 1,00 (–) | 0,99 (0,84) | 1,00 (–) | 0,80 (0,07) | 1,00 (–) | 0,65 (0,03) |
| AR(1) | 106,9 | 43,1 | -30,7 | 1,01 (0,84) | 1,00 (–) | 1,25 (0,07) | 1,00 (–) | 1,55 (0,03) | 1,00 (–) |
| equação da projeção | 66,9 | 37,1 | 48,3 | 0,92 (0,22) | 0,91 (0,35) | 0,84 (0,39) | 0,67 (0,04) | 0,95 (0,67) | 0,62 (0,02) |
| água não usada | 73,7 | 77,2 | 168,3 | 1,01 (0,90) | 1,00 (1,00) | 0,81 (0,45) | 0,65 (0,08) | 0,98 (0,84) | 0,63 (0,02) |
| água não usada e piso mínimo | 40,3 | 77,2 | 168,3 | 0,78 (0,38) | 0,77 (0,30) | 0,54 (0,06) | 0,43 (0,01) | 0,60 (0,00) | 0,39 (0,01) |
| equação da projeção, reservatórios observados | 60,0 | 37,1 | -30,9 | 1,00 (0,96) | 0,99 (0,83) | 0,89 (0,25) | 0,71 (0,01) | 0,99 (0,05) | 0,64 (0,03) |
| água não usada e piso mínimo, reservatórios observados | 35,2 | 86,8 | 135,6 | 0,73 (0,30) | 0,73 (0,23) | 0,43 (0,02) | 0,34 (0,00) | 0,47 (0,00) | 0,31 (0,01) |
