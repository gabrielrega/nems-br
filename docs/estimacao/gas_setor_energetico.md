# Gás natural do setor energético

Gerado por `scripts/avaliar_gas_energetico.py`.

## O que há na conta

Mil tep. Plataformas: consumo próprio da ANP menos o gás úmido das autoprodutoras. Refinarias: o resto, gás seco. MME: sem a RNEST; 2025, de janeiro a setembro.

| ano | setor energético | plataformas | refinarias | hidrogênio ("outras transformações") | carga das refinarias, milhões de m³ | gás das refinarias no MME, milhões de m³/d |
|---|---:|---:|---:|---:|---:|---:|
| 2015 | 5.325 | 1.703 | 3.621 | 1.941 | 115,1 | 11,6 |
| 2016 | 5.528 | 1.792 | 3.736 | 1.895 | 106,5 | 11,4 |
| 2017 | 5.297 | 1.688 | 3.609 | 1.719 | 100,8 | 10,9 |
| 2018 | 6.060 | 1.803 | 4.257 | 874 | 100,2 | – |
| 2019 | 5.277 | 1.665 | 3.612 | 2.144 | 101,4 | – |
| 2020 | 4.986 | 1.497 | 3.489 | 2.653 | 102,9 | – |
| 2021 | 4.718 | 1.589 | 3.129 | 2.358 | 105,5 | 9,2 |
| 2022 | 4.345 | 1.609 | 2.736 | 1.729 | 112,3 | 8,4 |
| 2023 | 4.096 | 1.770 | 2.326 | 1.677 | 116,3 | 9,2 |
| 2024 | 3.839 | 2.137 | 1.702 | 2.103 | 115,7 | 9,8 |
| 2025 | 3.620 | 1.888 | 1.732 | 2.302 | 114,7 | 11,4 |

## Gás das plataformas: BEN e ANP

Milhões de m³. BEN: gás úmido das autoprodutoras mais o do setor energético.

| ano | BEN | ANP | diferença |
|---|---:|---:|---:|
| 2015 | 4.453 | 4.451 | 2 |
| 2018 | 5.015 | 5.014 | 1 |
| 2019 | 5.171 | 5.171 | 0 |
| 2020 | 5.336 | 5.353 | -17 |
| 2021 | 5.223 | 5.224 | -1 |
| 2022 | 5.303 | 5.302 | 1 |
| 2023 | 5.697 | 5.697 | 0 |
| 2024 | 5.793 | 5.795 | -2 |
| 2025 | 5.395 | 6.432 | -1.037 |

## Previsão

Erro médio, partidas de 2015 a 2024, alvos até 2025, motores realizados.

| regra | BEN como publicado | 2025 com o consumo próprio da ANP |
|---|---:|---:|
| todo o gás com a carga das refinarias (modelo) | 30,2% | 25,6% |
| plataformas com o consumo próprio, resto com a carga | 32,4% | 26,9% |
| constante | 22,3% | 18,1% |

## Leitura

- **A queda é toda das refinarias.** De 2015 a 2025, elas vão de 3.621 para 1.732 mil tep; as plataformas quase não mudam. A carga das refinarias é a mesma.
- **O hidrogênio explica pouco:** sobe 361 mil tep.
- **O MME não mostra a queda:** o gás entregue às refinarias em 2025 é quase o de 2015. Uma mudança no que o BEN conta nessa linha é possível, mas é inferência: não achei nota da EPE.
- **2025 não fecha com a ANP.** Faltam 1.030 mil tep de gás das plataformas; nos outros anos conferidos, as duas fontes coincidem. Pode ser dado preliminar.
- **Nada muda no modelo.** Separar plataformas e refinarias não reduz o erro, e a regra constante só ganha porque a carga caiu e voltou no período.
- 2016 e 2017 usam o gás seco das autoprodutoras interpolado.
- Fontes: BEN 2016, 2019 a 2026 (matrizes em unidades comerciais); ANP; MME, Boletim de Acompanhamento da Indústria de Gás Natural, outubro de 2018 e setembro de 2025.
