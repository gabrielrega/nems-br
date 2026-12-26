# Rastreabilidade do HMM-BR e do CCATS-BR (hidrogênio e captura de CO2)

**Fonte do método:** Hydrogen Market Module (HMM) e Carbon Capture, Allocation, Transportation, and
Sequestration Module (CCATS) do NEMS, pelas premissas do AEO2026
([HMM](https://www.eia.gov/outlooks/aeo/assumptions/pdf/HMM_Assumptions.pdf),
[CCATS](https://www.eia.gov/outlooks/aeo/assumptions/pdf/CCATS_Assumptions.pdf)). O código dos dois módulos
não foi lido. Resultados e limites em `docs/estimacao/hidrogenio_ccs.md`.

## Matriz

| Nº | Equação no NEMS-BR | Origem no NEMS | Status | Implementação | Teste |
|---|---|---|---|---|---|
| HID-1 | Demanda = 338 mil t das refinarias em 2025 · carga(t) / carga(2025) + amônia do cenário | demanda dos módulos de refino e indústria | adaptada (nota a) | `Hidrogenio.rodar` | `test_producao_atende_a_demanda` |
| HID-2 | Custo nivelado por rota: capital anualizado, operação, gás, eletricidade, CO2 emitido e CO2 armazenado | tabelas 1, 2 e 7 do HMM | adaptada (nota b) | `custos` | `test_custos_e_escolha` |
| HID-3 | O que as unidades existentes não atendem é repartido por um logit nos custos | problema linear do HMM | adaptada (nota c) | `parcelas` | idem |
| HID-4 | O gás da amônia, menos o que a eletrólise poupa, entra no balanço de gás; a eletricidade, na carga | consumo passado ao NGMM e ao EMM | adaptada | `Consolidacao.rodar` | `test_amonia_soma_gas` |
| HID-5 | A emissão do hidrogênio das refinarias (EMI-5) cai com a parcela da eletrólise | emissões do HMM | adaptada | `Emissoes.rodar` | – |
| CAP-1 | Custo por fonte = captura (NETL) + US$ 30 de transporte e armazenamento | custo de captura dos outros módulos e rede do CCATS | adaptada (nota d) | `custo_total` | `test_etanol_e_a_captura_mais_barata` |
| CAP-2 | A parcela capturada sobe 1/15 do teto por ano enquanto o preço de carbono cobre o custo, e não volta | expansão do CCATS | nativa (nota e) | `Captura.rodar` | `test_preco_de_carbono_traz_captura` |
| CAP-3 | Capturado = parcela · CO2 da fonte, com o projeto em obra como mínimo | projetos em construção | adaptada | idem | `test_sem_preco_so_o_projeto_em_obra` |
| CAP-4 | Emissão líquida = emissão − capturado | EPM | adaptada | idem | `test_preco_de_carbono_traz_captura` |
| – | Rede de dutos, reservatórios, recuperação avançada de petróleo, créditos fiscais | CCATS | não implementada | – | – |
| – | Hidrogênio em transporte, eletricidade e exportação; armazenamento em cavernas | HMM | não implementada | – | – |

## Notas

**(a) Demanda.** O uso das refinarias é o da EPE para 2025. O consumo de hidrogênio que nasce como subproduto
na química (61 mil t) fica fora, porque não pede gás nem decisão. As fábricas de amônia estavam paradas em
2025. O consumo delas sai das vendas de 2026 da Bahia e de Sergipe.

**(b) Custos.** Os valores são os que a EIA usa, em dólares de 2023, corrigidos pela inflação americana. O
gás é ao custo médio de suprimento do modelo, sem margem de distribuição e sem carbono, que entra à parte;
a eletricidade é a tarifa média da indústria. A taxa de 8% em 20 anos é hipótese.

**(c) Unidades existentes.** Somam a demanda de 2025 e as 200 mil t ociosas que a EPE estima, e saem em linha
reta em 25 anos (hipótese). As unidades novas ficam até o fim. O logit é estreito (US$ 0,10 por kg): perto do
empate as rotas dividem o mercado; fora dele, a mais barata leva tudo.

**(d) Captura.** NETL, *Cost of Capturing CO2 from Industrial Sources*, 2023: US$ 32,0 no etanol, 61,7 no
hidrogênio de refinaria e 65,9 na siderurgia, em dólares de 2018, com compressão e sem transporte nem
armazenamento. Os US$ 30 são da AIE, citados pela ANP.

**(e) Ritmo.** O início em 2031, os 15 anos e o teto de 90% são hipóteses. A captura instalada não é
desligada se o preço cair.

**O CO2 da amônia** vira ureia e é liberado no campo. Está na agropecuária do inventário, e não aqui.
