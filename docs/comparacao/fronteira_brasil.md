# A fronteira do Brasil entre o NEMS-BR e o WEPS

Gerado por `scripts/comparar_fronteira_brasil.py`, da tabela `config/fronteira_brasil.yaml` e da rodada `nems_weps` no cenário de referência. A EIA é comparação, e não alvo: o IEO2023 usa um Brent mais alto e dados até 2021 ou 2022.

## Valores

| Grandeza | Lado | 2026 | 2030 | 2035 | 2050 |
|---|---|---:|---:|---:|---:|
| PIB, 2026 = 100 | NEMS-BR | 100 | 106 | 112 | 122 |
|  | EIA, IEO2023 | 100 | 108 | 116 | 127 |
| População, milhões | NEMS-BR | 214 | 217 | 219 | 218 |
|  | EIA, IEO2023 | 220 | 224 | 228 | 231 |
| Produção de petróleo, milhões de b/d | NEMS-BR | 4,37 | 4,54 | 4,36 | 4,01 |
|  | WEPS, ligado | 4,37 | 4,54 | 4,36 | 4,01 |
|  | EIA, IEO2023 | 3,45 | 3,31 | 3,15 | 4,52 |
| Importação líquida de petróleo, milhões de b/d | NEMS-BR | −2,16 | −2,27 | −1,98 | −1,63 |
|  | WEPS, ligado | −2,16 | −2,27 | −1,98 | −1,63 |
| Carga do refino, milhões de b/d | NEMS-BR | 2,08 | 2,14 | 2,25 | 2,25 |
|  | WEPS, ligado | 2,21 | 2,27 | 2,38 | 2,38 |
| Demanda de derivados, sem coque, milhões de b/d | NEMS-BR | 2,29 | 2,36 | 2,40 | 2,43 |
|  | WEPS, ligado | 2,55 | 2,61 | 2,66 | 2,68 |
| Importação líquida de derivados, sem coque, milhões de b/d | NEMS-BR | 0,06 | 0,07 | 0,01 | 0,04 |
|  | WEPS, ligado | 0,26 | 0,27 | 0,20 | 0,23 |
| Gás nacional entregue, bilhões de pés cúbicos por dia | NEMS-BR | 1,84 | 2,18 | 2,48 | 2,09 |
|  | WEPS, ligado | 1,97 | 2,33 | 2,65 | 2,23 |
|  | EIA, IEO2023 | 2,79 | 2,79 | 2,79 | 2,88 |
| Demanda de gás, bilhões de pés cúbicos por dia | NEMS-BR | 2,34 | 2,18 | 2,48 | 2,09 |
|  | WEPS, ligado | 2,34 | 2,18 | 2,48 | 2,09 |
|  | EIA, IEO2023 | 4,21 | 4,76 | 4,46 | 3,99 |
| Importação líquida de gás, bilhões de pés cúbicos por dia | NEMS-BR | 0,50 | 0,00 | 0,00 | 0,00 |
|  | WEPS, ligado | 0,50 | 0,00 | 0,00 | 0,00 |
|  | EIA, IEO2023 | 1,42 | 1,97 | 1,67 | 1,11 |
| Consumo de carvão mineral e derivados, trilhões de Btu | NEMS-BR | 562 | 557 | 571 | 534 |
|  | EIA, IEO2023 | 589 | 601 | 635 | 671 |
| Geração de eletricidade, TWh | NEMS-BR | 721 | 770 | 853 | 1035 |
|  | EIA, IEO2023 | 724 | 740 | 783 | 852 |
| Importação líquida de eletricidade, TWh | EIA, IEO2023 | 0,00 | 0,00 | 0,00 | 0,00 |
| CO2 da queima de combustíveis, milhões de t | NEMS-BR | 425 | 432 | 451 | 445 |
|  | EIA, IEO2023 | 472 | 486 | 490 | 503 |
| Residências e comércio, trilhões de Btu | NEMS-BR | 1689 | 1796 | 1940 | 2296 |
|  | EIA, IEO2023 | 1687 | 1762 | 1872 | 2064 |

## Definições

| Grandeza | Situação | Definição | Tratamento |
|---|---|---|---|
| PIB | O WEPS tem, ainda sem ligação | PIB real. No WEPS, em dólares de 2015 por paridade de poder de compra; no NEMS-BR, um índice. | Comparar a variação. O nível do WEPS só entra em razões entre regiões. |
| População | O WEPS tem, ainda sem ligação | População residente nos dois. O NEMS-BR usa a projeção do IBGE; a EIA parte de uma população maior. | Vale a do NEMS-BR quando a região for ligada. |
| Produção de petróleo | Ligado, igual nos dois modelos | Petróleo e condensado. Sem líquidos de gás natural e sem biocombustíveis. | O NEMS-BR manda o total; o WHAM o distribui entre os tipos de petróleo. |
| Importação líquida de petróleo | Ligado, igual nos dois modelos | Só petróleo cru. | O NEMS-BR manda os volumes; o WHAM escolhe os parceiros. |
| Carga do refino | Ligado, com diferença de definição | Petróleo processado. No NEMS-BR, inclui outras cargas, que não são petróleo. | No WHAM, a carga é o que fecha o balanço de petróleo e inclui o resíduo do balanço da ANP, 0,13 milhão de b/d. |
| Demanda de derivados, sem coque | Ligado, com diferença de definição | Derivados de petróleo, sem etanol e sem biodiesel. A EIA inclui o que abastece navios e aviões em rota internacional; o NEMS-BR o conta como exportação. | Nas rodadas ligadas, a diferença de 2026 em querosene e óleo combustível (0,20 milhão de b/d) e em outros derivados (0,06) fica constante na demanda do WHAM. |
| Importação líquida de derivados, sem coque | Ligado, com diferença de definição | Derivados e líquidos de gás natural. | O WHAM fica 0,20 milhão de b/d acima, pelo consumo em rota internacional. Diesel e gasolina são iguais. |
| Gás nacional entregue | Ligado, com diferença de definição | No NEMS-BR, o gás já tratado que chega ao mercado, sem reinjeção, queima, consumo das plataformas e líquidos. No WEPS, a produção seca, com as perdas de transporte. | Nas rodadas ligadas, o entregue do NEMS-BR é a oferta do WHAM, que soma as perdas por cima. |
| Demanda de gás | Ligado, igual nos dois modelos | Consumo final, térmicas e refinarias. A EIA também soma o consumo do campo e dos dutos. | O gás das refinarias já está na demanda do NEMS-BR, e a refinaria do WHAM não pede mais. |
| Importação líquida de gás | Ligado, igual nos dois modelos | Gasoduto mais GNL. | O gás nacional não sai do país no WHAM, e a importação cobre o resto da demanda. |
| Consumo de carvão mineral e derivados | O WEPS desta trilha ainda não calcula | Carvão a vapor e metalúrgico, com o coque. No NEMS-BR, pelo poder calorífico inferior; na EIA, pelo superior, cerca de 5% maior. O carvão das usinas é estimado aqui com rendimento de 35%. | O NEMS-BR não separa produção nacional e importação. A importação sai por diferença quando o módulo de carvão for ligado. |
| Geração de eletricidade | O WEPS desta trilha ainda não calcula | No NEMS-BR, a geração que atende a carga do SIN. Na EIA, a de usinas e de cogeração, sem o calor. O total é parecido em 2026, mas a EIA tem bem menos solar. | Falta conciliar Itaipu e a solar de telhado antes de ligar. |
| Importação líquida de eletricidade | O WEPS desta trilha ainda não calcula | O IEO2023 público traz zero para todo o comércio de eletricidade da região. O NEMS-BR também não o calcula: a parte paraguaia de Itaipu não aparece separada da hidráulica. | Separar a parte paraguaia de Itaipu no NEMS-BR antes de ligar a eletricidade. |
| CO2 da queima de combustíveis | O WEPS desta trilha ainda não calcula | Só CO2 fóssil. Metano, óxido nitroso e fugitivas do NEMS-BR ficam fora, e o coque da siderurgia, que ele mostra à parte, entra. A EIA inclui as rotas internacionais. | Biomassa e biocombustíveis ficam fora nos dois. |
| Residências e comércio | O WEPS tem, ainda sem ligação | Residencial e comercial. O setor público está no comercial da EIA e à parte no NEMS-BR. | É o passo 4 do plano. |

## O que ainda sai de uma parcela da América do Sul e Central

`tests/test_fronteira_brasil.py` falha se aparecer outro dado assim.

| Onde | Dado |
|---|---|
| Dados publicados do IEO2023 | Eletricidade das refinarias (`qelrf`) |
| Dados publicados do IEO2023 | Gás das refinarias (`qngrf`) |
| Dados publicados do IEO2023 | Coque queimado nas refinarias (`qpcrf`) |
| Dados publicados do IEO2023 | Ganho de volume do refino (`svrefinerygain`) |
| Porte do WHAM | Capacidade das unidades de refino, fictícia no pacote (WHM-22) (`capacidade_unidade`) |
| Porte do WHAM | Expansão anual do refino, fictícia no pacote (WHM-22) (`expansao`) |
| Porte do WHAM | Frete entre o Brasil e os vizinhos, o do resto da região aos Estados Unidos (WHM-22) (`frete_vizinhos`) |
| Edifícios | Gasolina do comércio em 2021, 3,9 trilhões de Btu; o histórico do IEO2023 traz zero e a EIA preenche (`mg`) |
