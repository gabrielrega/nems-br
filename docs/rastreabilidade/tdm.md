# Rastreabilidade do TDM-BR e dos módulos da fase 2

**Fonte do método:** código do Transportation Demand Module (TDM) no NEMS da EIA, versão
AEO2025 (`source/tran.f`, SHA-256 `2469d8fa…35b60`, e `source/tranfrt.f`, SHA-256
`1d69ee1c…29df9`, no repositório [EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit
`1bfbb2af`). A conferência com a documentação em PDF do TDM ainda não foi feita; quando for,
as diferenças entram numa seção como a do IEM.

Nenhum trecho do código nem dos dados da EIA é copiado para este repositório: só as
fórmulas e a referência de linha.

## Como o TDM funciona no NEMS e o que muda no Brasil

O TDM é o maior módulo de demanda do NEMS. Para veículos leves, ele calcula a quilometragem
(VMT) por motorista habilitado com uma equação de ajuste parcial em renda, custo por milha,
veículos por motorista e emprego (sub-rotina `TVMT`), escolhe tecnologias de veículos novos,
acompanha o estoque por idade e divide o consumo dos veículos flex entre E85 e gasolina com
um logit de preços e disponibilidade (sub-rotina `FLEXSHR`). Para carga, a atividade dos
caminhões segue a produção industrial (`tranfrt.f`).

No Brasil, a frota flex é a maior parte dos veículos leves e a escolha entre etanol hidratado
e gasolina C é diária e sensível a preço; o E85 nos EUA é marginal. Por isso o bloco flex é o
coração da fase 2. Sem séries públicas de quilometragem e de motoristas habilitados, o
TDM-BR trabalha com energia do ciclo Otto por veículo em vez de VMT. Desde a fase 5, os
veículos leves têm estoque por safra e combustível (FRT-1 a FRT-3), montado com os
emplacamentos da Anfavea desde 1957: a motorização sai da frota, e não mais da referência
do PDE 2035. O diesel B ainda segue a referência do PDE, com desvios de renda.

## Matriz

| Nº | Equação no NEMS-BR | Origem no TDM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| FRT-1 | Sobrevivência: `S(t) = 1 − exp(−exp(a + b·t))`, por categoria; `a` do inventário do MMA (2011), `b` recalibrado na frota estimada pela Anfavea | sobrevivência por idade do estoque de leves (`TSMOD`) | adaptada (nota g) | `sobrevivencia` | `test_estoque_reproduz_a_frota_da_anfavea` |
| FRT-2 | Estoque: `N(t) = Σ_v V(v) · S(t − v)`, por categoria e combustível; frota Otto efetiva = gasolina + etanol + flex + 0,5 · eletrificados | estoque por idade e tecnologia (`TSMOD`) | adaptada (nota g) | `estoque`, `Frota.rodar` | `test_estoque_reproduz_a_frota_da_anfavea`, `test_fracao_flex_do_estoque_confere_com_o_sindipecas` |
| FRT-4 | Parcelas no uso: `f = Σ_v V_flex(v)·S·q / Σ_v V_otto(v)·S·q`, e o mesmo para os carros só a etanol (`e`), com `q(t − v)` = quilometragem anual por idade | VMT por idade do estoque de leves | adaptada (nota i) | `parcelas_uso` | `test_parcelas_do_uso_pesam_mais_os_carros_novos` |
| FRT-3 | Vendas por habitante: `ln v = a + λ ln v₋₁ + c·(k·exp(β(Y−1)) − ln p₋₁)`, repartidas por categoria e combustível (eletrificados numa trajetória até o alvo) | vendas de veículos novos (`TSALES`) | adaptada (nota h) | `ModeloFrota.projetar_ano` | `test_vendas_pela_equacao_seguem_a_frota_e_saturam` |
| FRT-5 | Consumo por km da frota: `κ(t) = Σ_v V(v)·S·q·ε(v) / Σ_v V(v)·S·q`, com `ε(v)` do inventário até 2025 e `ε(v) = ε(2025)/(1+g)^(v−2025)` depois | consumo por milha por idade do estoque de leves | adaptada (nota j) | `ConsumoSafra`, `Frota._consumo` | `test_consumo_por_safra_melhora_e_a_frota_segue_devagar` |
| TDM-1 | Otto regional: `E_otto(r,t) = E_BR(ano base) · [N_otto(t)/N_otto(ano base)] · ρ(t) · w(r,t)/Σw · exp(d)`, com `w = E(r,ano base) · [pop(r,t)/pop(r,ano base)] / [pop(BR,t)/pop(BR,ano base)]` e `ρ(t) = κ(t; g)/κ(t; 1%)` | estoque e VMT por veículo (`TSMOD`, `VMTLD`) | adaptada | `Transporte.rodar` | `test_portao_fase2_vendas_por_regiao_contra_a_anp` |
| TDM-2 | Logit flex: `logit s(t) = α_r + γ·x + λ_f·logit s(t−1)`, `x = P_gC − P_hid · tep_gC/tep_hid` (R$ por litro de gasolina C equivalente) | `FLEXSHR`, `tran.f` 8652–8661 | adaptada (nota a) | `logit_flex` | `test_logit_sobe_quando_o_etanol_fica_mais_barato`, `test_resposta_brent_alto` |
| TDM-3 | Custo do mix Otto por tep: média dos preços por energia, ponderada pela participação do etanol `ω_r·e + f·s` | `COSTMI`, `tran.f` 7734–7758 | adaptada (por tep, não por milha) | `custo_otto` | `test_custo_otto_e_a_media_por_energia` |
| TDM-4 | Intensidade de uso: `d(t) = λ·d(t−1) + b_y·ln(y_t/y_base) + b_c·ln(ρ·c/c_base)`, `y` = PIB per capita | `VMTLD`, `tran.f` 7768 | adaptada (nota b) | `Transporte.rodar` | `test_resposta_tem_ordem_de_grandeza_plausivel` |
| TDM-5 | Partição Otto: `E_hid = (ω_r·e + f·s)·E_otto`; o resto é gasolina C | `TQLDV`, `tran.f` 8510–8523 | igual | `Transporte.rodar` | `test_portao_fase2_consumo_rodoviario_contra_o_ben` |
| TDM-6 | Diesel B: `d(t) = λ_d·d(t−1) + b_pib·ln(PIB/PIB_ref) + b_p·ln(P_dB/P_dB,2025)`, sobre a referência do PDE | atividade dos caminhões pela produção, `tranfrt.f` 3726–3732 | adaptada (nota c) | `Transporte.rodar` | `test_portao_fase2_consumo_rodoviario_contra_o_ben` |
| FRT-6 | Parcela dos elétricos e híbridos plug-in nas vendas (fase 5): `l_t = l_{t−1} + a + b·l_{t−1}`, `p_t = 1/(1 + exp(−l_t − 0,85·ln(gasolina_t/gasolina_2025)))` | escolha entre tecnologias por custo e disponibilidade | própria (nota l) | `caminho_plugin`, `Frota._eletrificar` | `test_eletrificados_partem_do_observado_e_seguem_o_ritmo_dos_paises` |
| FRT-7 | Eletrificados na frota Otto por tecnologia e safra (fase 5): elétrico 0; híbrido plug-in 0,38; híbrido 0,72; micro-híbrido 0,93 | consumo por tecnologia | adaptada (nota l) | `vendas_otto` | `test_eletrico_nao_conta_no_otto` |
| FRT-8 | Eletricidade dos carros (fase 5): `Σ frota · km da idade · kWh/km`, na escala do BEN de 2025 | consumo de eletricidade dos leves | adaptada (nota l) | `Frota._plugin` | `test_eletricidade_dos_carros_parte_do_ben_e_entra_na_carga` |
| TDM-8 | Diesel B na fase 5: `D = D_base · A(t) · [1 − w + w · r(t)/r(base) / (1+g)^t]`, `A` = 0,3 · agropecuária + 0,7 · serviços, `r` = parcela das rodovias na carga | toneladas-milha dos caminhões pela produção de cada setor, `tranfrt.f` 3726–3732 | adaptada (nota k) | `Transporte._ln_frete` | `test_diesel_segue_a_atividade_e_a_ferrovia` |
| TDM-9 | Resposta do diesel ao preço na fase 5: `d(t) = λ·d(t−1) + (1−λ)·ε·ln(P/P_ref)`, somado ao ln da TDM-8; `ε` = −0,3 (entrada `elasticidade_diesel`), `λ` = 0,65 | sem equivalente no TDM: os caminhões respondem ao preço pela tecnologia | nativa (nota k) | `Transporte._ln_preco_diesel` | `test_diesel_responde_ao_desvio_do_preco` |
| TDM-10 | Fase 5: parcela da região r no consumo Otto = parcela de 2025 · exp(b_r · Σ 0,9^i), com b_r a tendência dos dez anos anteriores; no lugar da repartição pela população | consumo por divisão censitária | nativa (`docs/estimacao/demandas_fase5.md`) | `Transporte.rodar` | `test_parametros_por_ano_base` |
| TDM-11 | Fase 5: diesel da região r = diesel do país · i_r / média, `i_r` = 0,3 · área plantada + 0,7 · PIB, da região sobre os do país; os dois seguem a tendência de dez anos, amortecida (no teste retroativo, os realizados) | consumo por divisão censitária | nativa (`docs/estimacao/diesel_regional.md`) | `Transporte._diesel_por_regiao` | `test_diesel_regional_nao_muda_o_total` |
| TDM-7 | Demanda de etanol: hidratado + anidro (`m · gasolina C`) + outros usos | ligação com a oferta de biocombustíveis no LFMM | nativa | `Transporte.rodar` | `test_portao_fase2_precos_e_saldo_do_ano_base` |
| PRC-1 | Gasolina C: `P = F_r + (1−m)·paridade_gA + m·P_etanol` | preços ao consumidor do LFMM | nativa, até a fase 3 | `PrecosConsumidor.rodar` | `test_portao_fase2_precos_e_saldo_do_ano_base` |
| PRC-2 | Etanol hidratado: `P_r = P_etanol + δ_r` | idem | nativa, até a fase 3 | `PrecosConsumidor.rodar` | idem |
| PRC-3 | Diesel B: `P = G_r + (1−b)·paridade_dA` | idem | nativa, até a fase 3 | `PrecosConsumidor.rodar` | idem |
| ETN-2 a ETN-4 | Fase 5: `P = P_lp · (D/S)^(1/ε)`; `S(t) = S(t−1) · (P(t−1)/P_lp)^φ`; cana ≤ limite e parcela que não sobe | oferta de etanol no LFMM | nativa (nota m) | `OfertaEtanol` | `tests/test_fase5_etanol.py` |
| ETN-1 | Mercado de etanol: `P = P_2025 · (D/S_ref)^(1/ε)`, `S_ref = D_2025 · R_etanol(t)`, `ε = 0,75` | oferta de etanol no LFMM | nativa, até a fase 3 | `preco_etanol_mercado` | `test_mercado_de_etanol_inverte_a_oferta`, `test_resposta_brent_alto` |
| BAL-1 | Comércio de gasolina A e diesel A: produção fixa em 2025; a variação da demanda muda primeiro a importação e, se ela zerar, a exportação | importações e exportações do LFMM | nativa, até a fase 3 | `BalancoDerivados.rodar` | `test_resposta_brent_alto` |

## Notas

**(a) Logit flex.** No TDM, as utilidades do E85 e da gasolina são lineares nos preços por
galão equivalente, com coeficientes próprios, constantes por região e um termo de
disponibilidade de postos; o resultado nunca fica abaixo de um piso por combustível. No
NEMS-BR o coeficiente dos dois preços é o mesmo (o logit fica na diferença de preço, que é o
que os dados identificam), as constantes são por macrorregião (calibradas em 2025) e não há
termo de disponibilidade, porque o etanol hidratado está em praticamente todos os postos.
As parcelas `f` (flex) e `e` (carros só a etanol) são do uso da frota (FRT-4). A inércia λ_f = 0,31
e γ = 0,81 (longo prazo: 1,18) são estimados juntos num painel anual das 27 UFs, de 2010 a 2025, com
constante por UF. A constante de cada região reproduz o ano base dado o ano anterior.

**(b) Demanda Otto.** A equação do TDM é para VMT por motorista, com veículos por motorista
e emprego. Aqui ela é estimada para energia Otto por veículo da frota Otto efetiva, com
renda per capita, custo por tep e uma variável para 2020 (2002–2025); a tendência linear não
é significativa e ficou de fora. A motorização entra pela frota (FRT-2). O ganho
histórico de eficiência está embutido nos coeficientes (nota j). Em 2035 a energia Otto da projeção
fica 11% acima da do PDE, porque o uso por carro cresce com a renda.

**(c) Diesel.** No TDM, as toneladas-milha de caminhão seguem a produção industrial de cada
setor (elasticidade unitária ao produto do setor). Aqui, o diesel B segue o PIB com ajuste
parcial estimado. O coeficiente do preço saiu positivo e não significativo e foi zerado:
o diesel não responde a preço nesta fase.

**(d) Unidades e bases.** O modelo calcula em volumes da ANP e converte energia com os
fatores do Anuário da ANP 2026. O consumo na base do BEN aplica as razões BEN/ANP de 2025:
gasolina A 0,997; etanol 1,088 (o BEN registra mais etanol que as vendas das
distribuidoras); diesel A 0,785 e biodiesel 0,769 (a parcela rodoviária das vendas de
diesel B).

**(e) Preços.** A paridade é o preço de importação FOB implícito do IEM-BR, convertido pelo
câmbio real de 2025; não inclui frete nem custos de internação. Os componentes fixos (`F_r`,
`G_r`, `δ_r`) absorvem tributos, margens e logística e ficam constantes em R$ de 2025. O
repasse da paridade é integral, o que é uma hipótese de longo prazo: a política de preços da
gasolina e do diesel no Brasil não acompanha a paridade no curto prazo. O etanol anidro
entra no preço da gasolina C ao preço nacional do hidratado ao consumidor, como aproximação.
A PRC-3 não soma o custo do biodiesel, o que pesa quando a mistura muda. O teste retroativo dos
preços está em `docs/retro.md` ("Preços endógenos") e `docs/estimacao/precos_consumidor.md`: de
2003 a 2016 a refinaria quase não seguiu a paridade, e de 2017 em diante seguiu a maior parte.

**(g) Estoque.** Vendas: emplacamento de automóveis e comerciais leves novos por
combustível (gasolina, etanol, flex, eletrificado, diesel), 1957–2025 (Anfavea, Anuário 2025,
tabela 2.5, e Anuário 2026, tabela 2.2.8). Ano de emplacamento = safra. Com o `a` do
inventário do MMA, o `b` que reproduz a frota estimada pela Anfavea (Anuário 2026, tabela
1.11) é −0,114 para automóveis (vida mediana de 19 anos) e −0,131 para comerciais leves; o
inventário usa −0,137 e −0,141 (vida mais curta), e a Quarta Comunicação Nacional, −0,096
para automóveis. A fração flex do estoque confere com os pontos do Sindipeças de 2012 e 2016
(0,518 e 0,662, contra 0,517 e 0,664) e fica 4 pontos acima em 2022. Os eletrificados contam
pela metade na frota Otto (hipótese: elétricos não consomem combustível, híbridos consomem
menos); os comerciais leves a diesel ficam fora do Otto e dentro do diesel B.

**(h) Vendas.** O TDM projeta vendas de veículos leves por população, renda e preços. Aqui a
equação tem ajuste parcial e um termo de posse desejada de Gompertz (Dargay e Gately) que
satura com a renda; a constante da curva fica no intercepto. Estimada por mínimos quadrados
não lineares (2003–2025); simulada sem dados novos de 2011 a 2025, erra as vendas em 9% na
média e reproduz a frota de 2025 com 0,5% de diferença. Com ln Y no lugar do termo de
Gompertz, a elasticidade-renda de longo prazo das vendas sai 5,4 e a frota passa de 170
milhões em 2050. A participação dos eletrificados nas vendas vai em linha reta até um alvo
(entrada `eletrificados_alvo`), calibrado para a frota eletrificada chegar à participação do
PDE 2035 (8,0%). Na fase 5 esse alvo sai: ver a nota l.

**(i) Parcelas no uso.** `q` é a intensidade de uso de referência de automóveis e comerciais leves
do ciclo Otto: 10.000 km no ano da venda, 19.400 km no primeiro ano, 600 km a menos por ano de
idade, até 2.000 km (Inventário Nacional de Emissões por Veículos Automotores Rodoviários, MMA,
2013, tabela 34; a edição de 2025, tabela B.1, traz os mesmos valores). ω_r reparte os carros só a
etanol: a parcela do hidratado na energia Otto da região em 2001–2002, antes dos flex, sobre a
nacional da FRT-4 nesses anos (Norte 0,3, Nordeste 0,4, Centro-Oeste 0,9). A parcela da FRT-4 fica
acima da observada naqueles anos (15% e 14%, contra 10% e 11%), e ω_r corrige também o nível. O
total do Otto (TDM-1) continua na frota sem a quilometragem: com ela, o erro em origem móvel sobe
de 4,3% para 6,1% e o efeito do custo sai positivo.

**(j) Eficiência por safra.** `ε` é a energia por km de cada safra, dos km por litro do Inventário de
emissões veiculares ([IEMA, MMA e CCAC, 2025](https://energiaeambiente.org.br/wp-content/uploads/2026/03/2025_inventariorodoviarioIEMAMMACCAC.pdf),
tabela 22, dados da CETESB). Os eletrificados usam o consumo dos flex da mesma safra e contam pela metade, como na
FRT-2. O consumo por km da frota caiu 1,0% ao ano de 2010 a 2025, mas a energia por carro não caiu. Na equação do uso, o coeficiente
livre do consumo por km é 0,03 (erro-padrão 0,14), e impor 1 piora o erro por origem móvel de 3,2% para 5,2%
(`docs/estimacao/eficiencia_frota.md`). Por isso **a eficiência não entra na referência**: com o ganho de 1% ao ano que a
[EPE](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-331/topico-827/NT-EPE-DPG-SDB-2026-01_Demanda%20de%20energia%20VL_2026-2035.pdf)
supõe, a frota segue no ritmo do passado, que os coeficientes já carregam. Só o desvio desse ritmo muda a demanda: a entrada
`ganho_eficiencia` (% ao ano nos carros novos) altera ρ, com efeito rebote pelo custo por km. O repasse de ρ à energia
é hipótese, porque o passado não o identifica. Isso pode ser limite dos dados: o consumo é de laboratório, e o uso por idade é uma curva fixa.

**(l) Carros eletrificados na fase 5.** O NEMS escolhe entre tecnologias pelo custo e pelos atributos de cada modelo; não há essa base para o Brasil. Aqui o ritmo é o de 32
países que já passaram de 3% das vendas (IEA, 2012–2025, sem o Brasil), e o ponto de partida é o observado: 7,1% de elétricos e híbridos plug-in em 2025 e 14,6% em 2026, até
novembro (ABVE e Fenabrave). O PDE não entra. O alvo antigo, tirado dele, era 15% de eletrificados em 2035; em 2026 já são 21%. A referência dá 40% de plug-in em 2030 e
68% em 2035.

**A incerteza é grande.** Em origem móvel, o caminho erra 5 pontos a um ano e de 15 a 21 de três a cinco, sem ganhar de uma reta até quatro anos e com viés para cima
(`docs/estimacao/eletrificados.md`). Muitos países da amostra têm metas de emissão ou subsídio, que o Brasil não tem na mesma medida, e o imposto de importação sobre os elétricos vem sendo recomposto. Daí a
entrada `eletrificados`: `lento` (primeiro quartil dos países: 45% em 2035), `rapido` (terceiro: 77%) e `parado` (15%). O custo entra de dois modos: a queda do preço dos carros está dentro do ritmo dos
países, e a gasolina o desvia com a elasticidade de 0,85 estimada para [quatro países nórdicos](https://orbit.dtu.dk/en/publications/electric-vehicle-adoption-and-energy-prices-empirical-evidence-fr-2/).
A divisão entre elétrico (54%) e híbrido plug-in fica a de 2026, e os híbridos sem recarga mantêm a parcela do resto das vendas.

Pesos da FRT-7: o híbrido plug-in roda 47% dos km no motor elétrico ([ICCT, 2022](https://theicct.org/publication/real-world-phev-use-jun22/)); os de híbrido e micro-híbrido são hipótese. Consumo
de 0,17 kWh/km no elétrico e 0,22 no plug-in, também hipótese, com os km do inventário do MMA. A conta dá 70 mil tep em 2025, contra 64 no BEN, e acompanha o BEN desde 2022.

**(k) Diesel dos caminhões.** Na fase 5 a TDM-8 substitui a TDM-6 e a trajetória do PDE. Elasticidade 1 à atividade, como no NEMS (a estimada é 1,03, com
erro-padrão 0,16). Não há série pública longa de toneladas-quilômetro por produto, então os pesos saem de uma grade testada por origem móvel
(`docs/estimacao/diesel_caminhoes.md`). **A indústria não ajuda:** qualquer peso para a transformação piora a previsão. Agropecuária (30%) com serviços e comércio
(70%) erra 4,0%, contra 6,2% do PIB e 8,5% da TDM-6. Mas esses pesos conhecem os anos que preveem; escolhidos só com o passado, empatam com o PIB (3,7% contra
3,6%). O ganho seguro é sobre a TDM-6. O que os setores acrescentam é a resposta à composição do PIB. A parcela das rodovias
fica constante: a produção das ferrovias (ANTT) cresceu de 2006 a 2025 quase no ritmo da atividade, e manter a última parcela erra metade do que erra a tendência (0,9 ponto contra
1,8). A do PDE, que cai de 69,9% para 66,7% até 2035, virou cenário (`ferrovia: pde`). Novas ferrovias entrariam por aí, mas nenhuma obra é modelada. A parcela vale para os
caminhões, 78% do diesel rodoviário em 2024 (inventário de emissões veiculares do MMA). A entrada `ganho_caminhoes` põe eficiência além do ritmo histórico, que no
agregado é nulo: o diesel por unidade de PIB subiu 16% desde 2010. Com 1% ao ano, o diesel rodoviário de 2035 fica 7% menor. Caminhões a gás e elétricos (1,7% da energia de carga em
2035, no PDE) ficam de fora. 

**O preço (TDM-9).** Na fase 2 o coeficiente do preço saiu nulo porque a equação era em nível, e o preço real subiu 30% de 2010 a 2025 sem que o diesel por unidade de atividade caísse. Em variações anuais, a resposta é
de −0,2 na amostra toda e de −0,4 a −0,6 sem a pandemia; as séries publicadas dão de −0,3 a −0,6. Como o nível não confirma a resposta (o erro por origem móvel sobe de 4,0% para 5,7%), ela age só no **desvio** do preço em relação à
rodada de referência, como nas outras demandas da fase 5. A referência não muda. O valor de −0,3 é um julgamento entre as duas fontes, e não uma estimativa. Os estudos por estado e município, até −1,36, medem também o caminhão que abastece no vizinho
mais barato. Detalhes em `docs/estimacao/diesel_caminhoes.md`.

**(f) Elasticidade da oferta de etanol.** 0,75, de Costa, Burnquist, Valdes e Souza (2015),
*Economia Aplicada* 19(4), estimada para o preço ao produtor; aqui aplicada ao preço ao
consumidor. Para mudá-la, edite a constante no script e gere de novo os parâmetros.

**(m) Etanol na fase 5** (`scripts/calibrar_etanol.py`, `docs/estimacao/etanol.md`). Até a fase 4, a oferta da ETN-1 cresce como a demanda do
PDE. Na fase 5, isso punha oferta crescente contra uma demanda que os carros elétricos encolhem, e o etanol caía a R$ 1,94 por litro em 2050.
Agora a oferta segue o preço: o de longo prazo é a média real de 2001 a 2025, R$ 4,08, e a oferta cresce 0,48% para cada 1% acima dele. A
de 2026 vem da produção medida pela ANP. A cana fica no máximo na média de cinco anos, 28 bilhões de litros, e o milho cobre o resto.

| | 2026 | 2030 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|---:|
| preço do hidratado, R$ de 2025/l | 4,21 | 4,15 | 4,02 | 3,70 | 3,51 |
| preço, com a oferta do PDE | 4,33 | 4,07 | 3,87 | 3,21 | 1,94 |
| demanda de etanol, bilhões de l | 39,0 | 41,1 | 40,4 | 34,0 | 21,2 |
| demanda, com a oferta do PDE | 37,8 | 42,0 | 43,6 | 40,8 | 32,6 |
| etanol de milho, bilhões de l | 13,7 | 16,0 | 15,9 | 13,5 | 8,8 |

Com a demanda em queda, a cana de 2050 fica pouco acima da metade da de hoje. O modelo não a leva para açúcar, exportação ou combustível de aviação, e o
bagaço para eletricidade (`ecp.md`) não vê essa queda.

## Estimação

Os coeficientes, erros-padrão e amostras estão em `docs/estimacao/tdm_br.md` (gerado por
`scripts/calibrar_fase2.py`).
