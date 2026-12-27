# Rastreabilidade do LFMM-BR (refino e abastecimento)

**Fonte do método:** Liquid Fuels Market Module (LFMM) do NEMS, versão AEO2025, escrito em
GAMS (`models/lfmm/source/lfmodel.gms`, SHA-256 `c20fab3e…6772c`, no repositório
[EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit `1bfbb2af`). A conferência com a
documentação em PDF do LFMM ainda não foi feita.

Nenhum trecho do código nem dos dados da EIA é copiado para este repositório: só as fórmulas
e a referência de linha.

## Como o LFMM funciona no NEMS e o que o LFMM-BR faz nesta etapa

O LFMM é um problema linear grande: refinarias agregadas por região e tipo, cada uma com
dezenas de unidades de processo com modos de operação, correntes intermediárias, receitas de
mistura com especificações de qualidade, transporte entre regiões, curvas de oferta de
petróleo e derivados importados, biocombustíveis, mandatos (RFS, LCFS) e expansão de
capacidade. Ele minimiza o custo de atender a demanda dos módulos de consumo e devolve preços
(os duais dos balanços).

O LFMM-BR desta etapa mantém a estrutura (custo mínimo, capacidade, balanço de petróleo,
balanço de cada produto, importação e exportação aos preços do módulo internacional, valor
marginal pelo dual), mas troca as unidades de processo por **rendimentos fixos por refinaria**,
medidos no ano base com os dados da ANP. Na fase 5, três regras mudam esse perfil: a nafta que passa para a
gasolina (REF-11), o QAV que segue a demanda (REF-12) e as unidades de conversão novas (REF-13).

## Matriz

| Nº | Equação no LFMM-BR | Origem no LFMM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| REF-0 | Objetivo: custo do petróleo nacional (ao preço de exportação do IEM-BR) e importado, das outras cargas (ao preço do importado), das importações de derivados, menos a receita das exportações | `OBJ`, linha 272 | adaptada (nota a) | `resolver_refino` | `test_lp_*` |
| REF-1 | Capacidade: carga ≤ capacidade × utilização máxima | `CapacityBalance`, linha 704 | adaptada (uma unidade por refinaria) | idem | `test_lp_importa_o_que_falta_e_valoriza_pela_importacao` |
| REF-2 | Petróleo na carga: `n_k + i_k = φ_k·z_k` | `CrudeBalance`, linha 420 | adaptada | idem | `test_portao_refino_carga_e_comercio_contra_a_anp` |
| REF-3 | Fração máxima de petróleo nacional na carga (PDE 2035) | sem equivalente direto (no LFMM, a escolha do petróleo é por qualidade e custo) | nativa (nota b) | idem | idem |
| REF-4 | Petróleo nacional ≤ produção nacional | `ExportDomCrudeOnly`, linha 524 | adaptada | idem | idem |
| REF-5 | Balanço de cada derivado: produção + outros produtores + importação − exportação = demanda; o dual é o valor marginal | `StreamBalance` (692), `RecipeEndBal` (885), `RecipeDemands` (890) | adaptada (rendimentos fixos) | idem | `test_lp_exporta_o_excedente_e_valoriza_pela_exportacao` |
| REF-6 | Exportação mínima igual à do ano base (comércio cruzado) | curvas de importação e exportação, `ProdImpSupCurve` (543) e `ProdExpSupCurve` (553) | adaptada (nota c) | idem | `test_portao_refino_saldo_externo_do_ano_base` |
| REF-7 | Demanda: gasolina A e diesel A do transporte (mais um resíduo fixo do ano base); demais derivados pelo consumo aparente de 2025 × índice de demanda do PDE 2035 | demandas dos módulos de consumo | adaptada; espelho até a fase 4 | `Refino._demanda` | `test_fase3_converge_e_a_capacidade_nova_entra` |
| REF-9 | GLP das plantas de gás acompanha o gás absorvido nas UPGNs (do NGMM-BR) | produção de LGN no processamento | adaptada | `Refino._outros` | `test_portao_gas_ano_base`, `test_mais_gas_nacional_reduz_o_gnl` |
| REF-10 | Fase 5: índice dos demais derivados = nível · (PIB(t) / PIB(2025))^ε, com ε de 0 ou 1 por produto | demandas dos módulos de consumo | nativa (nota g) | `demanda.modulos.Consolidacao` | `test_fase_5_nao_le_o_pde_no_refino` |
| REF-11 | Fase 5: parcela da nafta na soma de nafta e gasolina A = a do ano base + b · [x(t) − x(base)], com x = demanda de gasolina A / soma; entre 5% e 35%, e sem fazer nafta além do consumo do país | receitas de mistura e unidades de reforma catalítica | nativa (`docs/estimacao/troca_gasolina.md`) | `trocar_nafta` | `test_mais_demanda_passa_nafta_para_a_gasolina` |
| REF-12 | Fase 5: QAV por m³ de carga = o do ano base + variação da demanda de QAV por m³ de carga; 58% do volume sai do diesel e o resto, da nafta | cortes da destilação e receitas do QAV | nativa (nota h) | `trocar_qav` | `test_qav_acompanha_a_demanda_e_conserva_o_volume` |
| REF-13 | Fase 5: `w_kj ≤ volume da unidade × utilização` e `Σ_j w_kj ≤ y_kp · z_k`: óleo combustível que vira diesel ou QAV nas unidades novas, se compensar | unidades de processo e seus modos de operação | adaptada (nota i) | `resolver_refino` | `test_unidade_nova_so_roda_quando_compensa` |
| REF-8 | Comércio de petróleo: exportação = produção − petróleo nacional refinado − resíduo; importação = petróleo importado refinado + resíduo (resíduos do ano base: estoques, perdas, formuladoras) | `CrudeSupCurveForeign`, linha 431 | adaptada | `Refino.rodar` | `test_portao_refino_carga_e_comercio_contra_a_anp` |

## Notas

**(a) Custos.** O LFMM tem custos operacionais por unidade e por modo. Aqui não há custo
operacional (não há dado público por refinaria); com as margens do ano base, todas as
refinarias rodam no máximo, como no Brasil de hoje. Uma refinaria só para se o valor dos
derivados ficar abaixo do custo do petróleo (teste `test_lp_nao_refina_com_margem_negativa`).
O preço de exportação entra no objetivo limitado ao de importação, porque em 2025 alguns
derivados saíram mais caros do que entraram (gasolina A, QAV, asfalto, lubrificantes), por
diferença de especificação e destino; sem o limite, o problema compraria para revender.

**(b) Petróleo nacional.** O petróleo nacional é mais barato que o importado nos preços do
IEM-BR, então o modelo usa o máximo permitido. O máximo segue o PDE 2035 (figura 11 do caderno
de abastecimento: de 0,90 no ano base para 0,96 em 2035). No LFMM, a mistura de petróleos é
decidida por qualidade (API, enxofre) e pelas unidades disponíveis.

**(c) Comércio cruzado.** O Brasil importa e exporta o mesmo derivado no mesmo ano (por
região, especificação e contrato). Um problema linear com um só nó nunca faria isso; o piso de
exportação no nível de 2025 preserva esse comércio e faz o ano base fechar com a ANP.

**(d) Formuladoras.** Quatro unidades produzem bem mais do que processam (soma dos rendimentos
acima de 1,25 em 2025: Ream, Refit, Dax Oil e Riograndense): estão formulando a partir de
componentes comprados. A produção delas fica fixa no nível de 2025, como a das centrais
petroquímicas, dos outros produtores e o GLP das plantas de gás natural (pelo BEN em 2025; depois, acompanha o
gás absorvido nas UPGNs).

**(e) Capacidade e utilização.** Capacidades do PDE 2035 (tabela 1 do caderno de
abastecimento), com as ampliações da carteira em `config/refino_expansoes.yaml` (RNEST Trem 2
e destilação em seis refinarias, no último ano de cada janela). A utilização máxima parte da
observada em 2025 em cada refinaria e converge para o fator nacional do PDE (0,88) até 2028.

**(f) Unidades.** Carga em mil b/d, produtos em mil m³/ano, comércio em mil b/d. A produção na
base do BEN usa os fatores de conversão da tabela da ANP (fonte: BEN).

**(g) Fase 5, sem o PDE** (`scripts/calibrar_refino_fase5.py`, `docs/estimacao/refino.md`). A capacidade é a da ANP, mais as autorizações de
2026 e o plano de negócios 2027-2031 da Petrobras; a obra só vale no ano seguinte ao do plano, e as sem data, em 2032. A utilização de 2026
é a observada até outubro; depois, cada refinaria fica na média de três anos, que no teste desde 2010 empata com as outras janelas (12% de
erro na carga). O petróleo nacional fica nos 91,2% da carga de 2026, em vez de subir a 96%. QAV, coque, asfalto, lubrificantes, solventes e
parafinas seguem o PIB a partir da média de três anos; nafta fica na média, e óleo combustível, em 2025.

| | 2026 | 2030 | 2035 | 2050 |
|---|---:|---:|---:|---:|
| carga, mil b/d | 2077 | 2142 | 2253 | 2253 |
| carga, com as premissas do PDE | 1940 | 2174 | 2174 | 2174 |
| importação de diesel A, mil b/d | 242 | 243 | 279 | 404 |
| importação de diesel A, sem as unidades novas | 242 | 267 | 303 | 428 |
| importação de QAV, mil b/d | 25 | 12 | 11 | 11 |
| importação de QAV, sem as unidades novas | 25 | 29 | 28 | 28 |
| exportação de óleo combustível, mil b/d | 281 | 269 | 269 | 269 |
| exportação de óleo combustível, sem as unidades novas | 281 | 291 | 304 | 304 |
| importação de petróleo, mil b/d | 231 | 236 | 246 | 246 |

O modelo não decide obra: depois de 2032 a capacidade fica parada, e o diesel que falta vem de fora.

**(h) QAV.** No teste por origem móvel (`docs/estimacao/modos_refino.md`), a regra leva o erro do QAV de 1,06 para 0,69 ponto da carga e
quase não mexe no do diesel. No teste desde 2010 ela perde um pouco (o erro do QAV vai de 20% a 22%, com a carga certa); no de 2012, ganha
(de 14% a 11%). Deixar o problema linear escolher o perfil pelo preço, dentro da faixa que cada refinaria já praticou, piorou tudo: o diesel
passou de 1,1 para até 6,1 pontos de erro. Por isso os modos por preço ficam só no teste.

**(i) Unidades novas.** Os volumes são os do plano de negócios 2027-2031 da Petrobras, desde o ano seguinte ao da partida: o Boaventura troca
40 mil b/d de óleo combustível da Reduc por 20 de diesel e 20 de QAV, e o Trem 2 da Rnest faz 8 a mais de diesel do que o perfil de 2025 daria.
Os outros 56 mil b/d de diesel do Boaventura são melhoria de qualidade, e não volume. Tirar tudo do óleo combustível é hipótese, baseada na
frase do plano sobre a sobra de produtos escuros. A entrada `unidades_refino: nenhuma` tira as duas.

- **O diesel das ampliações pode estar alto.** Nas ampliações da Replan, Reduc, RPBC e Refap, o plano lista perto de 20 mil b/d de diesel S-10
  para 86 de destilação; com o perfil médio, o modelo dá cerca de 35. O plano pode estar contando só o S-10, então o perfil médio ficou.
- **A sobra de gasolina.** Com a demanda em queda, o modelo exporta 158 mil b/d em 2050. Na prática as refinarias tentariam fazer menos
  gasolina e mais diesel, mas não há período de queda na história para medir quanto conseguem.

## Comparação com o PDE 2035

A tabela está em `docs/comparacao/pde2035_refino.md` (gerada por
`scripts/comparar_pde_fase3.py`). A demanda de diesel A e a produção de diesel A ficam a menos
de 5% do PDE. As diferenças maiores vêm de dois pontos:

1. **Rendimentos fixos.** O PDE muda o perfil das refinarias: mais nafta (nova unidade de HDS
   de nafta na Replan e o Complexo Boaventura), mais QAV e diesel (HCC do Boaventura), menos
   óleo combustível (figura 15 do caderno: 14,4% em 2025 para 12,6% em 2035). Com rendimentos
   do ano base, o NEMS-BR produz menos nafta e QAV e mais óleo combustível.
2. **Gasolina A.** O PDE ajusta a produção de gasolina A para zerar o saldo a partir de 2029;
   o NEMS-BR mantém a produção pelos rendimentos e exporta o excedente. A demanda de gasolina A
   fica uns 5% acima da do PDE porque a escolha da frota flex responde aos preços do cenário
   de Brent.
3. **GLP.** Com o balanço de gás (etapa 3), o GLP das plantas de gás acompanha o gás
   absorvido nas UPGNs, e a produção de GLP fica a menos de 4% do PDE. Até dezembro de 2026 esse
   GLP entrava na produção informada, mas não no balanço do problema linear (REF-5), e o modelo
   importava o que já tinha: em 2030 sumiam 5,2 milhões de m³, 36% da demanda. Com a correção, a
   importação de GLP em 2030 passa de 50 mil b/d para zero e surge uma exportação de 39 mil b/d. O
   PDE também prevê excedente a partir de 2029. Teste: `test_mais_gas_nacional_reduz_o_gnl`.
4. **Produção de petróleo e gás.** O E&P está na escala da ANP de 2025: o petróleo fica cerca de
   2% abaixo do PDE (que inclui LGN) e o gás líquido cerca de 8% abaixo (o PDE mede a produção
   líquida em base própria; o modelo usa o gás disponível da ANP).

## Teste retroativo

O LFMM-BR calibrado em 2015, 2012 e 2010 e rodado até 2025 está em `docs/retro.md` ("Refino") e em
`docs/comparacao/retro2015_refino.md`, `retro2012_refino.md` e `retro2010_refino.md`. Dois resultados pesam sobre a
projeção: a utilização fixa (nota e) erra mais a carga total do que o passeio aleatório, e os
rendimentos fixos erravam a divisão entre nafta e gasolina (corrigida pela REF-11). O teste usa uma marca que a projeção não
usa, `sempre_opera`: a Potiguar tinha, até 2013, só parte da produção registrada na ANP, e sem a
marca a margem calculada fecharia a refinaria.
