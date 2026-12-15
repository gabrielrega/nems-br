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
coração da fase 2. Sem séries públicas de quilometragem, de motoristas habilitados e de
estoque por idade, o TDM-BR trabalha com energia do ciclo Otto em vez de VMT, e com
trajetórias de referência do PDE 2035 (que já embutem frota, eficiência e motorização) em
vez do modelo de estoque. As elasticidades, estimadas com dados públicos, valem para os
desvios em relação a essa referência. O modelo de estoque e tecnologias fica para depois da
fase 5.

## Matriz

| Nº | Equação no NEMS-BR | Origem no TDM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| TDM-1 | Referência regional: `E_ref(r,t) = E_BR(2025) · R_otto(t) · w(r,t)/Σw`, com `w = E(r,2025) · [pop(r,t)/pop(r,2025)] / [pop(BR,t)/pop(BR,2025)]` | estoque, vendas e eficiência (`TSMOD`, `TMPGSTK`) | substituída pela trajetória do PDE 2035 | `Transporte.rodar` | `test_portao_fase2_vendas_por_regiao_contra_a_anp` |
| TDM-2 | Logit flex: `s = 1/(1+exp(−(α_r + γ·x)))`, `x = P_gC − P_hid · tep_gC/tep_hid` (R$ por litro de gasolina C equivalente) | `FLEXSHR`, `tran.f` 8652–8661 | adaptada (nota a) | `logit_flex` | `test_logit_sobe_quando_o_etanol_fica_mais_barato`, `test_resposta_brent_alto` |
| TDM-3 | Custo do mix Otto por tep: média dos preços por energia, ponderada pela participação do etanol `f·s` | `COSTMI`, `tran.f` 7734–7758 | adaptada (por tep, não por milha) | `custo_otto` | `test_custo_otto_e_a_media_por_energia` |
| TDM-4 | Desvio Otto: `d(t) = λ·d(t−1) + b_y·ln(PIB/PIB_ref) + b_c·ln(c/c_2025)`; `E_otto = E_ref·exp(d)` | `VMTLD`, `tran.f` 7768 | adaptada (nota b) | `Transporte.rodar` | `test_resposta_tem_ordem_de_grandeza_plausivel` |
| TDM-5 | Partição Otto: `E_hid = f·s·E_otto`; o resto é gasolina C | `TQLDV`, `tran.f` 8510–8523 | igual | `Transporte.rodar` | `test_portao_fase2_consumo_rodoviario_contra_o_ben` |
| TDM-6 | Diesel B: `d(t) = λ_d·d(t−1) + b_pib·ln(PIB/PIB_ref) + b_p·ln(P_dB/P_dB,2025)`, sobre a referência do PDE | atividade dos caminhões pela produção, `tranfrt.f` 3726–3732 | adaptada (nota c) | `Transporte.rodar` | `test_portao_fase2_consumo_rodoviario_contra_o_ben` |
| TDM-7 | Demanda de etanol: hidratado + anidro (`m · gasolina C`) + outros usos | ligação com a oferta de biocombustíveis no LFMM | nativa | `Transporte.rodar` | `test_portao_fase2_precos_e_saldo_do_ano_base` |
| PRC-1 | Gasolina C: `P = F_r + (1−m)·paridade_gA + m·P_etanol` | preços ao consumidor do LFMM | nativa, até a fase 3 | `PrecosConsumidor.rodar` | `test_portao_fase2_precos_e_saldo_do_ano_base` |
| PRC-2 | Etanol hidratado: `P_r = P_etanol + δ_r` | idem | nativa, até a fase 3 | `PrecosConsumidor.rodar` | idem |
| PRC-3 | Diesel B: `P = G_r + (1−b)·paridade_dA` | idem | nativa, até a fase 3 | `PrecosConsumidor.rodar` | idem |
| ETN-1 | Mercado de etanol: `P = P_2025 · (D/S_ref)^(1/ε)`, `S_ref = D_2025 · R_etanol(t)`, `ε = 0,75` | oferta de etanol no LFMM | nativa, até a fase 3 | `preco_etanol_mercado` | `test_mercado_de_etanol_inverte_a_oferta`, `test_resposta_brent_alto` |
| BAL-1 | Comércio de gasolina A e diesel A: produção fixa em 2025; a variação da demanda muda primeiro a importação e, se ela zerar, a exportação | importações e exportações do LFMM | nativa, até a fase 3 | `BalancoDerivados.rodar` | `test_resposta_brent_alto` |

## Notas

**(a) Logit flex.** No TDM, as utilidades do E85 e da gasolina são lineares nos preços por
galão equivalente, com coeficientes próprios, constantes por região e um termo de
disponibilidade de postos; o resultado nunca fica abaixo de um piso por combustível. No
NEMS-BR o coeficiente dos dois preços é o mesmo (o logit fica na diferença de preço, que é o
que os dados identificam), as constantes são por macrorregião (calibradas em 2025) e não há
termo de disponibilidade, porque o etanol hidratado está em praticamente todos os postos.
A fração flex `f` da frota Otto vem do PDE 2035.

**(b) Demanda Otto.** A equação do TDM é para VMT por motorista, com veículos por motorista
e emprego. Aqui ela é estimada para energia Otto per capita, com renda per capita, custo
por tep, uma variável para 2020 e tendência linear (2002–2025). A tendência e a constante
não entram na projeção: a trajetória de referência é a do PDE 2035, e o modelo aplica só os
coeficientes de curto prazo e o de ajuste parcial aos desvios de renda e custo. Assim, com
as premissas do PDE e o custo de 2025, o modelo devolve a energia Otto do PDE.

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

**(f) Elasticidade da oferta de etanol.** 0,75, de Costa, Burnquist, Valdes e Souza (2015),
*Economia Aplicada* 19(4), estimada para o preço ao produtor; aqui aplicada ao preço ao
consumidor. Para mudá-la, edite a constante no script e gere de novo os parâmetros.

## Estimação

Os coeficientes, erros-padrão e amostras estão em `docs/estimacao/tdm_br.md` (gerado por
`scripts/calibrar_fase2.py`).
