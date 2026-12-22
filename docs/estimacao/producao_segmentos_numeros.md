# Produção física por segmento: números

Gerado por scripts/montar_base_industria.py. Não edite à mão. Desenho e leitura em `producao_segmentos.md`.

## Índice de produção (2022 = 100) e consumo de energia

Intensidade: consumo de energia por unidade de produção. O consumo é o do BEN.

| segmento | origem | 2002 | 2010 | 2025 | produção 2010–2025 | consumo 2010–2025 | intensidade 2010–2025 |
|---|---|---:|---:|---:|---:|---:|---:|
| Cimento | toneladas | 61,3 | 93,0 | 105,4 | +13,3% | +13,6% | +0,3% |
| Ferro-gusa e aço | toneladas | 86,8 | 96,6 | 98,0 | +1,5% | -2,4% | -3,8% |
| Ferroligas | toneladas | 68,4 | 88,2 | 103,7 | +17,5% | +10,7% | -5,8% |
| Mineração e pelotização | pim | 65,8 | 112,5 | 112,3 | -0,2% | -17,6% | -17,5% |
| Não ferrosos | toneladas | 71,2 | 107,6 | 108,8 | +1,1% | -11,5% | -12,5% |
| Química | pim | 82,9 | 99,4 | 97,9 | -1,6% | -11,1% | -9,7% |
| Alimentos e bebidas | composta | 81,7 | 103,2 | 115,3 | +11,7% | +12,7% | +1,0% |
| Têxtil | pim | 182,8 | 182,0 | 111,4 | -38,8% | -37,5% | +2,2% |
| Papel e celulose | toneladas | 43,5 | 66,1 | 113,2 | +71,2% | +61,6% | -5,6% |
| Cerâmica | pim | 75,6 | 95,6 | 93,9 | -1,8% | -13,1% | -11,5% |
| Outros | pim | 107,3 | 133,4 | 101,2 | -24,1% | +30,4% | +71,7% |

## Teste de intensidade fixa

Erro do consumo industrial total se cada segmento mantivesse o consumo por unidade do ano
base e só a produção mudasse, sem elasticidade, preço nem tendência. O índice único é a
média de transformação e extrativa (valor adicionado) que o modelo usava antes.

| ano base | motor | erro médio absoluto | viés | erro em 2025 |
|---|---|---:|---:|---:|
| 2010 | segmentos | 1,1% | -0,6% | +0,1% |
| 2010 | índice único | 9,8% | -9,8% | -17,9% |
| 2012 | segmentos | 1,4% | +1,3% | +1,9% |
| 2012 | índice único | 7,9% | -7,5% | -14,7% |

Parte do acerto do total é compensação entre segmentos. Somando os erros em valor
absoluto, o erro médio é 5,4% com base 2010 e 5,4% com base 2012. Erro médio absoluto por segmento:

| segmento | base 2010 | base 2012 |
|---|---:|---:|
| Cimento | 3,8% | 2,7% |
| Ferro-gusa e aço | 2,6% | 1,8% |
| Ferroligas | 4,4% | 5,7% |
| Mineração e pelotização | 17,0% | 19,3% |
| Não ferrosos | 9,5% | 14,4% |
| Química | 5,3% | 6,4% |
| Alimentos e bebidas | 1,5% | 2,3% |
| Têxtil | 11,0% | 3,4% |
| Papel e celulose | 1,5% | 1,4% |
| Cerâmica | 9,3% | 9,5% |
| Outros | 22,6% | 18,6% |

## Pesos dos segmentos compostos

| segmento | série | peso |
|---|---|---:|
| Alimentos e bebidas | açúcar | 70,6% |
| Alimentos e bebidas | exceto açúcar | 29,4% |
| Alimentos e bebidas, exceto açúcar | 10.1 | 31,0% |
| Alimentos e bebidas, exceto açúcar | 10.2 | 0,8% |
| Alimentos e bebidas, exceto açúcar | 10.3 | 7,6% |
| Alimentos e bebidas, exceto açúcar | 10.4 | 10,0% |
| Alimentos e bebidas, exceto açúcar | 10.5 | 9,8% |
| Alimentos e bebidas, exceto açúcar | 10.6 | 13,6% |
| Alimentos e bebidas, exceto açúcar | 10.8 | 1,4% |
| Alimentos e bebidas, exceto açúcar | 10.9 | 14,7% |
| Alimentos e bebidas, exceto açúcar | 11 | 11,2% |
| Mineração e pelotização | PA | 46,4% |
| Mineração e pelotização | MG | 53,6% |
| Outros | 12 | 0,5% |
| Outros | 14 | 2,6% |
| Outros | 15 | 2,8% |
| Outros | 16 | 8,3% |
| Outros | 21 | 2,9% |
| Outros | 22 | 17,3% |
| Outros | 23.1 | 8,9% |
| Outros | 23.3 | 5,7% |
| Outros | 23.9 | 7,7% |
| Outros | 25 | 9,3% |
| Outros | 26 | 1,4% |
| Outros | 27 | 4,3% |
| Outros | 28 | 7,0% |
| Outros | 29 | 14,4% |
| Outros | 30 | 1,4% |
| Outros | 31 | 2,5% |
| Outros | 32 | 3,0% |
