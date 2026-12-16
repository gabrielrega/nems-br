# Teste retroativo (fase 5)

O teste retroativo pergunta: se o modelo tivesse sido calibrado em 2010 e alimentado com o que
de fato aconteceu depois (PIB, população, preços, mistura, frota), quanto ele erraria o consumo
de 2011 a 2025? Os números estão em `docs/comparacao/retro2010.md`; aqui ficam o desenho e a
leitura.

```bash
python scripts/calibrar_retro.py     # calibração em 2010 e espelho dos motores realizados
python scripts/comparar_retro.py     # roda as duas variantes e grava a comparação
nems rodar config/rodadas/retro2010.yaml --entrada tendencia=pre_amostra
```

## Desenho

**Camadas.** O teste cresce como o modelo: primeiro a demanda condicionada aos preços
realizados (etapa 5.1, esta), depois os preços endógenos (IEM-BR, preços ao consumidor e
mercado de etanol) e por fim a oferta (refino, E&P, gás e despacho) com as capacidades
realizadas.

**Recalibração.** As equações e as elasticidades são as da projeção. O que muda é o ano base:
os níveis do BEN, das vendas e dos preços da ANP em 2010, e as constantes do logit flex por
macrorregião. A rodada troca a calibração de cada módulo pela da pasta
`dados/parametros/retro/` (parâmetro `parametros` na lista de módulos da rodada; o núcleo
registra a troca e o hash dos arquivos no manifesto), sem duplicar contratos.

**Motores realizados** (`contratos/retro/motores.yaml`, gerado por `calibrar_retro.py`):

| motor | fonte |
|---|---|
| PIB e valor adicionado em volume | IBGE (tabela 1620) |
| população | IBGE até 2009 e PDE 2035 (base IBGE) desde 2010; regiões pelo Censo 2010 e pelo PDE |
| habitantes por domicílio | Censos 2010 e 2022, PDE em 2025 |
| preços de gasolina C, etanol e diesel B por macrorregião | ANP, ponderados pelas vendas de cada UF |
| preços de GLP e GNV | ANP, ponderados pelos postos pesquisados |
| teor de anidro | portarias do MAPA e Resolução CNPE nº 9/2025 |
| teor de biodiesel | implícito no consumo rodoviário do BEN |
| fração flex da frota do ciclo Otto | Sindipeças, série aproximada (`dados/base/retro/historico_motores.yaml`) |
| carga das refinarias e produção de petróleo | ANP |

Tudo em R$ de 2025 (IPCA). Na projeção, o PIB de referência do transporte é o do PDE; aqui é o
do ano base, para que o desvio de renda do TDM-BR seja o crescimento realizado.

**Variantes de tendência.** Na projeção, a tendência autônoma τ das demandas e as trajetórias
de referência do transporte vêm do PDE 2035. Não há PDE para 2010–2025, então:

- `nenhuma`: τ = 0 e referências = 1. Mede quanto os motores e as elasticidades explicam
  sozinhos.
- `pre_amostra`: τ e referências seguem a inclinação de 2001–2010 do que sobra do consumo
  depois de tirar a atividade com a elasticidade do modelo. É a regra mais simples que não
  olha o futuro.

**Portão do plano:** agregados nacionais até 3% de erro médio; setores e regiões até 10%.

## Resultado da etapa 5.1

O portão não foi cumprido em nenhuma das variantes. O modelo reproduz 2010 exatamente e as
rodadas convergem, mas os erros de 2011–2025 são grandes em vários blocos:

- **Sem tendência**, o consumo coberto fica 5,6% abaixo do BEN em 2025 (MAPE de 4,5%).
- **Com a tendência pré-amostra**, o total fica a 1,1% em 2025 (MAPE de 2,9%), mas por
  compensação: o rodoviário erra 25% para baixo e o setor energético, 62% para cima.

Os números desta seção já incluem a reestimação da escolha dos flex (abaixo).

O teste mostra onde está o problema. Por ordem de peso:

1. **Rodoviário: escolha dos flex e motorização.** Na primeira rodada, em 2025, a gasolina A
   saiu 42% abaixo do BEN e o etanol hidratado 48% acima, em volume. São dois erros juntos:
   - A energia do ciclo Otto cresceu 50% de 2010 a 2025, com o PIB crescendo 22%. Só com a
     renda (elasticidade de longo prazo de 1,34, com defasagem) e o custo, o Otto do modelo
     cresce 21% e fica 20% abaixo do realizado em 2025. O resto estava na tendência da equação
     estimada (motorização), que na projeção foi trocada pela referência do PDE.
   - Com a frota do Sindipeças, a participação do etanol entre os flex caiu de 0,62 em 2010
     para 0,27–0,37 em 2012–2017, quando o etanol deixou de compensar. O modelo fica entre
     0,53 e 0,61: o coeficiente do logit (0,51 por R$/l), estimado em 2020–2025 com a frota do
     PDE, responde pouco ao preço relativo daquela época. Ou a frota do Sindipeças e a do PDE
     medem coisas diferentes; a projeção usa a do PDE, o retroativo a do Sindipeças.
2. **Indústria: atividade errada.** O consumo industrial cresceu 10%, mas o índice que move a
   indústria (valor adicionado da transformação, com a extrativa) caiu 9%. Cresceram
   setores intensivos em energia (celulose, mineração, alimentos) e encolheram outros. Sem
   tendência, o modelo fica 18% abaixo em 2025. O IDM usa a produção física de cada
   segmento; o BEN tem 11 segmentos industriais.
3. **Setor energético: elasticidade 1 com a oferta.** O diesel do E&P caiu dois terços (troca
   por gás nas plataformas) enquanto a produção de petróleo cresceu 83%. O bagaço consumido no
   setor energético ficou estável com mais etanol. Os derivados consumidos no refino caíram um
   quarto, com a carga 12% maior. O modelo erra 59% para cima em 2025.
4. **Edifícios.** Sem tendência, a eletricidade residencial e a comercial ficam uns 20% abaixo
   em 2025: o PIB por habitante cresceu só 12% e a posse de equipamentos subiu mais que isso.
   A lenha residencial, que caiu, sai 60% acima porque a saída da lenha está toda na
   tendência. A tendência pré-amostra corrige o residencial (MAPE de 3,5%), mas exagera onde
   a década de 2000 foi atípica: em 2025 o GNV sai 500% acima do realizado e o gás não
   energético, 446% acima (este já erra 357% sem tendência, com o fechamento de fábricas de
   fertilizantes).

**Preços que faltam.** As tarifas de eletricidade, o gás canalizado e o óleo combustível
ficaram sem série realizada; nessas, o efeito de preço é zero. Incluir as tarifas não fecharia
a diferença da eletricidade: as tarifas subiram (o reajuste extraordinário de 2015, por
exemplo), o que reduziria um consumo que o modelo já subestima. A série de tarifas por classe
está nos dados abertos da ANEEL (dadosabertos.aneel.gov.br), que este ambiente não alcança.

## Reestimação da escolha dos flex

O logit da escolha dos flex (análogo ao FLEXSHR) foi reestimado no painel mensal das 27 UFs de
2010 a 2025, com constante por UF e por mês, e a fração flex passou a ser uma série única: a
do Sindipeças até 2025 e, depois, esse nível na proporção da frota do PDE 2035. O teor de anidro
entra mês a mês pelas portarias (`VIGENCIA_ANIDRO` em `src/nemsbr/tdm/constantes.py`).

| amostra | coeficiente (por R$/l) | erro-padrão |
|---|---:|---:|
| 2020–2025, frota do PDE (antes) | 0,51 | 0,07 |
| 2010–2025 (adotada) | 1,07 | 0,14 |
| 2010–2025, com efeito de ano | 1,08 | 0,12 |
| 2010–2025, com tendência por UF | 1,09 | 0,15 |
| 2010–2019 | 1,78 | 0,33 |

O coeficiente dobra com a amostra longa. Os efeitos de ano mostram uma queda de nível de 2010
para 2011–2012 (crise de oferta do etanol de 2011) que os preços não explicam; de 2012 em
diante eles ficam estáveis, o que indica que a série de frota do Sindipeças não distorce a
estimação.

Efeito no teste retroativo desde 2010: a gasolina A passa de −42% para −38,5% em 2025, e o erro
médio do etanol (anidro e hidratado) cai de 14,0% para 9,1%. O que sobra é, sobretudo, a quebra
de 2011 e a motorização. Para separar os dois, o teste foi refeito com ano base 2012, depois da
quebra (`docs/comparacao/retro2012.md`):

| rodoviário, ano base 2012 | sem tendência | tendência pré-amostra |
|---|---|---|
| gasolina A (MAPE; erro em 2025) | 13,7%; −18,7% | 4,8%; +5,5% |
| etanol (MAPE; erro em 2025) | 10,9%; −14,6% | 6,1%; +10,9% |
| rodoviário total (MAPE) | 9,5% | 5,7% |
| consumo coberto total (MAPE) | 5,0% | 1,7% |

Com o ano base depois da quebra e a tendência de motorização dos dez anos anteriores (2,0% ao
ano no Otto), o rodoviário fica perto do portão. A motorização precisa entrar no modelo; na
projeção ela está na referência do PDE.

Na projeção, a calibração de 2025 mudou: fração flex de 0,784 (antes 0,865, do PDE) e
constantes do logit por macrorregião recalibradas; os preços da rodada de referência foram
refeitos (`scripts/calibrar_precos_referencia.py`). Os portões das fases 2 a 4 continuam
cumpridos.

## Limites

- As elasticidades da projeção foram estimadas com dados até 2025, então o teste é dentro da
  amostra delas. Mesmo assim os erros aparecem, o que aponta para a forma das equações e para
  as tendências, mais do que para os coeficientes.
- A fração flex é uma série aproximada, montada com pontos do Sindipeças publicados na imprensa.
- Em 2010 houve redução temporária do anidro para 20% (fevereiro a abril). O ano base usa a
  média do ano (23,75%).

## O que fazer com isso

Ficam como próximos passos da fase 5, antes das camadas de preços e de oferta:

1. ~~Reestimar a escolha dos flex (FLEXSHR) com 2010–2025 e uma série de frota única~~
   (feito, acima). Falta decidir onde fica a motorização: tendência estimada ou frota
   explícita, como o estoque de veículos do TDM.
2. Mover a indústria por segmento do BEN com produção física, como o IDM.
3. Dar ao setor energético elasticidades menores que 1 e uma tendência própria de eficiência.
4. Trocar a tendência das demandas por uma regra explícita e testável (por exemplo, posse de
   equipamentos no residencial), porque nem τ = 0 nem a extrapolação da década anterior
   funcionam como regra geral.
