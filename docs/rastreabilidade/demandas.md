# Rastreabilidade das demandas setoriais (RDM-BR, CDM-BR, IDM-BR)

**Fonte do método:** Residential Demand Module (RDM, `source/resd.f`), Commercial Demand Module
(CDM, `source/comm.f`) e Industrial Demand Module (IDM, `source/ind.f`, que inclui a
agropecuária e a mineração) do NEMS, versão AEO2025, repositório
[EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit `1bfbb2af`. A conferência com a
documentação em PDF desses módulos ainda não foi feita.

## Como as demandas funcionam no NEMS e o que o NEMS-BR faz nesta etapa

No NEMS, o RDM parte do estoque de domicílios por tipo e região (`NEWHSE`, resd.f:2969), da
demanda de serviço por domicílio (aquecimento, refrigeração, cocção...) e da escolha de
equipamentos por custo e eficiência; o consumo responde ao preço com elasticidade de −0,15
distribuída em três anos (resd.f:4272). O CDM faz o mesmo sobre a área construída por tipo
de edifício (`COMFloorspace`, comm.f:837; `COMServiceDemand`, comm.f:1322). O IDM multiplica
a produção física ou o valor da produção de cada indústria pelo consumo por unidade (UEC),
que cai a uma taxa anual, a TPC (*technology possibility curve*): UEC(t) = UEC(base) ·
(1 + TPC)^n (`futuec`, ind.f:9563); a agropecuária tem a própria TPC (`AGTPC`, ind.f:12581).

No Brasil, não há base pública de estoque de equipamentos e área construída como a RECS e a
CBECS. O NEMS-BR desta etapa fica um nível acima: consumo por setor e grupo de fontes do BEN,
movido por um índice de atividade (domicílios e renda, valor adicionado), com uma tendência
autônoma que faz o papel da TPC e da troca de fontes. A tendência é calibrada para que, com a
atividade de referência, o consumo siga o PDE 2035 até 2035. Os preços entram na etapa 3.

**Na fase 5** o PIB, a população e a atividade vêm do MAM-BR (`mam.md`), e a tendência autônoma é zero
(`docs/estimacao/macro.md`, seção 3). O que esta página diz sobre reproduzir o PDE vale para a fase 4.

## Matriz

| Nº | Equação no NEMS-BR | Origem no NEMS | Status | Implementação | Teste |
|---|---|---|---|---|---|
| DEM-1 | PIB(t) = PIB de referência(t) · (1 + δ)^(t − 2025), com δ a entrada `pib_delta` | variáveis do módulo macro (MAM) | nativa (nota a) | `Atividade` | `test_pib_maior_aumenta_demandas_e_carga` |
| DEM-2 | Atividade: PIB per capita; população; domicílios = população / habitantes por domicílio; VA do setor = PIB · VA relativo ao PIB (PDE); indústria: A_g(t) = Σ_s w[s,g] · A_s(t), com A_s a produção do segmento s do BEN e w[s,g] a parcela dele no consumo do grupo de fontes g em 2025 | domicílios (resd.f:2969), área construída (comm.f:837), produção industrial (IDM) | adaptada (nota b) | `Atividade` | idem |
| DEM-3 | D[s,g,t] = D[s,g,2025] · escala_s(t) · A_s(t)^ε[s,g] · E(t)^θ[s,g] · exp(τ[s,g,t]), com E só na eletricidade residencial (DEM-11) e na comercial (DEM-12) | UEC × produção no IDM; consumo por domicílio e por área no RDM e no CDM | adaptada (nota c) | `DemandaSetorial` | `test_ano_base_reproduz_o_ben` |
| DEM-4 | τ calibrada: com a atividade de referência, D segue o PDE 2035 (total do setor da figura 2-2, composição pela razão de participação das figuras 2-4, 2-7, 2-9, 2-13 e 2-15); depois de 2035, inclinação de 2030–2035 | TPC (ind.f:9563, ind.f:12581) e calibração ao STEO | adaptada (nota d) | `calibrar_demandas.py` | `test_portao_demandas_seguem_o_pde_2035` |
| DEM-5 | Setor energético: cada grupo acompanha a oferta que o consome (refino, produção de petróleo, etanol de cana), com ε = 1 (óleo diesel: 0) e τ = 0; etanol de cana = demanda de etanol · ρ(t) | consumo próprio nos módulos de oferta (LFMM, HSM) | adaptada (nota e) | `DemandaSetorial._oferta` | `test_bagaco_segue_o_etanol_de_cana` |
| DEM-6 | Consumo por grupo de fontes = soma dos setores (fora do TDM-BR) | totais nacionais (`NATTOTAL`, ind.f:8741) | adaptada | `Consolidacao` | idem |
| DEM-7 | Índice da carga do SIN = consumo de eletricidade / o de 2025 · razão carga/consumo (fase 4: PDE; fase 5: parada em 2025) | demanda de eletricidade passada ao EMM | adaptada (nota f) | `Consolidacao` | idem |
| DEM-8 | (na fase 5, mais o gás e a eletricidade do hidrogênio, HID-4) Gás: demanda de mercado = não térmica de 2025 · (consumo final de gás / o de 2025) + térmica de 2025 · (geração a gás do EMM-BR / a de 2025); GLP: índice do consumo final de GLP, passado ao LFMM | demandas passadas ao NGMM e ao LFMM; consumo de combustível das usinas no EMM | adaptada (nota g) | `Consolidacao` | `test_gas_termico_segue_o_despacho` |
| DEM-9 | Resposta ao preço: D · Π_k R_k^η[s,g,k], com ln R_k = Σ_i w_i · ln(P_k(t−i) / P_k,ref(t−i)), w = 0,5; 0,35; 0,15; P_ref = preços da rodada de referência | elasticidade-preço com defasagem distribuída do RDM (resd.f:4272) | adaptada (nota h) | `DemandaSetorial._ln_razao_preco` | `test_resposta_ao_preco_segue_a_elasticidade_com_defasagem` |
| DEM-10 | Consumo industrial por segmento: D[s,t] = Σ_g D[g,t] · w[s,g] · A_s(t) / A_g(t) | consumo por indústria do IDM (`ind.f`) | adaptada (nota i) | `DemandaSetorial` | `test_consumo_por_segmento_soma_a_industria` |
| DEM-11 | Eletrodomésticos por domicílio: K(t) = Σ_a V(a) · S(t − a) / domicílios(t), com S de Weibull (mediana de 15 anos); na projeção, V(t) = V(2025) · domicílios · (PIB per capita)^1,92 | estoque de equipamentos do RDM (resd.f), por aparelho e safra | adaptada (nota j) | `edificios.Projecao` | `test_projecao_e_historico_dao_o_mesmo_estoque` |
| DEM-12 | Área comercial: F(t) = 0,985 · F(t − 1) + φ · VA dos serviços(t) | área construída, sobrevivente e nova, do CDM (comm.f:837) | adaptada (nota j) | `edificios.Projecao` | `test_area_constante_quando_a_obra_repoe_a_demolicao` |
| DEM-13 | Eletricidade do transporte na fase 5: trens e metrôs de 2025 (145 mil tep) · PIB(t) + eletricidade dos carros (FRT-8), sem a tendência do PDE | eletricidade do TDM | adaptada | `DemandaSetorial.rodar` | `test_eletricidade_dos_carros_parte_do_ben_e_entra_na_carga` |
| DEM-14 | Na fase 5, o segmento industrial "outros" segue o PIB, e não a produção física | produção por indústria do IDM | nativa (`docs/estimacao/demandas_fase5.md`) | `mam.modulos.Macro` | – |
| DEM-15 | Na fase 5, calor nas casas: D · exp(c(t) − c(2025)), com c(t) = [4,5% + 1,5% · (t − 2015)/10] · graus-dia acima de 22 °C; na projeção, a média de 2016 a 2025 | graus-dia no resfriamento do RDM (resd.f) | adaptada (`docs/estimacao/calor_solar_casas.md`) | `edificios.efeito_do_calor` | `test_calor_entra_na_demanda_das_casas` |
| DEM-16 | Na fase 5, solar usada em casa: soma ao consumo medido 16 tep por MW de geração distribuída, na capacidade média do ano; a atividade, o estoque, o calor e o preço agem só no medido | geração própria do RDM, que lá desconta da rede | nativa (idem) | `edificios.solar_propria`, `DemandaSetorial._solar` | `test_solar_se_soma_ao_consumo_medido` |
| DEM-17 | Na fase 5 e no teste retroativo, gás do setor energético = plataformas(2025) · C(t)/C(2025) + refinarias(2025) · carga(t)/carga(2025), com C o consumo próprio do E&P (EP-13); a parte das plataformas sai da demanda de mercado da DEM-8. Em 2025, plataformas pela ANP, 1,03 milhão de tep acima do BEN 2026 | consumo de gás nos campos (lease and plant fuel) do HSM/NGMM, fora da demanda dos setores | adaptada (`docs/estimacao/gas_setor_energetico.md`) | `DemandaSetorial._oferta`, `Consolidacao` | `test_gas_das_plataformas_segue_o_consumo_proprio` |

## Notas

**(a) PIB.** O NEMS recebe a macroeconomia do MAM (modelo da S&P Global). O NEMS-BR usa o PIB
do PDE 2035 como referência e aceita um desvio constante de crescimento, em pontos
percentuais ao ano, como entrada da rodada (`pib_delta`). O TDM-BR também lê esse PIB.

**(b) Atividade.** O valor adicionado de cada setor é o PIB vezes a razão VA/PIB da
referência (PDE 2035, figuras 1-9 e 1-10; depois de 2035, a diferença de taxas de 2030–2035).
Um PIB maior aumenta todos os setores na mesma proporção.

Na indústria, são 12 índices de produção: os 11 segmentos do BEN, com alimentos e bebidas em dois
(os derivados da cana seguem o açúcar; as outras fontes, o resto dos alimentos). Com ε = 1, a
média pesada por grupo de fontes é idêntica a somar produção × consumo por unidade nos segmentos.
O PDE publica o consumo de energia por segmento, só em gráfico, e não a produção. A produção de
referência é o consumo dividido pelo consumo específico: o da figura 9-6 (cimento, aço,
ferroligas, papel e açúcar) e, nos demais, uma queda comum de 1,5% ao ano, a que reproduz o
efeito intensidade da figura 2-3. Essa queda comum é hipótese. A média dá 2,7% ao ano, contra
2,6% do valor adicionado da transformação. Onde o PDE diz a produção em texto, a comparação é:
alumínio primário 1,5% e alumina 3,0% ao ano, contra 2,8% nos não ferrosos; pelotas +70% na
década, contra +40% na mineração e pelotização (que inclui a lavra). A tabela está em
`docs/estimacao/demandas_br.md`; o gráfico é lido por `scripts/extrair_pde_industria.py`. A taxa
é uma só na década, porque a leitura do gráfico (passo de 0,1 milhão de tep) não sustenta taxas
por quinquênio nos segmentos pequenos; a taxa do têxtil é a menos segura.

**(c) Elasticidades.** Ver `docs/estimacao/demandas_br.md`. Eletricidade residencial: 0,539
à renda per capita (Schmidt e Lima, 2004); comercial e pública: estimadas no BEN contra o VA
de serviços; lenha das casas: −1,49 à
renda per capita (nota k); demais grupos residenciais: 0 (seguem os domicílios; o GLP, a
população); indústria, agropecuária,
não energético e complemento do transporte: 1 (consumo por unidade de produto, como o IDM).

**(d) Tendência.** Só importa quando a atividade se afasta da referência: com o PIB do PDE,
o consumo de cada setor reproduz a figura 2-2 do PDE em 2030 e 2035 (portão: 0,5%). A
agropecuária usa a composição da figura 2-15, mas o total da figura 2-2 (as duas não batem).
Depois de 2035, a tendência continua na inclinação de 2030–2035, o que, em 2050, leva a
eletricidade a 69% do consumo residencial e a lenha a 7%. Na indústria, a tendência é por grupo
de fontes, não por segmento. A troca do índice único pelos segmentos não muda a referência até
2035 e muda o consumo industrial de 2050 em 0,1% (até 0,3% por fonte).

**(e) Setor energético.** O bagaço das destilarias acompanha o etanol de cana; os derivados e o gás das refinarias, a carga
delas; o gás das plataformas, o consumo próprio do E&P (DEM-17; na fase 4, todo o gás segue a carga); a eletricidade, a média simples de refino, produção de petróleo
e etanol de cana; o diesel fica constante. A escolha está em `docs/estimacao/setor_energetico.md`.
ρ é o etanol de cana produzido por unidade de demanda (o resto é milho e comércio exterior): na
projeção, figuras 8-7 e 8-9 do PDE (cai 10% até 2035); no teste retroativo, o BEN. O consumo
cresce 17,9% de 2025 a 2035, contra 24,4% no PDE (figura 2-2), e o nível relativo fica 5,2%
abaixo. A tabela 12-11 do PDE dá o consumo por fonte em 2035, mas não serve de alvo: o gás ali é
8,6 milhões de tep, contra 3,6 milhões no BEN de 2025, e parece incluir o consumo próprio do E&P,
que o BEN de 2025 não cobre por inteiro (a ANP registra 6,4 bilhões de m³).

**(f) Carga do SIN.** A carga do SIN não é o consumo final: exclui a autoprodução e a geração
distribuída e inclui perdas. A razão carga/consumo do PDE (2035: 1,03 em relação a 2025)
carrega essas diferenças; depois de 2035 fica fixa. Em 2035, a carga fica a 0,2% do PDE; em
2050, 5% abaixo da extrapolação usada na etapa 1.

Na fase 5, a razão fica parada em 2025, a regra de menor erro desde 2006 (`docs/estimacao/carga_consumo.md`). A do PDE subia
3,1% até 2035. A regra supõe que a autoprodução fora da rede cresça como o consumo; se crescer menos, a carga será maior.

**(g) Gás e GLP.** O consumo final de gás do BEN (41,5 milhões m³/d em 2025) não inclui a
cogeração e a autoprodução, que o BEN conta como transformação e o PDE põe na demanda não
térmica. A parte térmica é a das centrais de serviço público do BEN (20,6 milhões m³/d em 2025) e
acompanha a geração a gás do despacho do EMM-BR (4,3 GWmédios em 2025, da geração por usina do
ONS); a não térmica é o resto da demanda de mercado (45,1). Até dezembro de 2026 a térmica partia
dos 12 milhões m³/d do PDE (figura 7-6), ou 2,8 por GWmédio, o que exigiria 75% de eficiência; o
BEN dá 4,8, dentro da faixa de 4,5 a 4,9 observada desde 2015 (`docs/retro.md`). Em 2035 a parte não
térmica fica a menos de 3% do PDE; a térmica segue o despacho e difere dele.
O GLP segue o consumo final residencial, comercial, público e industrial; os demais
derivados fora do transporte continuam com os índices do PDE.

**(h) Preços.** Os preços vêm do módulo de preços (docs/rastreabilidade/precos.md). O pivô é
a rodada de referência (Brent de referência, PIB do PDE, afluência padrão): seus preços ficam em
`dados/espelhos/precos_referencia.parquet` (scripts/calibrar_precos_referencia.py), e nessa
rodada as demandas seguem o PDE. Em outro cenário, cada demanda responde à razão entre o
preço do ano e o de referência, com a defasagem do RDM. Elasticidades de longo prazo:

| setor | grupo | preços e elasticidades |
|---|---|---|
| residencial | eletricidade | tarifa residencial −0,085 |
| residencial | gás natural | gás residencial −0,15; GLP +0,10 |
| residencial | GLP | GLP −0,15; gás residencial +0,05; tarifa residencial +0,05 |
| residencial | lenha | GLP +0,20 |
| comercial e público | eletricidade | tarifa da classe −0,174 |
| agropecuário | eletricidade | tarifa rural −0,174 |
| comercial e público | gás natural | gás comercial −0,15; GLP +0,10 |
| comercial e público | GLP | GLP −0,15; gás comercial +0,10 |
| industrial | eletricidade | tarifa industrial −0,545; gás industrial +0,05 |
| industrial | gás natural | gás industrial −0,30; óleo combustível +0,20; tarifa industrial +0,10 |
| industrial | derivados de petróleo | óleo combustível −0,20; gás industrial +0,10 |
| industrial | GLP | GLP −0,20; gás industrial +0,10 |
| não energético | gás natural | gás industrial −0,20 |
| transporte (GNV) | gás natural | GNV −0,30 |

Eletricidade: elasticidades-preço de longo prazo de Schmidt e Lima (2004, *Revista
Brasileira de Economia* 58(1)): residencial −0,085, comercial −0,174, industrial −0,545;
público e rural com a comercial. Gás e GLP nos edifícios: a do RDM (−0,15). As da indústria
para combustíveis, do GNV e as cruzadas são hipóteses do NEMS-BR, a reestimar com o
histórico na fase 5. A tarifa de eletricidade vem do EFP-BR (docs/rastreabilidade/precos.md). Com o Brent 50% acima da
referência, em 2035: gás industrial −1,1% (o óleo sobe mais e o gás ganha participação),
derivados na indústria −4,9%, GLP residencial −1,5%, lenha residencial +3,2%, GNV −7,7%.

**(i) Consumo por segmento.** A tendência e o efeito de preço de um grupo de fontes valem igual
para todos os segmentos. Por isso o total da indústria e cada fonte seguem o PDE em 2035, mas os
segmentos não exatamente: o crescimento de 2025 a 2035 fica até 10% distante do PDE (ferroligas
abaixo, química acima). No IDM, cada indústria tem a própria tendência.

## O que fica para depois

A demanda por região (hoje nacional); a escolha de equipamentos por custo (o núcleo do RDM e
do CDM), que exige dados de estoque de equipamentos; a reestimação das elasticidades na fase 5.

**(j) Estoques dos edifícios.** O RDM e o CDM seguem cada aparelho e cada tipo de prédio; aqui há
um índice para os aparelhos e um para a área. As vendas são o volume do varejo de móveis e
eletrodomésticos (PMC/IBGE), que inclui móveis. A área é a do Atlas da EPE até 2023. θ é 0,29 no
residencial e 0,51 no comércio, estimados com ε fixo (`docs/estimacao/demandas_br.md`); a escolha
está em `docs/estimacao/eletricidade_edificios.md`. São hipóteses a vida mediana, a demolição de
1,5% ao ano e as vendas anteriores a 2000. A tendência desconta o estoque de referência em todos os
anos, então a referência não muda, nem depois de 2035. O estoque age nos cenários: com o PIB
crescendo 1 ponto a mais por ano, a eletricidade residencial fica 8,3% maior em 2035 e 26,9% em 2050
(só pela renda seriam cerca de 5,5% e 14%). A elasticidade das vendas é pouco precisa (erro-padrão
de 1,0) e o estoque não satura: a resposta de longo prazo é a parte menos segura.

**(k) Cocção nas casas.** Em DEM-3, a escala do GLP e a da lenha são a população; a dos outros grupos
residenciais, os domicílios. A lenha por habitante cai com a renda. Escolha em
`docs/estimacao/coccao_residencial.md`. O BEN não mede a lenha: a EPE a estima supondo estável a energia
útil para cozinhar por habitante. Na referência nada muda até 2035; depois, a lenha cai mais (−4,5% em
2050), porque a renda cresce em outro ritmo. Com o PIB crescendo 1 ponto a mais por ano, a lenha fica
13,7% menor em 2035 e 30,9% em 2050; antes não respondia. O GLP não absorve essa lenha: o modelo não
fecha a energia útil para cozinhar. O gás natural segue os domicílios, sem motor próprio para a
expansão da rede.
