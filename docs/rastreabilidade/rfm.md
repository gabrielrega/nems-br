# RFM-BR: renováveis e geração distribuída (fase 5)

Referência: *Renewable Fuels Module* (RFM) do NEMS,
[documentação](https://www.eia.gov/outlooks/aeo/nems/documentation/renewable/pdf/RFM_AEO2025.pdf) e
[premissas](https://www.eia.gov/Outlooks/Aeo/assumptions/pdf/RFM_Assumptions.pdf). O RFM entrega ao EMM o recurso de cada
renovável por região, com multiplicadores de custo em degraus (100% a 200%), e o custo que cai com o aprendizado. A geração distribuída
fica nos módulos de demanda. A difusão daqui segue o modelo 4MD da EPE
([NT DEA-SEE 014/2022](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-689/topico-639/NT_Metodologia_4MD_PDE_2032_VF.pdf)).

Calibração: `scripts/calibrar_renovaveis.py`. Roda na `fase5.yaml`, antes da ECP (`ecp.md`).

## Matriz

| Nº | Equação no RFM-BR | Origem | Status | Implementação | Teste |
|---|---|---|---|---|---|
| RFM-1 | `N(t) = N(t−1) + (p + q·N/M)·(M − N)`, `M = MP · E(t)/E(2025) · exp(−0,3·T)`, `T = 3,2 · custo · tarifa(2025)/tarifa(t−1) · fio(2025)/fio(t)` | difusão e retorno nos módulos de demanda; 4MD | adaptada (nota a) | `Renovaveis.rodar` | `test_geracao_distribuida_parte_do_cadastro_da_aneel` |
| RFM-2 | Capacidade nova de eólica e solar enche degraus de custo crescente por subsistema | curvas de oferta de vento e sol | adaptada (nota b) | `resolver_despacho`, `custo_degraus` | `test_degraus_do_recurso_em_custo_crescente` |
| RFM-3 | Investimento × índice de custo do cenário; cada safra paga a anuidade do seu ano | aprendizado tecnológico | adaptada (nota c) | `Expansao._custos` | `test_anuidade_e_a_do_ano_de_cada_safra` |
| RFM-4 | `cana(t) = 673 Mt · [w · etanol de cana + (1 − w) · açúcar]` (índices, 2025 = 1); as usinas atuais exportam na proporção dela; potência nova ≤ `(86 − 30,3) · cana / 8.760 / fator − contratada` | oferta de biomassa por região | adaptada (nota d) | `potencial_bagaco`, `Despacho.montar`, `Expansao.rodar` | `test_bagaco_acompanha_a_cana` |

## Notas

**(a) Geração distribuída.** Não usa o PDE. A capacidade é a do [cadastro da ANEEL](https://dadosabertos.aneel.gov.br/dataset/relacao-de-empreendimentos-de-geracao-distribuida)
pela data de conexão: 49,7 GW no fim de 2025 e 57,0 em 23 de dezembro de 2026. Conexões entram no cadastro com atraso: em janeiro de 2026 ele dava 43,5 GW
para o fim de 2025. O mercado potencial `MP` é a potência que geraria todo o consumo de residências, comércio, setor público e agropecuária (BEN), a 1.223 kWh por
kW (geração de 2025 da EPE sobre a capacidade média do ano), vezes a parcela com telhado próprio: 67% dos domicílios são próprios (PNAD Contínua 2025) e 84%
são casas, o que dá 56% se as duas coisas forem independentes. Ele cresce com o consumo do modelo. São 177 GW, e 69 com o retorno de hoje.

O retorno de 3,2 anos em 2025 é o de uma [residência de 4 kWp](http://www.pv-magazine-brasil.com/2025/09/30/com-queda-de-precos-sistemas-residenciais-ampliam-representatividade-em-gd-diz-greener/)
que paga pelo uso da rede (Greener); a sensibilidade de 0,3 por ano é a do 4MD. `fio` desconta a cobrança gradual da rede da Lei 14.300/2022, com duas hipóteses:
70% da energia é injetada e o fio B pesa 28% na tarifa. `p` e `q` vêm dos acréscimos de 2016 a 2026.

**O histórico não identifica o tamanho do mercado** (`docs/estimacao/geracao_distribuida.md`). Em origem móvel, o mercado do telhado erra 24% na média e o que
soma a geração remota (`mercado_gd: amplo`), 58%; por isso o primeiro é a referência. Nenhum ganha de repetir o acréscimo do último ano (20%), sobretudo a até quatro anos. **Depois de
2030 a capacidade já está perto do teto, e o que a move é o teto:** o consumo, o custo e a tarifa. O consumo das demandas setoriais ainda carrega a tendência do PDE. Um só
mercado para o país, sem bateria atrás do medidor, sem limite de rede e sem efeito da renda.

**(b) Recurso.** Eólica: 309 GW no Nordeste e 234 no Sul a 100 m, com a parcela viável do país (522 de 880 GW; Pereira, INCT-Clima, 2016, citado pelo
[BNB](https://www.bnb.gov.br/s482-dspace/bitstream/123456789/1045/1/2021_CDS_200.pdf)). Descontado o que existe, um terço vai para cada degrau. O
primeiro é o lugar médio dos projetos que já foram a leilão (ANEEL); os outros, o meio do terço pior e o décimo pior, com a energia 16% e 26% mais cara no Nordeste e 8% e
19% no Sul (`docs/estimacao/custos_eletricos.md`). **A divisão em terços é hipótese.** O último degrau é aberto. Solar: 307 GWp só na melhor faixa de irradiação, em área já antropizada, e mais 6.513
GWp com fator 2% menor; o segundo degrau, o último, fica 16% (Nordeste) a 23% (Sudeste) mais caro ([EPE, NT PR 04/18](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-227/topico-416/NT04%20PR_RecursosEnergeticos%202050.pdf),
tabela 30). O recurso solar não limita a expansão. Não há eólica em alto-mar, nem eólica nova no Sudeste e no Norte, por falta de fator de capacidade representativo.

**(c) Custo.** Exógeno, porque o Brasil segue o preço mundial dos equipamentos. A entrada `custo_renovaveis` escolhe entre `constante`,
`conservador` (padrão) e `moderado`, do ATB 2025 do NREL ([solar](https://atb.nlr.gov/electricity/2025/utility-scale_pv),
[eólica](https://atb.nlr.gov/electricity/2025/land-based_wind)); a bateria, da projeção de 2025 do
[NREL](https://www.mercomindia.com/li-ion-battery-prices-could-drop-to-108-kwh-in-2050-nrel), casos alto e médio, com o custo do leilão de 2026 valendo em 2028. Em 2050 a solar custa 15% menos no conservador e 51% no moderado.
O padrão é o conservador porque a usina brasileira já custa pouco: US$ 672 por kW de painel em 2025, 10% menos que em 2024 (IRENA). A queda da
eólica depois de 2035 supõe uma duplicação da capacidade mundial.
A parte importada acompanha o câmbio real da rodada: 57% na solar (módulos e inversores de uma usina, [Greener, 2021](https://www.absolar.org.br/wp-content/uploads/2021/07/Estudo-Estrategico-GC-2021-Greener.pdf)), 35% na eólica e 60% na
bateria (hipóteses). O mesmo índice vale para a geração distribuída.

**(d) Bagaço.** A safra 2025/26 teve [673 milhões de t](https://www.gov.br/conab/pt-br/assuntos/noticias/producao-de-cana-de-acucar-chega-a-673-2-milhoes-de-toneladas-na-safra-2025-26),
metade para etanol, em açúcar total recuperável. A outra metade segue a produção de açúcar do módulo industrial. As usinas mandaram
[20,4 TWh](https://unicadata.com.br/download_media.php?idM=11207225) à rede em 2025, 30 kWh por t; eram [34 em 2016](https://periodicos.ufrn.br/casoseconsultoria/article/download/22883/13313/73687).
Com caldeira de alta pressão e só o bagaço, dá 86 ([SENAI](https://ojs.rpqsenai.org.br/index.php/rpq/en/article/download/220/219),
[Revista Opiniões](https://sucroenergetico.revistaopinioes.com.br/en/revista/detalhes/13-reflexoes/)); a palha fica de fora. É o teto técnico: a exportação por tonelada está parada
desde 2016. Na referência a cana sobe a 710 Mt em 2035 e cai a 588 em 2050. A ECP não prevê a queda: constrói 8,2 GW, e em 2050 a cana só sustenta 6,9.

## Resultados

| | 2035 | 2050 | 2050, custo moderado |
|---|---:|---:|---:|
| geração distribuída, GW | 85 | 109 | 160 |
| eólica nova, GW | 0 | 53 | 49 |
| solar centralizada nova, GW | 0 | 0 | 0 |

Com o PIB na tendência (`mam.md`). Com o do PDE, a eólica nova vai a 23 GW em 2035 e 159 em 2050, e a solar centralizada, a 0 e 55.

- Com `mercado_gd: amplo`, a geração distribuída vai a 127 GW em 2035 e 177 em 2050, e tira 13 GW de eólica nova em 2050.
- Com a solar barata, a distribuída ocupa o espaço da centralizada.
- A bateria entra a partir de 2036, pela potência (`ecp.md`): 42 GW em 2050, 55 no custo moderado.
