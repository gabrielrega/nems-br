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

## Matriz

| Nº | Equação no NEMS-BR | Origem no NEMS | Status | Implementação | Teste |
|---|---|---|---|---|---|
| DEM-1 | PIB(t) = PIB de referência(t) · (1 + δ)^(t − 2025), com δ a entrada `pib_delta` | variáveis do módulo macro (MAM) | nativa (nota a) | `Atividade` | `test_pib_maior_aumenta_demandas_e_carga` |
| DEM-2 | Atividade: PIB per capita; domicílios = população / habitantes por domicílio; VA do setor = PIB · VA relativo ao PIB (PDE); indústria = média de transformação e extrativa, pesada pelo consumo de 2025 | domicílios (resd.f:2969), área construída (comm.f:837), produção industrial (IDM) | adaptada (nota b) | `Atividade` | idem |
| DEM-3 | D[s,g,t] = D[s,g,2025] · escala_s(t) · A_s(t)^ε[s,g] · exp(τ[s,g,t]) | UEC × produção no IDM; consumo por domicílio e por área no RDM e no CDM | adaptada (nota c) | `DemandaSetorial` | `test_ano_base_reproduz_o_ben` |
| DEM-4 | τ calibrada: com a atividade de referência, D segue o PDE 2035 (total do setor da figura 2-2, composição pela razão de participação das figuras 2-4, 2-7, 2-9, 2-13 e 2-15); depois de 2035, inclinação de 2030–2035 | TPC (ind.f:9563, ind.f:12581) e calibração ao STEO | adaptada (nota d) | `calibrar_demandas.py` | `test_portao_demandas_seguem_o_pde_2035` |
| DEM-5 | Setor energético: cada grupo acompanha a oferta que o consome (refino, produção de petróleo, etanol), com ε = 1 e τ = 0 | consumo próprio nos módulos de oferta (LFMM, HSM) | adaptada (nota e) | `DemandaSetorial._oferta` | `test_ligacoes_com_a_oferta_perto_do_pde` |
| DEM-6 | Consumo por grupo de fontes = soma dos setores (fora do TDM-BR) | totais nacionais (`NATTOTAL`, ind.f:8741) | adaptada | `Consolidacao` | idem |
| DEM-7 | Índice da carga do SIN = consumo de eletricidade / o de 2025 · razão carga/consumo do PDE | demanda de eletricidade passada ao EMM | adaptada (nota f) | `Consolidacao` | idem |
| DEM-8 | Gás: demanda de mercado = não térmica de 2025 · (consumo final de gás / o de 2025) + térmica do PDE; GLP: índice do consumo final de GLP, passado ao LFMM | demandas passadas ao NGMM e ao LFMM | adaptada (nota g) | `Consolidacao` | idem |

## Notas

**(a) PIB.** O NEMS recebe a macroeconomia do MAM (modelo da S&P Global). O NEMS-BR usa o PIB
do PDE 2035 como referência e aceita um desvio constante de crescimento, em pontos
percentuais ao ano, como entrada da rodada (`pib_delta`). O TDM-BR também lê esse PIB.

**(b) Atividade.** O valor adicionado de cada setor é o PIB vezes a razão VA/PIB da
referência (PDE 2035, figuras 1-9 e 1-10; depois de 2035, a diferença de taxas de 2030–2035).
Um PIB maior aumenta todos os setores na mesma proporção.

**(c) Elasticidades.** Ver `docs/estimacao/demandas_br.md`. Eletricidade residencial: 0,539
à renda per capita (Schmidt e Lima, 2004); comercial e pública: estimadas no BEN contra o VA
de serviços; demais grupos residenciais: 0 (seguem os domicílios); indústria, agropecuária,
não energético e complemento do transporte: 1 (consumo por unidade de produto, como o IDM).

**(d) Tendência.** Só importa quando a atividade se afasta da referência: com o PIB do PDE,
o consumo de cada setor reproduz a figura 2-2 do PDE em 2030 e 2035 (portão: 0,5%). A
agropecuária usa a composição da figura 2-15, mas o total da figura 2-2 (as duas não batem).
Depois de 2035, a tendência continua na inclinação de 2030–2035, o que, em 2050, leva a
eletricidade a 69% do consumo residencial e a lenha a 8%.

**(e) Setor energético.** O bagaço das destilarias acompanha o etanol; o gás natural e os
derivados, a carga das refinarias; o diesel, a produção de petróleo; a eletricidade, uma
média das três. Em 2035, o consumo fica 2% abaixo do PDE.

**(f) Carga do SIN.** A carga do SIN não é o consumo final: exclui a autoprodução e a geração
distribuída e inclui perdas. A razão carga/consumo do PDE (2035: 1,03 em relação a 2025)
carrega essas diferenças; depois de 2035 fica fixa. Em 2035, a carga fica a 0,2% do PDE; em
2050, 4% abaixo da extrapolação usada na etapa 1.

**(g) Gás e GLP.** O consumo final de gás do BEN (41,5 milhões m³/d em 2025) não inclui a
cogeração e a autoprodução, que o BEN conta como transformação e o PDE põe na demanda não
térmica (53,7 milhões m³/d). A parte térmica (12 milhões m³/d em 2025) segue o PDE (figura
7-6) até a etapa 3, quando virá do despacho do EMM-BR. Em 2030 a demanda fica 6% abaixo do
PDE, que prevê novas fábricas de fertilizantes e mais gás nas refinarias; em 2035, 1% abaixo.
Depois de 2035, as tendências levam a demanda acima da extrapolação anterior, com mais GNL.
O GLP segue o consumo final residencial, comercial, público e industrial; os demais
derivados fora do transporte continuam com os índices do PDE.

## O que fica para a etapa 3

Preços: elasticidade-preço do consumo (no RDM, −0,15 com defasagem distribuída) e escolha
entre fontes (eletricidade, GLP, gás natural, lenha) pelos preços ao consumidor, com a
tarifa de eletricidade e o preço do gás formados pela oferta; o consumo de gás das térmicas
vindo do EMM-BR; a demanda por região (hoje nacional).
