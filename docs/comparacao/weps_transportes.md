# Transportes do WEPS: módulo contra o IEO2023 publicado

Gerado por `scripts/weps_transportes_portao.py`. O módulo roda com a macro e os preços do
restart de cada caso e o consumo é comparado com o do mesmo restart, por região, modo,
combustível e ano (2022–2050). Os EUA ficam fora, porque a EIA troca os números deles pelos
do AEO. O erro usa o piso de 2 trilhões de Btu, o mesmo da W1.

| Caso | Modo | Células | Até 0,5% | Maior erro | Onde | Soma, 2050 |
|---|---|---|---|---|---|---|
| Referência | Carros | 2610 | 97,51% | 2,57% | AFR, 2040, el | 0,01% |
| Referência | Duas e três rodas | 986 | 100,00% | 0,00% | RUS, 2022, mg | 0,00% |
| Referência | Ônibus | 2030 | 97,88% | 3,55% | AFR, 2038, el | 0,00% |
| Referência | Trem de passageiros | 870 | 100,00% | 0,00% | MID, 2027, ds | 0,00% |
| Referência | Caminhões | 1423 | 97,12% | 4,60% | EUR, 2050, mg | 0,00% |
| Referência | Trem de carga | 1142 | 100,00% | 0,36% | EUR, 2044, ng | 0,00% |
| Referência | Navegação doméstica | 1258 | 98,09% | 2,07% | CHI, 2029, ng | 0,00% |
| Preço alto | Carros | 2610 | 90,42% | 2,82% | CAN, 2050, ds | 0,10% |
| Preço alto | Duas e três rodas | 986 | 100,00% | 0,00% | RUS, 2022, mg | 0,00% |
| Preço alto | Ônibus | 2030 | 98,08% | 2,41% | AFR, 2032, el | 0,00% |
| Preço alto | Trem de passageiros | 870 | 100,00% | 0,00% | MID, 2045, el | 0,00% |
| Preço alto | Caminhões | 1441 | 97,43% | 3,20% | EUR, 2043, mg | 0,00% |
| Preço alto | Trem de carga | 1186 | 98,74% | 0,87% | CAN, 2044, ng | 0,00% |
| Preço alto | Navegação doméstica | 1282 | 99,30% | 0,92% | CHI, 2029, ng | 0,00% |
| Preço baixo | Carros | 2610 | 97,70% | 2,21% | AFR, 2034, el | 0,00% |
| Preço baixo | Duas e três rodas | 986 | 100,00% | 0,00% | RUS, 2022, mg | 0,00% |
| Preço baixo | Ônibus | 2030 | 97,04% | 3,06% | AFR, 2035, el | -0,01% |
| Preço baixo | Trem de passageiros | 870 | 100,00% | 0,00% | MID, 2039, ds | 0,00% |
| Preço baixo | Caminhões | 1400 | 95,21% | 1,96% | IND, 2031, ng | 0,00% |
| Preço baixo | Trem de carga | 1028 | 100,00% | 0,46% | CAN, 2042, ng | 0,00% |
| Preço baixo | Navegação doméstica | 1120 | 97,86% | 1,20% | IND, 2050, ng | 0,00% |

**De onde vem o que sobra.** O restart não está todo convergido, sobretudo no caso de preço
alto. Em 26/12/2026, o original em Fortran foi compilado (gfortran) e rodado com as mesmas
entradas: a maior diferença entre ele e este módulo foi de 0,003%, em todas as regiões, os
EUA inclusive, nos três casos. O desvio acima é, portanto, do restart, e não da tradução.
