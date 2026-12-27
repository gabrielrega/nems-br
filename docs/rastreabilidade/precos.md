# Rastreabilidade dos preços da energia ao consumidor (fase 4, etapa 3)

Etapa 3a: gás natural, GLP e óleo combustível (PRE). Etapa 3b: tarifa de eletricidade (TAR).

**Fonte do método:** no NEMS, os preços ao consumidor saem dos módulos de oferta: o NGMM
calcula o preço do gás no *city gate* pelo equilíbrio de oferta e demanda e soma as margens
de distribuição por setor; o LFMM dá os preços dos derivados por região e setor; o EMM dá o
da eletricidade pelo submódulo de finanças e preços (EFP). Repositório
[EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit `1bfbb2af`.

No Brasil, as distribuidoras de gás compram uma carteira de contratos indexados ao petróleo
(gás nacional, gás boliviano e GNL), e o preço ao consumidor final é regulado pelos estados:
custo do gás, margem da distribuidora e tributos. O módulo de preços do NEMS-BR segue essa
estrutura. A tarifa de eletricidade segue o custo médio, como o EFP (`emm/tarifa.py`).

## Matriz

| Nº | Equação no NEMS-BR | Origem no NEMS | Status | Implementação | Teste |
|---|---|---|---|---|---|
| PRE-1 | Preço do gás por origem (nacional, Bolívia, GNL) = preço de 2025 · Brent / Brent de 2025; no GNL, vezes `gas_mundial` | preços de importação e de suprimento do NGMM | adaptada (nota a) | `PrecosEnergia.rodar` | `test_ano_base_reproduz_os_precos_de_2025` |
| PRE-2 | Custo médio de suprimento = média dos preços por origem ponderada pela oferta do NGMM-BR; Bolívia e GNL com o transporte | preço no *city gate* (equilíbrio) | adaptada (nota b) | idem | `test_brent_alto_encarece_o_gas_e_reduz_a_demanda` |
| PRE-3 | Preço por segmento (industrial, comercial, residencial, GNV) = o de 2025 + 1,27 · variação do custo de suprimento em reais | margens de distribuição por setor do NGMM | adaptada (nota c) | idem | idem |
| PRE-4 | GLP (P13) e óleo combustível = preço de 2025 + variação da paridade de importação do IEM-BR em reais | preços dos derivados ao consumidor do LFMM | adaptada (nota d) | idem | idem |
| CO2-3 | Na fase 5, preço de carbono somado ao do gás, do GLP, do óleo combustível e ao custo variável das térmicas | ver `epm.md`, nota g | adaptada | `PrecosEnergia._carbono` | `test_preco_chega_aos_combustiveis_pelo_que_emitem` |
| PRE-5 | Índice do custo do combustível das térmicas: gás = custo de suprimento em reais, com as origens do ano anterior, / o de 2025; óleo = paridade do óleo combustível em reais / a de 2025; carvão importado = preço mundial em reais / o de 2025 (`carvao_mundial`, `docs/estimacao/preco_carvao.md`) | preço dos combustíveis das usinas no EMM | adaptada | idem | idem |
| TAR-1 | Custo variável: 8760 · Σ_g (CVU_g·T_g − CVU_g,2025·T_g,2025), com o CVU de ELE-7 e a geração térmica do despacho | custo de combustível na receita requerida do EFP | adaptada (nota f) | `TarifaEletricidade.rodar` | `test_brent_alto_encarece_a_eletricidade` |
| TAR-2 | Capacidade nova: Σ_g ΔCap_g · (investimento · FRC(8%, vida) + O&M fixo + encargos), com a capacidade acrescentada desde 2025 (do PDE na fase 4; contratada e da ECP na fase 5) | custo de capital e O&M na receita requerida do EFP | adaptada (nota g) | idem | idem |
| TAR-3 | Custo médio = (E_2025 · c_2025 + TAR-1 + TAR-2) / E(t); tarifa da classe = tarifa de 2025 + (custo médio − c_2025) | preço médio = receita requerida / vendas (EFP) | adaptada (nota h) | idem | `test_tarifa_de_2025_e_a_do_informativo` |

## Notas

**(a) Ano base.** Boletim Mensal de Acompanhamento da Indústria de Gás Natural do MME,
setembro de 2025 (US$/MMBtu): contratos do Novo Mercado de Gás com as distribuidoras
(molécula e transporte), média de quatro contratos, 10,77; gás boliviano na fronteira, média
de 2025, 6,42; GNL importado, valor médio de 2025 no Anuário da ANP, 9,99. Os dois últimos são preços
na fronteira e somam 1,86 de transporte, a média dos mesmos quatro contratos, constante. Todos são indexados ao petróleo nos
contratos. O GNL importado acompanha o da Ásia, que segue o Brent com desvios grandes; a entrada
`gas_mundial` os representa (`docs/estimacao/preco_gas_mundial.md`).

**(b) Carteira, não preço marginal.** O NGMM-BR decide as quantidades por ordem de mérito
(nacional, gasoduto, GNL). O preço que chega ao consumidor é o custo médio da carteira, como
nos contratos das distribuidoras. Em 2025: 10,34 US$/MMBtu.

**(c) Segmentos.** Preço com tributos do Boletim do MME: industrial (20.000 m³/d), média de
2025, 18,60 US$/MMBtu; comercial (800 m³/mês) e residencial (12 m³/mês), setembro, levados à
média do ano pela razão com o industrial; GNV, levantamento de preços da ANP, média de 2025
ponderada pelos postos. A margem de distribuição fica fixa em reais de 2025; a variação do
custo do gás passa com os tributos sobre o valor (ICMS 12% e PIS/Cofins 9,25%, "por dentro":
fator 1,27). Gás natural com PCS de 9.400 kcal/m³ (0,0373 MMBtu/m³).

**(d) GLP e óleo combustível.** GLP: botijão de 13 kg do levantamento da ANP, média de 2025
ponderada pelos postos (R$ 109,49), em R$/GJ pelo PCI de 11.100 kcal/kg. A variação da
paridade de importação passa inteira (os tributos do P13 são por volume). Óleo combustível:
não há preço público ao consumidor industrial, então o preço é a própria paridade de
importação; serve para a troca entre óleo e gás na indústria.

**(e) Preços de referência.** As demandas respondem à razão entre o preço do ano e o da
rodada de referência (Brent de referência, PIB do PDE, afluência padrão), gravado em
`dados/espelhos/precos_referencia.parquet` por scripts/calibrar_precos_referencia.py. O
teste `test_precos_de_referencia_estao_atualizados` avisa quando a calibração muda e o
arquivo precisa ser refeito. O Brent dos três cenários do repositório tem 2025 igual ao
observado (69,14 US$/bbl, média anual da EIA), o ano base do modelo.

**(f) Custo variável.** A diferença entre o custo variável das térmicas no ano e o de 2025 entra
inteira no custo médio, como nos contratos por disponibilidade e nos encargos de serviço do
sistema. Os pisos térmicos (as térmicas a gás inflexíveis da Lei 14.182) e o preço do gás
aparecem aqui.

**(g) Capacidade nova.** Investimento, O&M fixo e encargos do PDE 2035 (figuras 3-19 a 3-21):
solar e eólica da faixa 2, gás 100% flexível, biomassa de bagaço da faixa 2, hidrelétrica
como PCH da faixa 2, nuclear e carvão nacional. Taxa de 8% a.a. real e vidas úteis de 25
anos (30 a hidrelétrica, 40 a nuclear) são hipóteses. A capacidade é a do PDE (figuras 3-6 e
3-23) na fase 4. Na fase 5, custos e capacidade saem do PDE (`ecp.md`, nota a): a escolhida pela ECP-BR entra no lugar da parte indicativa, e as usinas
contratadas de eólica, solar, PCH e biomassa pagam a mesma anuidade das novas. As térmicas,
as baterias e as ampliações de hidrelétricas contratadas em leilões de reserva de capacidade custam a receita fixa do contrato, em reais de
2025: R$ 37 bilhões em 2030 e 43 em 2035. Ficam fora as usinas que já recebiam por contrato de leilão em 2025, porque o contrato novo toma o lugar
do antigo, e a energia de reserva da Lei 14.182, cuja geração já paga o custo variável do gás (hipóteses).

**(h) Tarifa.** Tarifa média faturada por classe em dezembro de 2025 (Informativo Tarifário do
Setor Elétrico 2025, MME, tabela 7, R$/MWh): residencial 746,42; comercial 828,28; industrial
785,53; rural 836,09; poder público 788,58. Custo médio da energia comprada pelas
distribuidoras em 2025: 271,69 R$/MWh (gráficos 4 e 5: leilões, bilaterais, Angra, cotas,
Itaipu, Proinfa). A energia existente fica nesse custo, constante em reais, e se dilui quando
a carga cresce; transmissão, distribuição e encargos ficam constantes por MWh; a variação do
custo médio passa inteira a todas as classes. A tarifa não usa o CMO, que no EMM-BR passa de zero, com
água sobrando, a mais de R$ 600/MWh quando ela falta, por falta de valor da água. O PDE projeta CMO
médio mensal do SE/CO entre 12 e 47 R$/MWh em 2026 e 2030 (figura 3-28).

## Resultados da tarifa

Na referência, o custo médio da energia vai de 272 R$/MWh em 2025 a 308 em 2030, 363 em 2035 e
380 em 2050. Em 2035: energia existente 196, custo variável +89 (mais térmicas, com a afluência
média desde 2013, e gás mais caro), capacidade nova 78. A tarifa residencial passa de 746 a 837
R$/MWh em 2035 (+12%). Com o Brent 50% acima, a tarifa residencial de 2035 vai a 885 R$/MWh, e o
consumo de eletricidade cai 1,1% na indústria, 0,8% no comércio e 0,4% nas residências.

Na fase 5, com a expansão da ECP e os leilões de reserva, o custo médio de 2035 é 298 R$/MWh (variável +6, capacidade nova 68) e a
tarifa residencial, 771. A reserva de capacidade pesa cerca de R$ 50/MWh. A geração distribuída sai da tarifa, porque o dono a paga, e cada safra entra com a anuidade do seu ano (`rfm.md`).

## Resultados (referência e Brent 50% acima)

Na referência, o custo de suprimento do gás vai de 10,3 US$/MMBtu em 2025 a 12,9 em 2035, com
o Brent de 69 para 82 US$/bbl. Com o Brent 50% acima, em 2035: suprimento 18,9 US$/MMBtu,
industrial 29,5 (21,8 na referência), residencial 49,9 (42,2); o custo do combustível das
térmicas a gás sobe 48% em relação à referência.
