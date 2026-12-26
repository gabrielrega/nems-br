# Petróleo e gás pelas reservas (gerado)

Gerado por `scripts/avaliar_reservas.py`. Teste de origem móvel: partidas de 2010 a 2024, até dez anos à frente, com os dados até 2025. Erros em %, aproximados pelo logaritmo; entre parênteses, o p-valor do Diebold-Mariano contra o passeio aleatório. As previsões se sobrepõem e são poucas: os p-valores dizem pouco. O PDE só entra na comparação.

## 1. Petróleo

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (produção parada) | 19,2 | -18,9 | 6,3 | 13,6 | 20,7 | 31,7 | 40,8 |
| AR(1) no crescimento | 6,0 | 1,9 | 5,2 (0,25) | 7,4 (0,02) | 5,9 (0,00) | 8,6 | 11,9 |
| tendência de 10 anos | 6,3 | -0,1 | 5,1 (0,20) | 7,6 (0,02) | 6,4 (0,00) | 9,2 | 13,0 |
| só reservas provadas (1P) | 14,9 | -13,2 | 8,8 (0,37) | 13,6 (1,00) | 19,6 (0,74) | 24,9 | 27,6 |
| só reservas totais (3P) | 14,8 | -7,7 | 12,6 (0,12) | 16,6 (0,50) | 19,6 (0,58) | 22,7 | 23,7 |
| tendência por 4 anos, depois reservas | 6,8 | -2,7 | 5,1 (0,20) | 7,6 (0,02) | 6,9 (0,00) | 10,7 | 13,3 |
| tendência por 4 anos, depois reservas, sem adições | 15,1 | -12,5 | 5,1 (0,20) | 7,6 (0,02) | 11,2 (0,00) | 32,6 | 46,6 |
| tendência por 4 anos, depois parada | 9,0 | -6,3 | 5,1 (0,20) | 7,6 (0,02) | 7,4 (0,00) | 16,5 | 25,4 |

### Contra o PDE da época

Só as 12 partidas que têm edição do PDE.

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (produção parada) | 19,7 | -19,5 | 6,5 | 14,2 | 20,0 | 31,7 | 40,8 |
| AR(1) no crescimento | 6,4 | 2,4 | 5,5 (0,35) | 7,9 (0,04) | 6,1 (0,00) | 8,6 | 11,9 |
| tendência de 10 anos | 6,6 | 0,4 | 5,3 (0,22) | 8,2 (0,04) | 6,3 (0,00) | 9,2 | 13,0 |
| só reservas provadas (1P) | 14,7 | -12,9 | 9,1 (0,44) | 14,1 (0,97) | 18,6 (0,74) | 24,9 | 27,6 |
| só reservas totais (3P) | 14,6 | -6,5 | 13,3 (0,15) | 17,3 (0,52) | 19,1 (0,72) | 22,7 | 23,7 |
| tendência por 4 anos, depois reservas | 6,9 | -2,3 | 5,3 (0,22) | 8,2 (0,04) | 6,2 (0,00) | 10,7 | 13,3 |
| tendência por 4 anos, depois reservas, sem adições | 15,9 | -13,2 | 5,3 (0,22) | 8,2 (0,04) | 10,1 (0,00) | 32,6 | 46,6 |
| tendência por 4 anos, depois parada | 9,4 | -6,5 | 5,3 (0,22) | 8,2 (0,04) | 6,8 (0,00) | 16,5 | 25,4 |
| PDE da época | 25,4 | 25,2 | 6,6 (0,98) | 20,1 (0,45) | 32,0 (0,07) | 45,9 | – |

Leitura:

- **As reservas sozinhas não preveem bem.** Erram 14,8% com as totais e 14,9% com as provadas, contra 19,2% da produção parada e 6,3% da tendência. A primeira previsão já erra, porque a razão entre produção e reserva muda de um ano para o outro.
- **Adotada: um trecho curto fora das reservas e, depois, as reservas totais.** Erra 6,8%, quase o mesmo que a tendência, e tem um limite físico que ela não tem: mantida desde 2025, a tendência levaria a 11,2 milhões de barris por dia em 2050.
- **Sem reservas novas, o erro sobe para 15,1%.** O que decide a projeção longa é quanto entra nas reservas por ano.
- **O teste não é o da projeção.** No trecho curto, o teste usa a tendência de 10 anos; a projeção usa a previsão que as empresas entregam à ANP, que não tem edições antigas públicas. Não dá para saber quanto ela costuma errar.
- As reservas são as publicadas em cada ano. A regra foi escolhida conhecendo os anos do teste, e o período é quase todo de crescimento do pré-sal: ele não mostra como a regra se sai numa queda.

## 2. Quanto entra nas reservas

Entrada nas reservas totais: variação do estoque mais a produção do ano, em milhões de barris. Junta descobertas, recursos contingentes que viraram reserva e reavaliações, por preço ou por técnica.

| | entrada por ano | produção por ano |
|---|---:|---:|
| 2001–2005 | 1171 | 537 |
| 2006–2010 | 3145 | 678 |
| 2011–2015 | -4 | 794 |
| 2016–2020 | 136 | 982 |
| 2021–2025 | 2928 | 1201 |
| 2001–2025 | 1475 | 838 |

Os anos variam muito: o desvio-padrão é de 2540. Em 2010 entraram 8063; em 2015, com o preço baixo e a mudança de regulamento, saíram 6401.

Cenários da projeção (`cenario_recursos`): **tendencia**, a média desde 2001 (1475); **alto** (2170) e **baixo** (788), os quartis das médias de dez anos. Manter a média até 2050 supõe que o país continue a achar e a desenvolver petróleo no ritmo do período do pré-sal.

## 3. Previsão das empresas

Soma dos programas anuais de produção entregues à ANP, uma edição só. O gás é a produção menos a reinjeção, antes do consumo próprio e da queima.

| | 2025 | 2026 | 2027 | 2028 | 2029 |
|---|---:|---:|---:|---:|---:|
| petróleo, mil b/d | 3745 | 4231 | 4399 | 4571 | 4440 |
| gás produzido, milhões de m³/d | 181,7 | 210,3 | 225,0 | 241,7 | 250,5 |
| gás sem reinjeção, milhões de m³/d | 86,4 | 99,3 | 103,6 | 103,4 | 102,0 |

Em 2025, a produção foi de 3770 mil b/d. A tendência de 10 anos daria 4,5% ao ano.

## 4. Destino do gás

Milhões de m³ por dia. O disponível é o que sobra da produção depois da reinjeção, do consumo próprio e da queima. A reinjeção é a que fecha a conta; a série própria da ANP dá 97,5 em 2025.

| ano | produzido | reinjetado | consumo próprio | queima | disponível | reinjetado, % |
|---:|---:|---:|---:|---:|---:|---:|
| 2000 | 36,3 | 7,5 | 4,7 | 6,5 | 17,6 | 21 |
| 2005 | 48,5 | 7,0 | 6,8 | 6,8 | 27,9 | 14 |
| 2010 | 62,8 | 12,0 | 9,7 | 6,6 | 34,5 | 19 |
| 2015 | 96,2 | 24,3 | 12,2 | 3,8 | 55,9 | 25 |
| 2020 | 127,5 | 54,7 | 14,6 | 3,4 | 54,8 | 43 |
| 2023 | 149,8 | 78,2 | 15,6 | 3,9 | 52,1 | 52 |
| 2024 | 153,2 | 82,5 | 15,8 | 4,3 | 50,6 | 54 |
| 2025 | 179,2 | 96,7 | 17,6 | 5,1 | 59,8 | 54 |

### Consumo próprio, com a produção realizada

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (produção parada) | 16,9 | -16,8 | 4,9 | 12,0 | 18,6 | 28,4 | 35,6 |
| metade do crescimento da bruta | 2,5 | -1,3 | 2,0 (0,01) | 3,3 (0,00) | 2,9 (0,01) | 2,8 | 4,0 |
| proporcional à bruta | 14,3 | 14,3 | 3,9 (0,32) | 10,2 (0,39) | 15,9 (0,20) | 23,7 | 30,4 |

### Queima, com a produção realizada

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (produção parada) | 17,8 | 5,7 | 15,7 | 23,8 | 22,5 | 25,5 | 33,8 |
| metade do crescimento da bruta | 25,8 | 21,3 | 15,9 (0,87) | 26,9 (0,35) | 32,4 (0,14) | 43,6 | 56,7 |
| proporcional à bruta | 38,8 | 36,8 | 17,0 (0,47) | 33,2 (0,14) | 46,6 (0,06) | 67,0 | 86,3 |

### Gás disponível, com o petróleo previsto

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| pelo destino do gás (adotada) | 14,8 | 3,1 | 8,8 (0,22) | 16,5 (0,46) | 20,0 (0,57) | 20,6 | 20,6 |
| pelo destino, reinjeção na tendência por 4 anos | 14,9 | 5,9 | 9,7 (0,93) | 17,4 (0,84) | 18,4 (0,58) | 23,6 | 28,9 |
| passeio aleatório (produção parada) | 15,6 | -8,0 | 9,6 | 18,6 | 23,4 | 25,8 | 23,9 |
| tendência de 10 anos | 29,0 | 25,2 | 9,6 (0,98) | 21,7 (0,67) | 35,9 (0,36) | 55,8 | 62,6 |
| acompanha o petróleo previsto, γ = 0,5 (até 26/12/2026) | 14,8 | 0,1 | 8,9 (0,23) | 16,7 (0,47) | 20,9 (0,60) | 21,2 | 17,3 |
| acompanha o petróleo previsto, γ = 1 | 16,4 | 8,2 | 8,7 (0,42) | 16,8 (0,72) | 22,0 (0,87) | 24,0 | 23,8 |

Só as 12 partidas que têm edição do PDE:

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| pelo destino do gás (adotada) | 14,7 | 1,4 | 9,1 (0,08) | 16,1 (0,27) | 19,0 (0,36) | 20,6 | 20,6 |
| pelo destino, reinjeção na tendência por 4 anos | 15,1 | 5,5 | 10,2 (0,98) | 17,8 (0,81) | 18,2 (0,53) | 23,6 | 28,9 |
| passeio aleatório (produção parada) | 16,5 | -10,7 | 10,2 | 19,5 | 24,8 | 25,8 | 23,9 |
| tendência de 10 anos | 28,7 | 24,6 | 9,3 (0,60) | 19,1 (0,96) | 32,2 (0,60) | 55,8 | 62,6 |
| acompanha o petróleo previsto, γ = 0,5 (até 26/12/2026) | 14,9 | -2,1 | 9,2 (0,08) | 16,5 (0,27) | 20,4 (0,37) | 21,2 | 17,3 |
| acompanha o petróleo previsto, γ = 1 | 15,9 | 6,4 | 8,5 (0,15) | 15,4 (0,44) | 19,7 (0,58) | 24,0 | 23,8 |
| PDE da época | 29,6 | 27,4 | 9,0 (0,60) | 15,6 (0,61) | 33,4 (0,34) | 64,0 | – |

Leitura:

- **O consumo próprio é previsível:** cresce metade da produção, com erro de 2,5%. A queima oscila sem relação com a produção; deixá-la parada é o que erra menos, e ela é pequena.
- **O destino explícito não prevê melhor nem pior o gás disponível:** 14,8% de erro, contra 14,8% da regra de antes. O que ele acrescenta é mostrar para onde o gás vai e deixar a reinjeção variar por cenário (`cenario_reinjecao`).
- **A reinjeção em si não se deixa prever pela própria série.** De 2012 a 2020 ela foi de 14% a 43% da produção; de 2023 a 2025, quase parou.
- **O teste não é o da projeção.** Até 2029, a projeção usa o que as empresas entregam à ANP, para o gás produzido e para o reinjetado, sem edições antigas públicas. Em 2025, elas previam 86,4 de gás não reinjetado, e saíram 82,5. Por isso só entra o crescimento.
