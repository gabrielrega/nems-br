# O erro da eletricidade, setor por setor (gerado)

Gerado por `scripts/avaliar_eletricidade.py`. O tamanho do erro de cada setor está em `../comparacao/retro2010.md`; a leitura, em `../retro.md`.

## Prédios públicos: elasticidade de longo prazo (adotada)

O consumo segue o valor adicionado dos serviços. A elasticidade vinha das variações anuais, que só captam o curto prazo. Em níveis, ela já era bem maior com dados até 2010.

| elasticidade | valor em 2010 | valor em 2025 | erro médio | viés | em 2025, partindo de 2010 | p, 8 anos à frente |
|---|---:|---:|---:|---:|---:|---:|
| variações anuais (antes) | 0,50 | 0,50 | 5,5% | -4,1% | -11,9% | – |
| variações anuais, só o passado | -0,45 | 0,46 | 8,3% | -7,3% | -29,2% | 0,05 |
| níveis (adotada) | 0,99 | 0,99 | 5,2% | -1,1% | -1,5% | 0,89 |
| níveis, só o passado | 0,82 | 0,99 | 5,6% | -1,6% | -5,3% | 0,96 |

O erro médio quase não muda; o que cai é o viés. A constante e a dummy de 2020 e 2021 são as das outras estimações em níveis.

## Temperatura e conta de luz (não adotadas)

Efeito sobre o que sobra do consumo depois da atividade e do estoque, em níveis; erro-padrão Newey-West entre parênteses.

| setor | temperatura, % por °C | conta de luz, elasticidade |
|---|---:|---:|
| casas | 3,7 (2,2) | -0,06 (0,08) |
| comércio | 5,9 (1,6) | -0,13 (0,05) |
| público | 4,4 (1,3) | -0,05 (0,07) |

- **Casas:** nem o calor nem o preço explicam o salto de 2023 a 2025. Em 2025 a temperatura (25,16 °C) voltou a ficar perto da de 2010 (25,33 °C), e o consumo não voltou. A conta de luz real era 96 em 2025, com 2010 = 100.
- **Comércio:** o calor pesa, mas o erro do setor já é pequeno, e na projeção o ano é sempre de clima médio.
- É uma média anual do país inteiro, que mistura a Amazônia com onde as pessoas moram. Graus-dia por cidade, pesados pela população, seriam o teste certo.

## Campo e indústria (não adotados)

Sem efeito de preço.

| motor | partidas de 1996 a 2007, até 2010 | partidas de 2010 a 2024 | viés |
|---|---:|---:|---:|
| campo: valor adicionado, ε = 1 (em uso) | 5,1% | 7,6% | -3,3% |
| campo: valor adicionado, ε = 1,5 | 10,2% | 10,0% | 3,9% |
| campo: área plantada, ε = 1 | 8,1% | 7,7% | -4,9% |
| indústria "outros": PIB, ε = 1 (em uso) | 5,0% | 8,0% | -7,7% |
| indústria "outros": serviços, ε = 1 | 4,8% | 7,3% | -6,7% |
| indústria "outros": PIB, ε = 1,5 | 6,9% | 6,4% | -6,0% |

- **Campo:** nenhum motor testado ganha nos dois períodos.
- **Indústria "outros":** o consumo cresceu 47% de 2020 a 2025, com o PIB em 18%. Antes de 2010 os dois andavam juntos: quem estivesse em 2010 não teria como escolher uma elasticidade maior. O BEN não diz que atividade está por trás do salto.
