# Modos de operação das refinarias (gerado)

Gerado por `scripts/avaliar_modos_refino.py`. Equações REF-12 e REF-13 em `docs/rastreabilidade/lfmm.md`.

## O perfil quase não muda

Produção sobre a carga das refinarias do modelo, %:

| | 2005 | 2010 | 2015 | 2019 | 2020 | 2022 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| QAV | 4,2 | 4,5 | 4,9 | 6,0 | 3,2 | 4,3 | 5,1 |
| diesel A | 38,7 | 39,8 | 43,2 | 40,8 | 41,3 | 40,6 | 39,9 |
| óleo combustível | 15,0 | 13,4 | 12,5 | 11,7 | 16,7 | 15,9 | 15,2 |
| nafta | 7,8 | 6,6 | 3,7 | 4,4 | 6,0 | 5,2 | 4,5 |

O diesel fica entre 40% e 43% da carga desde 2009, com o preço dele sobre o do óleo combustível variando muito.

## Origem móvel, partidas de 2010 a 2024

Erro médio da produção, em pontos percentuais da carga, até dez anos à frente. Carga, demanda, comércio e preços são os realizados. Nas versões de preço, cada refinaria pode ir de um extremo a outro do que fez nos 10 anos até a partida, e o problema linear escolhe.

| | QAV | diesel A | óleo combustível | nafta |
|---|---:|---:|---:|---:|
| rendimentos fixos | 1,06 | 1,12 | 2,32 | 1,25 |
| QAV segue a demanda (adotada) | 0,69 | 1,18 | 2,32 | 1,20 |
| preço: QAV e diesel | 1,72 | 1,82 | 2,32 | 1,25 |
| preço: óleo combustível e diesel | 1,06 | 3,67 | 4,26 | 1,25 |
| preço: gasolina e diesel | 1,06 | 6,13 | 2,32 | 1,25 |

Sem 2020 e 2021:

| | QAV | diesel A | óleo combustível | nafta |
|---|---:|---:|---:|---:|
| rendimentos fixos | 0,92 | 1,15 | 1,93 | 1,24 |
| QAV segue a demanda (adotada) | 0,71 | 1,09 | 1,93 | 1,23 |

Erro do QAV pela regra, relativo ao dos rendimentos fixos:

| anos à frente | RMSE relativo | p (Diebold-Mariano) |
|---:|---:|---:|
| 1 | 0,56 | 0,37 |
| 3 | 0,61 | 0,09 |
| 5 | 0,70 | 0,03 |
| 8 | 0,68 | 0,07 |

Leitura:

- **Escolher o modo pelo preço piora.** O diesel vale quase sempre mais que o derivado de que ele sairia, então o problema linear vai ao extremo e fica lá. As refinarias não fazem isso: o limite está nas unidades e na qualidade, que o modelo não vê. A alternativa **não foi adotada**.
- **O QAV segue a demanda dele.** De um ano para o outro, cada ponto a mais de demanda por carga traz 0,82 ponto de produção; a regra usa 1. A demanda aqui é o consumo aparente, que contém a produção. Com o consumo final do BEN, que vem das vendas, o erro médio é quase o mesmo: 0,68.
- **O que ela não vê:** o QAV de voos internacionais, contado como exportação, que cresceu e hoje passa de um terço do total. Na projeção a exportação fica parada.
- **De onde ele sai:** 58% do diesel, pelas variações trimestrais de cada refinaria; o resto, por hipótese, da nafta.
- **Sem limites:** a parcela do QAV já foi de 3,2% a 6,4% da carga, e a projeção fica dentro disso. Um teto na maior parcela já vista impediria a regra de subir quando a partida é o próprio máximo, como em 2010.
- **Em 2026 a regra perde:** até outubro, o QAV foi 5,3% da carga, acima dos 5,1% de 2025, e ela o faz cair.
- A forma da regra foi escolhida conhecendo os anos do teste, e a pandemia pesa nele.

## Unidades novas (REF-13)

O Boaventura e o Trem 2 da Rnest entram como um segundo modo, com e sem a unidade, que o problema linear usa quando compensa (`config/refino_expansoes_fase5.yaml`). Não há história para testar: os volumes são os do plano de negócios da Petrobras.
