# Usinas contratadas

`reserva_capacidade.csv`: contratos dos leilões de reserva de capacidade, transcritos à mão. `mw_contratado` é a
disponibilidade de potência, já sem as paradas; `receita_fixa`, em R$ do leilão por MW e ano (média do produto nos leilões 02/2026,
03/2026, 05/2026 e 06/2026).

| leilão | o que é | fonte |
|---|---|---|
| 11/2021 | 1º leilão de potência. Só os projetos sem liminar na lista da EPE; Termopernambuco antecipada para outubro de 2024 | [informe da EPE](https://utebeta.com.br/wp-content/uploads/2023/05/BETA-LEILAO-INFORME-VENCEDORES-LRC2021.pdf) |
| 08/2022 | energia de reserva da Lei 14.182/2021, inflexível a 70% | [CCEE](https://www.ccee.org.br/documents/80415/919432/resumo_vendedor_2LRC.pdf/deee6acd-6ecd-3b29-ea31-040151162ffa) |
| 02/2026 | gás, carvão e ampliação de hidrelétricas, 18.977 MW | [CCEE, por usina](https://www.ccee.org.br/documents/80415/31088149/resultado_vendedor_4LRCAP.pdf/81fc4d77-2d85-6628-48b2-19560c937920) e [EPE, por produto](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-912/Informe%20Vencedores%20LRCAP%20G%C3%A1s,%20Carv%C3%A3o%20e%20UHE%2014.pdf) |
| 03/2026 | óleo, diesel e biodiesel, 501 MW | [ANEEL](https://www.gov.br/aneel/pt-br/assuntos/noticias/2026/leilao-de-reserva-de-capacidade-contrata-501-321-mw), [eixos](https://eixos.com.br/energia-eletrica/petrobras-e-a-maior-vencedora-do-3-lrcap-com-3325-mw-contratados/) |
| 05/2026 e 06/2026 | baterias, resultado provisório até a habilitação | [CCEE](https://www.ccee.org.br/documents/80415/37727269/resumo_vendedor_6LRCAP.pdf/970f7630-51f3-a7f7-6602-a67205b19cae), [Estudos Elétricos](https://estudoseletricos.com/leilao-de-reserva-de-capacidade-2026-resultado/) |

A soma por produto do leilão 02/2026 confere com a da EPE até o quilowatt.

`usinas.parquet`: gerado por `scripts/montar_base_usinas.py` do cadastro (SIGA), do acompanhamento da expansão (RALIE) e dos
resultados de leilões da ANEEL, e da lista de usinas do ONS.
