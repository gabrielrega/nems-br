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
| gás sem reinjeção, milhões de m³/d | 86,4 | 99,3 | 103,6 | 103,4 | 102,0 |

Em 2025, a produção foi de 3770 mil b/d. A tendência de 10 anos daria 4,5% ao ano.

## 4. Gás disponível

Produção menos reinjeção, queima e consumo próprio.

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (produção parada) | 15,6 | -8,0 | 9,6 | 18,6 | 23,4 | 25,8 | 23,9 |
| tendência de 10 anos | 29,0 | 25,2 | 9,6 (0,98) | 21,7 (0,67) | 35,9 (0,36) | 55,8 | 62,6 |
| acompanha o petróleo previsto, γ = 0,5 (adotada) | 14,8 | 0,1 | 8,9 (0,23) | 16,7 (0,47) | 20,9 (0,60) | 21,2 | 17,3 |
| acompanha o petróleo previsto, γ = 1 | 16,4 | 8,2 | 8,7 (0,42) | 16,8 (0,72) | 22,0 (0,87) | 24,0 | 23,8 |

Só as 12 partidas que têm edição do PDE:

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (produção parada) | 16,5 | -10,7 | 10,2 | 19,5 | 24,8 | 25,8 | 23,9 |
| tendência de 10 anos | 28,7 | 24,6 | 9,3 (0,60) | 19,1 (0,96) | 32,2 (0,60) | 55,8 | 62,6 |
| acompanha o petróleo previsto, γ = 0,5 (adotada) | 14,9 | -2,1 | 9,2 (0,08) | 16,5 (0,27) | 20,4 (0,37) | 21,2 | 17,3 |
| acompanha o petróleo previsto, γ = 1 | 15,9 | 6,4 | 8,5 (0,15) | 15,4 (0,44) | 19,7 (0,58) | 24,0 | 23,8 |
| PDE da época | 29,6 | 27,4 | 9,0 (0,60) | 15,6 (0,61) | 33,4 (0,34) | 64,0 | – |

O gás disponível cresce menos do que o petróleo porque a parte reinjetada aumenta. Com γ = 0,5, cada 1% de petróleo a mais traz 0,5% de gás. É um valor redondo, escolhido pelo erro, e não estimado. A tendência é a pior regra, e nenhuma acerta o vaivém da reinjeção.
