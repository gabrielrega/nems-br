# Eletricidade dos edifícios: escolha dos motores (gerado)

Gerado por `scripts/avaliar_edificios.py`. De cada ano de partida (2010 a 2024),
projeta o consumo até 2025 com os motores realizados. RMSE relativo ao passeio aleatório (PA) e ao
AR(1) da taxa de crescimento (AR); entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). "Só o passado" estima o coeficiente do estoque com os anos até a partida;
a elasticidade da atividade é sempre a do modelo.

## Motores

| índice (2025 = 1) | 2002 | 2006 | 2010 | 2015 | 2020 | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| eletricidade por domicílio | 0,64 | 0,67 | 0,76 | 0,84 | 0,86 | 1,00 |
| PIB per capita | 0,73 | 0,78 | 0,90 | 0,91 | 0,86 | 1,00 |
| eletrodomésticos por domicílio | 0,49 | 0,51 | 0,62 | 0,87 | 0,97 | 1,00 |
| eletricidade do comércio | 0,40 | 0,49 | 0,62 | 0,81 | 0,75 | 1,00 |
| valor adicionado dos serviços | 0,58 | 0,66 | 0,79 | 0,85 | 0,84 | 1,00 |
| área comercial | – | 0,58 | 0,65 | 0,82 | 0,93 | 1,00 |

- **Eletrodomésticos por domicílio:** volume de vendas da PMC acumulado, com sucateamento de Weibull
  (vida mediana de 15 anos).
- **Área comercial:** Atlas da Eficiência Energética 2024 da EPE, 2006–2023; 2024 e 2025 são
  estimados pela regra da projeção. É uma estimativa do modelo da EPE. Se esse modelo usar o consumo
  de eletricidade para chegar à área, o ajuste não é evidência independente.

## Residencial, por domicílio (adotado)

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 7,2 | 11,2 | -23,8 | 1,00 (–) | 1,17 (0,38) | 1,00 (–) | 1,04 (0,92) | 1,00 (–) | 0,93 (0,81) |
| AR(1) | 6,3 | 6,2 | 4,9 | 0,86 (0,38) | 1,00 (–) | 0,96 (0,92) | 1,00 (–) | 1,07 (0,81) | 1,00 (–) |
| só atividade (antes) | 5,9 | 9,8 | -19,2 | 0,85 (0,19) | 1,00 (0,98) | 0,78 (0,35) | 0,81 (0,51) | 0,83 (0,37) | 0,78 (0,19) |
| com estoque, amostra toda | 3,7 | 2,5 | -7,2 | 0,76 (0,07) | 0,89 (0,48) | 0,50 (0,09) | 0,52 (0,14) | 0,47 (0,03) | 0,43 (0,02) |
| com estoque, só o passado | 4,0 | 2,5 | -9,8 | 0,77 (0,07) | 0,90 (0,53) | 0,52 (0,09) | 0,54 (0,16) | 0,49 (0,03) | 0,46 (0,02) |
| com tendência, amostra toda | 2,9 | 2,1 | -3,4 | 0,73 (0,13) | 0,85 (0,40) | 0,41 (0,15) | 0,42 (0,03) | 0,32 (0,06) | 0,30 (0,00) |
| com tendência, só o passado | 3,3 | 4,5 | -9,7 | 0,75 (0,15) | 0,88 (0,47) | 0,46 (0,17) | 0,48 (0,04) | 0,34 (0,07) | 0,32 (0,00) |

## Comercial (adotado)

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 11,5 | 23,6 | -38,0 | 1,00 (–) | 1,09 (0,64) | 1,00 (–) | 0,88 (0,72) | 1,00 (–) | 0,64 (0,04) |
| AR(1) | 15,5 | 18,6 | 36,5 | 0,92 (0,64) | 1,00 (–) | 1,13 (0,72) | 1,00 (–) | 1,56 (0,04) | 1,00 (–) |
| só atividade (antes) | 5,8 | 14,6 | -19,7 | 0,58 (0,00) | 0,63 (0,21) | 0,63 (0,10) | 0,55 (0,13) | 0,54 (0,00) | 0,34 (0,00) |
| com estoque, amostra toda | 3,9 | 3,1 | -0,1 | 0,48 (0,00) | 0,53 (0,10) | 0,41 (0,08) | 0,36 (0,02) | 0,29 (0,00) | 0,19 (0,00) |
| com estoque, só o passado | 4,7 | 6,4 | -7,5 | 0,50 (0,00) | 0,55 (0,11) | 0,51 (0,11) | 0,45 (0,03) | 0,37 (0,00) | 0,24 (0,00) |
| com tendência, amostra toda | 4,8 | 4,4 | 0,8 | 0,52 (0,00) | 0,56 (0,11) | 0,51 (0,11) | 0,45 (0,03) | 0,43 (0,00) | 0,28 (0,00) |
| com tendência, só o passado | 6,8 | 7,3 | -6,3 | 0,56 (0,00) | 0,61 (0,11) | 0,70 (0,31) | 0,62 (0,06) | 0,72 (0,08) | 0,46 (0,01) |

## Público (não adotado)

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório | 6,4 | 15,0 | -21,5 | 1,00 (–) | 1,00 (0,99) | 1,00 (–) | 0,76 (0,50) | 1,00 (–) | 0,65 (0,12) |
| AR(1) | 10,0 | 11,1 | 27,7 | 1,00 (0,99) | 1,00 (–) | 1,32 (0,50) | 1,00 (–) | 1,53 (0,12) | 1,00 (–) |
| só atividade (antes) | 4,4 | 10,5 | -11,9 | 0,76 (0,03) | 0,77 (0,35) | 0,87 (0,21) | 0,66 (0,32) | 0,76 (0,00) | 0,50 (0,04) |
| com estoque, amostra toda | 3,5 | 2,6 | 3,2 | 0,66 (0,01) | 0,67 (0,15) | 0,60 (0,28) | 0,46 (0,03) | 0,44 (0,08) | 0,29 (0,00) |
| com estoque, só o passado | 4,1 | 6,0 | -4,8 | 0,68 (0,01) | 0,68 (0,15) | 0,75 (0,41) | 0,57 (0,07) | 0,61 (0,09) | 0,40 (0,00) |
| com tendência, amostra toda | 4,4 | 3,8 | 3,3 | 0,73 (0,04) | 0,73 (0,20) | 0,79 (0,53) | 0,60 (0,07) | 0,61 (0,16) | 0,40 (0,00) |
| com tendência, só o passado | 6,2 | 6,7 | -4,5 | 0,78 (0,11) | 0,78 (0,22) | 1,09 (0,80) | 0,83 (0,29) | 0,96 (0,89) | 0,63 (0,01) |

A área é a do comércio, não a dos prédios públicos. O ganho com coeficiente só do passado é pequeno,
e não há base física para o motor.

## Sensibilidade do estoque de eletrodomésticos

Erro médio do residencial, com outras hipóteses de vida útil e de vendas anteriores à PMC.

| vida mediana (anos) | vendas antes de 2000 (% a.a.) | θ | amostra toda (%) | só o passado (%) |
|---:|---:|---:|---:|---:|
| 10 | 0 | 0,29 | 4,6 | 4,8 |
| 10 | 3 | 0,26 | 4,6 | 4,9 |
| 10 | 6 | 0,24 | 4,6 | 5,1 |
| 15 | 0 | 0,36 | 3,7 | 3,8 |
| 15 | 3 | 0,29 | 3,7 | 4,0 |
| 15 | 6 | 0,25 | 3,8 | 4,3 |
| 20 | 0 | 0,45 | 3,3 | 3,5 |
| 20 | 3 | 0,32 | 3,4 | 3,6 |
| 20 | 6 | 0,26 | 3,5 | 4,0 |
