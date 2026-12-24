# Crescimento, setores e tendência das demandas (gerado)

Gerado por `scripts/avaliar_macro.py`. Teste de origem móvel: partidas de 2010 a 2024, até dez anos à frente, com os dados até 2025. Erros em %, aproximados pelo logaritmo. As séries são as de hoje, já revisadas, e a população em idade ativa é a realizada; numa previsão da época, os dois seriam um pouco piores.

## 1. PIB

RMSE por horizonte; entre parênteses, o p-valor do Diebold-Mariano contra o passeio aleatório (perda quadrática, Newey-West). As previsões se sobrepõem e são poucas: os p-valores dizem pouco.

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (PIB parado) | 5,3 | -3,8 | 2,9 | 6,3 | 7,5 | 8,8 | 7,7 |
| média do PIB, 10 anos | 12,1 | 9,6 | 3,4 (0,42) | 9,1 (0,28) | 15,0 (0,17) | 23,2 (0,04) | 29,9 (0,00) |
| média do PIB, 20 anos | 10,3 | 9,5 | 3,0 (0,89) | 7,8 (0,58) | 12,9 (0,31) | 19,9 (0,06) | 25,0 (0,00) |
| média do PIB, 30 anos | 9,3 | 8,5 | 2,9 (0,99) | 7,4 (0,68) | 11,9 (0,38) | 18,0 (0,08) | 22,0 (0,00) |
| produtividade desde 2000 × população de 15 a 64 anos | 8,7 | 6,4 | 2,9 (0,98) | 7,3 (0,66) | 11,4 (0,36) | 16,2 (0,15) | 19,1 (0,02) |
| produtividade dos 10 anos anteriores × população | 10,3 | 6,4 | 3,3 (0,40) | 8,6 (0,26) | 13,4 (0,15) | 18,6 (0,07) | 21,9 (0,01) |
| função de produção, janela de 10 anos | 12,2 | 7,7 | 3,4 (0,29) | 9,3 (0,20) | 15,3 (0,11) | 22,7 (0,04) | 28,3 (0,00) |
| função de produção, janela de 15 anos | 10,7 | 8,5 | 3,2 (0,64) | 8,3 (0,43) | 13,6 (0,24) | 20,7 (0,08) | 26,1 (0,01) |

### Contra o PDE da época

As mesmas regras, só nas 13 partidas que têm edição do PDE.

| regra | erro médio | viés | RMSE, 1 ano | RMSE, 3 anos | RMSE, 5 anos | RMSE, 8 anos | RMSE, 10 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| passeio aleatório (PIB parado) | 6,0 | -4,5 | 3,5 | 7,5 | 9,0 | 9,1 | 7,5 |
| média do PIB, 10 anos | 12,6 | 10,0 | 3,3 (0,77) | 9,2 (0,54) | 14,9 (0,20) | 23,4 (0,01) | 30,4 (0,00) |
| média do PIB, 20 anos | 10,6 | 9,2 | 3,0 (0,51) | 7,8 (0,90) | 12,6 (0,42) | 19,7 (0,02) | 24,9 (0,00) |
| média do PIB, 30 anos | 9,5 | 8,3 | 2,9 (0,42) | 7,4 (0,97) | 11,5 (0,56) | 17,8 (0,03) | 22,1 (0,00) |
| produtividade desde 2000 × população de 15 a 64 anos | 9,2 | 6,5 | 2,9 (0,36) | 7,4 (0,98) | 11,4 (0,51) | 16,4 (0,05) | 19,5 (0,00) |
| produtividade dos 10 anos anteriores × população | 10,7 | 6,7 | 3,3 (0,74) | 8,9 (0,55) | 13,3 (0,20) | 18,6 (0,02) | 22,2 (0,00) |
| função de produção, janela de 10 anos | 12,9 | 8,5 | 3,4 (0,92) | 9,6 (0,43) | 15,3 (0,11) | 23,1 (0,01) | 29,0 (0,00) |
| função de produção, janela de 15 anos | 11,5 | 9,0 | 3,1 (0,60) | 8,4 (0,74) | 13,6 (0,29) | 21,1 (0,02) | 27,0 (0,00) |
| PDE da época | 14,2 | 13,8 | 2,8 (0,38) | 8,4 (0,77) | 15,3 (0,26) | 28,0 (0,02) | 38,0 (0,00) |

Leitura:

- **Adotada: produtividade desde 2000 × população de 15 a 64 anos.** Erra 9,2%, contra 14,2% do PDE da época, e é a melhor entre as que crescem. O viés do PDE é de 13,8%, quase todo o erro dele.
- **A função de produção não ganha da tendência**, com as duas janelas, e foi descartada. Parâmetros: α = 0,4, depreciação de 5% ao ano e K/Y de 2,8 em 1996.
- **O PIB parado erra menos do que todas.** É o retrato de 2010–2025, que tem duas recessões, e não uma projeção defensável para 2050. Mostra que até a tendência adotada pode ser otimista: o viés dela também é positivo.
- A regra foi escolhida conhecendo os anos do teste.

PIB por pessoa de 15 a 64 anos, % ao ano até 2025: desde 2000, 1,12; desde 2005, 1,17; desde 2010, 0,63; desde 2015, 0,92. O cenário baixo usa a taxa desde 2010.

## 2. Setores

Erro médio da razão entre o volume do setor e o PIB. A tendência é a média desde o começo da série (1996 nas contas nacionais, 2002 na produção física), igual para todos.

| valor adicionado | proporcional ao PIB | tendência inteira | metade da tendência | tendência amortecida (adotada) |
|---|---:|---:|---:|---:|
| agropecuaria | 11,3 | 8,8 | 9,9 | 9,5 |
| servicos | 1,2 | 0,8 | 1,0 | 0,9 |
| transformacao | 9,3 | 3,7 | 6,0 | 5,0 |
| construcao | 12,4 | 12,9 | 12,6 | 12,8 |
| extrativa | 7,0 | 8,4 | 7,2 | 7,5 |
| impostos | 1,8 | 2,8 | 2,2 | 2,4 |
| média | 7,2 | 6,2 | 6,5 | 6,4 |

| produção física | proporcional ao PIB | tendência inteira | metade da tendência | tendência amortecida (adotada) |
|---|---:|---:|---:|---:|
| cimento | 9,5 | 14,1 | 11,8 | 12,6 |
| ferro-gusa e aço | 6,9 | 8,8 | 6,1 | 6,7 |
| ferroligas | 12,0 | 17,7 | 14,8 | 15,7 |
| mineração e pelotização | 9,8 | 15,9 | 12,6 | 13,7 |
| não ferrosos | 13,8 | 16,4 | 15,0 | 15,5 |
| química | 5,6 | 5,0 | 3,9 | 4,1 |
| açúcar (derivados da cana) | 13,7 | 15,7 | 14,6 | 15,0 |
| alimentos e bebidas, exceto derivados da cana | 4,9 | 7,2 | 3,6 | 4,5 |
| têxtil | 18,8 | 13,1 | 9,0 | 8,5 |
| papel e celulose | 12,7 | 8,9 | 10,1 | 9,6 |
| cerâmica | 9,3 | 8,3 | 8,7 | 8,5 |
| outros | 14,6 | 7,8 | 10,2 | 9,0 |
| média | 11,0 | 11,6 | 10,0 | 10,3 |

Nenhuma regra ganha nos dois quadros: a tendência inteira é um pouco melhor no valor adicionado e a pior na produção física. A metade e a amortecida (φ = 0,9) ficam perto da melhor em ambos. Fica a amortecida, porque a participação dos setores se estabiliza em vez de seguir caindo ou subindo até 2050.

## 3. Tendência autônoma das demandas

Erro do consumo com a atividade realizada, sem efeito de preço, pesado pelo consumo. As elasticidades são as da projeção, estimadas com a amostra inteira.

| setor | sem tendência (adotada) | tendência de 10 anos | tendência de 15 anos | metade da de 15 anos | de 15 anos, amortecida |
|---|---:|---:|---:|---:|---:|
| agropecuario | 5,3 | 5,9 | 5,6 | 4,7 | 4,9 |
| comercial | 5,7 | 7,7 | 7,8 | 6,7 | 7,2 |
| industrial | 5,2 | 6,3 | 6,3 | 5,2 | 5,5 |
| nao energetico | 14,1 | 20,6 | 18,6 | 15,0 | 16,0 |
| publico | 6,1 | 8,2 | 7,8 | 6,2 | 6,6 |
| residencial | 5,3 | 7,2 | 6,3 | 5,3 | 5,5 |
| transportes complemento | 14,9 | 34,5 | 41,4 | 22,6 | 27,4 |
| total | 6,3 | 8,4 | 8,1 | 6,5 | 6,9 |
| total, 10 anos à frente | 9,0 | 14,8 | 14,8 | 10,0 | 10,5 |

Somar uma tendência estimada no passado piora o total. Por isso a fase 5 roda **sem tendência autônoma**: o consumo segue a atividade, os domicílios, os estoques e os preços. Em alguns grupos pequenos uma tendência ajudaria (derivados de petróleo na indústria, outras fontes nas casas); a regra é uma só para não escolher caso a caso depois de ver o resultado.
