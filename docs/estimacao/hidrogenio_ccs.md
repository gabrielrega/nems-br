# Hidrogênio e captura de CO2 (gerado)

Gerado por `scripts/comparar_hidrogenio_ccs.py`. Equações em `docs/rastreabilidade/hmm_ccats.md`; parâmetros e fontes em `dados/parametros/hidrogenio_ccs.yaml`. Dólares de 2025.

## Hidrogênio, sem preço de carbono

| mil t | 2026 | 2030 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|---:|
| refinarias | 360 | 371 | 390 | 390 | 390 |
| amônia | 75 | 75 | 75 | 75 | 75 |
| total | 435 | 446 | 465 | 465 | 465 |

| custo em unidade nova, US$/kg | 2026 | 2030 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|---:|
| reforma | 2,5 | 2,7 | 2,8 | 2,3 | 2,1 |
| reforma com captura | 3,5 | 3,6 | 3,7 | 3,3 | 3,1 |
| eletrólise | 10,4 | 10,5 | 10,3 | 10,0 | 10,0 |

- **A eletrólise não entra em nenhum cenário.** Com a tarifa média da indústria, só a eletricidade custa mais que o hidrogênio da reforma. O modelo não representa eletrólise ligada direto a uma usina eólica ou solar, nem exportação de hidrogênio.
- **A amônia muda o balanço de gás.** As fábricas da Bahia e de Sergipe voltaram a operar em 2026, e o consumo delas não estava no ano base: são 1,0 milhão de m³/d. A entrada `cenario_amonia=planos` soma a de Três Lagoas.

## Captura

| fonte | captura, transporte e armazenamento, US$/t |
|---|---:|
| fermentação do etanol | 71 |
| hidrogênio existente nas refinarias | 109 |
| coque da siderurgia | 114 |

| CO2 capturado, milhões de t | 2030 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| Sem preço (referência) | 0,4 | 0,4 | 0,4 | 0,4 |
| SBCE (30 em 2040, 60 em 2050) | 0,4 | 0,4 | 0,4 | 0,4 |
| US$ 100 desde 2035 | 0,4 | 4,5 | 14,1 | 19,7 |
| AIE, emissão líquida zero | 0,4 | 9,5 | 32,0 | 55,9 |

| emissões da energia, milhões de t | 2030 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| Sem preço (referência), brutas | 441 | 458 | 467 | 451 |
| Sem preço (referência), líquidas | 441 | 458 | 466 | 451 |
| SBCE (30 em 2040, 60 em 2050), brutas | 441 | 455 | 458 | 440 |
| SBCE (30 em 2040, 60 em 2050), líquidas | 440 | 455 | 457 | 440 |
| US$ 100 desde 2035, brutas | 439 | 434 | 440 | 432 |
| US$ 100 desde 2035, líquidas | 439 | 429 | 426 | 413 |
| AIE, emissão líquida zero, brutas | 439 | 429 | 429 | 418 |
| AIE, emissão líquida zero, líquidas | 438 | 421 | 409 | 393 |

- **Sem preço de carbono, só há o projeto de Lucas do Rio Verde** (0,42 milhão de t por ano, a partir de 2027). A obra terminava em setembro de 2026 e faltava a licença da ANP.
- **O preço do mercado regulado não paga nenhuma captura:** a mais barata custa US$ 71, contra 60 em 2050. Um estudo da [OGCI](https://www.ogci.com/wp-content/uploads/2024/03/CCUS-Brazil-WP-PT-vf.pdf) dá US$ 75 para o etanol no Brasil, com transporte.
- **No cenário da AIE,** o etanol responde por 20 dos 56 milhões de t de 2050. O carbono dele é biogênico e conta como remoção; supõe-se que receba o mesmo preço. O da siderurgia está fora do total da energia e só desconta de `total_com_coque`.

## Limites

- Os custos de captura são de plantas dos Estados Unidos. O de transporte e armazenamento é um valor único, sem mapa de reservatórios.
- O ritmo é hipótese: nada além do projeto em obra antes de 2031, e 15 anos para chegar a 90% da fonte.
- Ficam de fora: cimento (o CO2 do calcário não está nas emissões da energia), usinas a gás, captura do ar e o CO2 que os campos do pré-sal já reinjetam.
- A eletricidade da compressão está no custo, mas não na carga do sistema.
- A receita da captura não baixa o preço do etanol.
- A eletricidade e o gás do hidrogênio pagam o preço do ano, sem ver o futuro.
