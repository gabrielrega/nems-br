# O diesel dos caminhões e a atividade (gerado)

Gerado por `scripts/avaliar_diesel.py`. Erro médio, %, partidas de 2008 a 2024, com a atividade realizada.

## BEN, rodoviário

| | 1 ano | 3 anos | 5 anos | 10 anos | todos |
|---|---:|---:|---:|---:|---:|
| passeio aleatório | 3,5 | 9,0 | 11,5 | 15,7 | 12,7 |
| PIB, ajuste parcial (TDM-6, fase 2) | 2,9 | 5,9 | 7,5 | 11,1 | 8,5 |
| PIB, proporcional | 1,6 | 3,8 | 5,7 | 8,4 | 6,2 |
| 30% agropecuária, 70% transformação | 3,0 | 7,4 | 10,4 | 17,3 | 12,4 |
| 30% agropecuária, 70% serviços (adotada) | 2,1 | 4,5 | 5,4 | 3,1 | 4,0 |

Melhores pesos da grade, em agropecuária/transformação/extrativa/serviços: 30/0/0/70 (4,0%); 40/0/0/60 (4,1%); 30/0/10/60 (4,2%).

Com os pesos escolhidos só com o passado (partidas de 2014 a 2024), o erro é 3,7%, contra 3,6% do PIB.

## ANP, diesel B

| | 1 ano | 3 anos | 5 anos | 10 anos | todos |
|---|---:|---:|---:|---:|---:|
| passeio aleatório | 3,8 | 9,7 | 11,8 | 15,4 | 12,9 |
| PIB, ajuste parcial (TDM-6, fase 2) | 3,1 | 6,6 | 7,5 | 10,3 | 8,4 |
| PIB, proporcional | 1,7 | 4,3 | 5,7 | 8,1 | 6,3 |
| 30% agropecuária, 70% transformação | 2,8 | 7,6 | 10,3 | 17,0 | 12,4 |
| 30% agropecuária, 70% serviços (adotada) | 2,3 | 5,1 | 5,9 | 3,4 | 4,5 |

Melhores pesos da grade, em agropecuária/transformação/extrativa/serviços: 30/0/0/70 (4,5%); 20/0/0/80 (4,6%); 40/0/0/60 (4,6%).

Com os pesos escolhidos só com o passado (partidas de 2014 a 2024), o erro é 4,2%, contra 3,7% do PIB.

## A parcela das rodovias

A última medida do país é de 2021: rodovias com 68,5% das toneladas-quilômetro e ferrovias com 15,1% (ONTL, notas fiscais). As de outros anos usam outros métodos e não formam série. A produção das ferrovias existe por ano (ANTT); a carga total aqui segue a atividade.

| ano | ferrovias, bilhões de tku | por unidade de atividade, 2025 = 1 | parcela das ferrovias |
|---:|---:|---:|---:|
| 2006 | 238 | 0,93 | 13,3% |
| 2010 | 278 | 0,92 | 13,2% |
| 2015 | 332 | 1,00 | 14,3% |
| 2018 | 407 | 1,19 | 17,1% |
| 2020 | 365 | 1,07 | 15,3% |
| 2022 | 371 | 1,03 | 14,7% |
| 2025 | 408 | 1,00 | 14,3% |

Partidas de 2016 a 2024: manter a última parcela erra 0,9 ponto, e seguir a tendência de 10 anos, 1,8.

| erro do diesel, partidas de 2008 a 2024 | parcela constante | parcela que se observou |
|---|---:|---:|
| BEN, rodoviário | 4,0% | 4,1% |
| ANP, diesel B | 4,5% | 4,4% |

## O que fica na TDM-8

- Elasticidade 1, como no NEMS. Estimada nas variações anuais de 1997 a 2025: 1,03 (erro-padrão 0,16).
- O diesel por unidade de PIB subiu 16% de 2010 a 2025. Não há ganho de eficiência no agregado.
- Parcela das rodovias na carga: constante. A entrada `ferrovia: pde` põe a do PDE 2035 (figura 2-5), que vai de 69,9% em 2025 a 66,7% em 2035, e serve só de comparação. Vale para os caminhões, 78% do diesel rodoviário em 2024 (inventário do MMA).

## A resposta ao preço (TDM-9)

Variação anual do consumo contra a da atividade e a do preço real (ANP) no ano e nos dois anteriores. A tabela dá a soma dos três coeficientes do preço, com o erro-padrão.

| Brasil | 2005–2025 | até 2019 | sem 2020–2022 |
|---|---:|---:|---:|
| BEN, rodoviário | -0,18 (0,12) | -0,47 (0,21) | -0,42 (0,17) |
| ANP, diesel B | -0,20 (0,13) | -0,58 (0,22) | -0,47 (0,18) |

**Entre os estados**, com efeito de ano, a resposta ao próprio preço é -0,90 (0,19), e o preço dos vizinhos puxa 0,46 (0,17) para o outro lado. É caminhão abastecendo onde está mais barato, o que não reduz o consumo do país. Somados, -0,44 (0,21).

**Estimativas publicadas para o Brasil** (curto / longo prazo):

| estudo | dados | preço |
|---|---|---:|
| Luz (2015) | séries, 2001–2014 | −0,30 / −0,40 |
| Cardoso e Jesus | séries, 2003–2018 | −0,16 / −0,46 |
| Reis (2016) | 2001–2012 | −0,27 |
| Iooty et al. (2009) | 1970–2005 | −0,63 |
| [Revista de Economia e Agronegócio](https://periodicos.ufv.br/rea/article/download/11671/6843/59968) | estados, 2002–2016 | −0,53 |
| [Uchôa et al.](https://www.econjournals.com/index.php/ijeep/article/download/8787/4918/22142) | municípios, 2007–2016 | −1,36 |

As quatro primeiras são citadas pela quinta; não li os originais. As de estados e municípios incluem o abastecimento no vizinho.

**Teste por origem móvel**, com a atividade e o preço realizados (partidas de 2008 a 2024):

| elasticidade de longo prazo | BEN, rodoviário | ANP, diesel B |
|---:|---:|---:|
| 0,00 | 4,0% | 4,5% |
| -0,10 | 4,4% | 4,7% |
| -0,20 | 5,0% | 5,2% |
| -0,30 | 5,7% | 5,9% |
| -0,46 | 6,8% | 7,0% |
| -0,80 | 9,4% | 9,4% |
| -1,36 | 14,0% | 13,9% |

O preço real subiu 30% de 2010 a 2025, e o diesel por unidade de atividade não caiu. No nível, portanto, a resposta ao preço piora a previsão: algo que não está na equação compensou.

**Escolha.** A resposta existe nas variações anuais, e o nível não a confirma. Por isso ela age só no desvio do preço em relação à rodada de referência: a referência fica com a regra que menos erra, e os cenários respondem. Elasticidade de -0,3 no longo prazo, entre as estimativas do Brasil acima e abaixo das de séries publicadas, com 35% do efeito no primeiro ano (Cardoso e Jesus). A entrada `elasticidade_diesel` muda o valor, de 0 a −1,5.
