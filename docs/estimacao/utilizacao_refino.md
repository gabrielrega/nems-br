# Utilização das refinarias (gerado)

Gerado por `scripts/avaliar_refino.py`. De cada ano de partida (2010 a 2024),
projeta a utilização das refinarias que o LFMM-BR otimiza até 2025, com os motores realizados. RMSE
relativo ao passeio aleatório (PA) e ao AR(1) no nível (AR); entre parênteses, o p-valor do
Diebold-Mariano (perda quadrática, Newey-West). Com 8 anos de horizonte sobram 8 previsões, que se
sobrepõem: esses p-valores dizem pouco.

O modelo mantém a utilização do ano base, que é o próprio passeio aleatório.

## Séries

| | 2005 | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| utilização | 0,86 | 0,87 | 0,92 | 0,95 | 0,77 | 0,73 | 0,74 | 0,81 | 0,84 |
| demanda dos principais derivados / capacidade | 0,79 | 0,93 | 0,99 | 1,05 | 0,88 | 0,86 | 0,82 | 0,95 | 0,95 |
| diesel: preço do produtor / importação | 1,19 | 1,35 | 0,87 | 0,96 | 1,59 | 1,23 | 1,23 | 1,05 | 1,22 |

- **Utilização:** carga (petróleo e outras cargas) sobre a capacidade nominal da ANP, com a Rnest
  limitada pela licença ambiental.
- **Demanda:** consumo aparente de gasolina A, diesel A, QAV, GLP, nafta e óleo combustível. Inclui
  a produção das próprias refinarias, então o erro de estoque aparece dos dois lados e favorece um
  pouco a regra.
- **Preço:** preço dos produtores e importadores de diesel (com Cide e PIS/Cofins) sobre o preço
  médio de importação em reais.

## Coeficientes

Mínimos quadrados em primeiras diferenças dos logs, desde 2005.

| regra | até 2012 | até 2016 | até 2020 | até 2025 |
|---|---:|---:|---:|---:|
| demanda/capacidade | 0,11 | 0,57 | 0,44 | 0,44 |
| preço/paridade | -0,01 | -0,10 | -0,09 | -0,09 |
| demanda e preço | 0,10; -0,01 | 0,50; -0,04 | 0,37; -0,05 | 0,38; -0,05 |

## Origem móvel

| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | PA, 1 ano | AR, 1 ano | PA, 5 anos | AR, 5 anos | PA, 8 anos | AR, 8 anos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| utilização do ano de partida (modelo; passeio aleatório) | 9,1 | 9,5 | 3,4 | 1,00 (–) | 0,88 (0,10) | 1,00 (–) | 0,95 (0,08) | 1,00 (–) | 1,02 (0,03) |
| AR(1) | 9,6 | 9,6 | 3,5 | 1,13 (0,10) | 1,00 (–) | 1,05 (0,08) | 1,00 (–) | 0,98 (0,03) | 1,00 (–) |
| média até a partida | 7,5 | 9,4 | 3,2 | 2,15 (0,02) | 1,90 (0,03) | 0,78 (0,01) | 0,74 (0,00) | 0,77 (0,00) | 0,78 (0,00) |
| demanda/capacidade, amostra toda | 6,6 | 7,5 | 4,4 | 0,77 (0,18) | 0,68 (0,07) | 0,71 (0,01) | 0,67 (0,00) | 0,72 (0,00) | 0,74 (0,01) |
| demanda/capacidade, só o passado | 7,7 | 9,5 | 3,4 | 0,90 (0,30) | 0,79 (0,10) | 0,84 (0,00) | 0,80 (0,00) | 0,91 (0,00) | 0,93 (0,00) |
| preço/paridade, amostra toda | 8,3 | 9,4 | 4,3 | 0,85 (0,15) | 0,76 (0,08) | 0,89 (0,06) | 0,85 (0,00) | 0,91 (0,00) | 0,93 (0,01) |
| preço/paridade, só o passado | 9,0 | 9,6 | 3,3 | 0,96 (0,46) | 0,85 (0,16) | 0,98 (0,00) | 0,93 (0,03) | 0,97 (0,03) | 0,99 (0,46) |
| demanda e preço, amostra toda | 6,5 | 7,8 | 4,7 | 0,72 (0,15) | 0,64 (0,07) | 0,69 (0,01) | 0,65 (0,00) | 0,72 (0,00) | 0,73 (0,01) |
| demanda e preço, só o passado | 7,8 | 9,5 | 3,3 | 0,90 (0,28) | 0,79 (0,10) | 0,85 (0,00) | 0,80 (0,00) | 0,91 (0,00) | 0,92 (0,00) |
