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
| produção física dos segmentos industriais | BEN, Conab e IBGE (`docs/estimacao/producao_segmentos.md`) |
| população | IBGE até 2009 e PDE 2035 (base IBGE) desde 2010; regiões pelo Censo 2010 e pelo PDE |
| habitantes por domicílio | Censos 2010 e 2022, PDE em 2025 |
| preços de gasolina C, etanol e diesel B por macrorregião | ANP, ponderados pelas vendas de cada UF |
| preços de GLP e GNV | ANP, ponderados pelos postos pesquisados |
| teor de anidro | portarias do MAPA e Resolução CNPE nº 9/2025 |
| teor de biodiesel | implícito no consumo rodoviário do BEN |
| fração flex da frota do ciclo Otto | Sindipeças, série aproximada (`dados/base/retro/historico_motores.yaml`) |
| carga das refinarias e produção de petróleo | ANP |
| etanol de cana por unidade de demanda de etanol | BEN (cana nas destilarias, consumo final de etanol) |

Tudo em R$ de 2025 (IPCA). Na projeção, o PIB de referência do transporte é o do PDE; aqui é o
do ano base, para que o desvio de renda do TDM-BR seja o crescimento realizado.

**Variantes de tendência.** Na projeção, a tendência autônoma τ das demandas e as trajetórias
de referência do transporte vêm do PDE 2035. Não há PDE para 2010–2025, então:

- `nenhuma`: τ = 0 e referências = 1. Mede quanto os motores e as elasticidades explicam
  sozinhos.
- `pre_amostra`: τ e referências seguem a inclinação de 2001–2010 do que sobra do consumo
  depois de tirar a atividade com a elasticidade do modelo (na indústria, de 2002–2010, porque a
  PIM-PF começa em 2002). É a regra mais simples que não
  olha o futuro.

**Portão do plano:** agregados nacionais até 3% de erro médio; setores e regiões até 10%.

## Resultado

O portão não é cumprido em nenhuma das variantes. O modelo reproduz 2010 exatamente e as
rodadas convergem. Os números abaixo já incluem a frota de veículos, a reestimação da escolha
dos flex, a indústria por segmento e os motores do setor energético (seções seguintes); a evolução
está no histórico do repositório.

| desde 2010, erro médio 2011–2025 (erro em 2025) | sem tendência | tendência pré-amostra | vendas pela equação |
|---|---|---|---|
| consumo coberto total | 2,2% (+1,2%) | 3,0% (+4,4%) | 2,1% (+1,5%) |
| rodoviário total | 3,0% (−7,6%) | 9,5% (−20,5%) | 2,9% (−6,7%) |
| gasolina A | 18,1% (−31,4%) | 18,1% (−31,4%) | 16,5% (−27,2%) |
| etanol | 40,4% (+35,2%) | 40,4% (+35,2%) | 38,3% (+33,9%) |
| setor energético | 24,7% (+31,9%) | 24,7% (+31,9%) | 23,6% (+31,2%) |
| industrial | 1,1% (+0,2%) | 7,2% (+16,8%) | 1,1% (+0,2%) |

O consumo total fica dentro de 3%, em parte por compensação entre blocos. Por ordem de peso, o que
falta:

1. **Rodoviário: a quebra de 2011 na escolha dos flex.** Com a frota de veículos, o total do
   rodoviário erra 3% na média; a divisão entre etanol e gasolina é que falha a partir de 2010.
   Em 2010 o etanol compensava e a participação do etanol entre os flex era 0,62; em 2012 tinha
   caído para 0,29, mais do que os preços explicam (crise de oferta do etanol de 2011). O
   modelo calibrado em 2010 carrega essa preferência para a frente. Com ano base 2012
   (`docs/comparacao/retro2012.md`), a gasolina A erra 6,1% e o etanol 7,3% na média.
2. **Setor energético: o etanol do item 1 e a queda do consumo no refino.** O bagaço ainda sai 35%
   acima em 2025 porque herda o erro da demanda de etanol; desde 2012, sem a quebra de 2011, fica
   a −1%. Os derivados consumidos no refino caíram um quarto com a carga 12% maior, e o gás caiu
   14%: em 2025 o modelo fica 48% e 30% acima. O diesel caiu dois terços, a maior parte
   só em 2025.
3. **Indústria: o total fecha, as fontes e alguns segmentos não.** Com a produção por segmento
   (seção abaixo), o total erra 1,1%. Sem tendência, os derivados de petróleo saem 63% acima em
   2025 e a eletricidade, 14% abaixo: a troca de fontes não está na produção. O segmento
   "outros" fica 42% abaixo.
4. **Edifícios.** Sem tendência, a eletricidade residencial e a comercial ficam uns 20% abaixo
   em 2025: o PIB por habitante cresceu só 12% e a posse de equipamentos subiu mais que isso.
   A lenha residencial, que caiu, sai 60% acima porque a saída da lenha está toda na
   tendência. A tendência pré-amostra corrige o residencial (MAPE de 3,6%), mas exagera onde
   a década de 2000 foi atípica: em 2025 o GNV sai 500% acima do realizado e o gás não
   energético, 446% acima (este já erra 357% sem tendência, com o fechamento de fábricas de
   fertilizantes).

**Preços que faltam.** As tarifas de eletricidade, o gás canalizado e o óleo combustível
ficaram sem série realizada; nessas, o efeito de preço é zero. Incluir as tarifas não fecharia
a diferença da eletricidade: as tarifas subiram (o reajuste extraordinário de 2015, por
exemplo), o que reduziria um consumo que o modelo já subestima. A série de tarifas por classe
está nos dados abertos da ANEEL (dadosabertos.aneel.gov.br), que este ambiente não alcança.

## Indústria por segmento

Até aqui um índice único movia a indústria: o valor adicionado da transformação, com a
extrativa. De 2010 a 2025 ele caiu 9%, e o consumo de energia subiu 10%, porque cresceram
segmentos que gastam muita energia (papel e celulose, açúcar) e encolheram outros. Agora, como no
IDM, cada grupo de fontes segue a produção física dos segmentos que o consomem, com o peso de
cada um no ano base (DEM-2 em `docs/rastreabilidade/demandas.md`; base em
`docs/estimacao/producao_segmentos.md`).

| consumo industrial, erro médio (erro em 2025) | índice único | segmentos |
|---|---:|---:|
| desde 2010, sem tendência | 9,8% (−17,9%) | 1,1% (+0,2%) |
| desde 2010, tendência pré-amostra | 3,5% (−3,1%) | 7,2% (+16,8%) |
| desde 2012, sem tendência | 7,9% (−14,8%) | 1,4% (+2,0%) |
| desde 2012, tendência pré-amostra | 3,5% (−3,1%) | 5,8% (+11,1%) |

- **A tendência pré-amostra piora.** Com o índice único ela compensava a atividade errada. Com os
  segmentos, extrapolar o aumento do consumo por unidade de 2002–2010 só acrescenta erro.
- **O consumo total piora no teste desde 2010**, de 1,5% para 3,7%, porque o erro da indústria
  cancelava o do setor energético. Desde 2012, melhora de 2,0% para 1,6%. O número de agregados e
  setores dentro do portão não muda.
- **Por segmento, o acerto é menor que no total.** Desde 2010 os maiores erros médios são "outros"
  (22,6%), mineração (17,0%) e têxtil (11,1%); aço, papel, alimentos, cimento e ferroligas ficam
  abaixo de 5%.

## Setor energético

Antes, o bagaço seguia a demanda de etanol e o diesel, a produção de petróleo, com elasticidade 1.
Os motores foram escolhidos num teste de origem móvel contra o passeio aleatório e o AR(1)
(`scripts/avaliar_energetico.py`, resultados em `docs/estimacao/setor_energetico.md`):

- **Bagaço: etanol de cana.** O consumo fica entre 0,83 e 0,87 da cana destilada desde 2010. A
  demanda de etanol cresceu 58% de 2010 a 2025, mas o milho já é 29% da matéria-prima das
  destilarias, e a exportação caiu. O erro médio cai de 14,4% para 2,3% (partidas de 2010 a 2024). A relação é tão estável
  que o BEN pode estimar o bagaço a partir da cana (não conferido); nesse caso o ajuste não é
  evidência independente.
- **Óleo diesel: constante.** Seguir a produção de petróleo erra mais que não mexer (48,9% contra
  31,4%). Ainda é a pior das fontes, mas pesa 1% do setor.
- **Eletricidade: média simples** de refino, petróleo e etanol de cana, no lugar da média pesada
  pelo consumo de combustível, que era quase só etanol. A melhora sobre o passeio aleatório não é
  significativa (p = 0,20).
- **Gás e derivados: sem mudança.** Elasticidade 0,5 ou 1 com o refino dá quase o mesmo erro, e
  nenhuma bate o passeio aleatório de forma significativa. Extrapolar a tendência não ajuda. Uma elasticidade menor não
  explicaria a queda dos derivados, porque a carga quase não mudou.

| setor energético, erro médio (erro em 2025) | antes | agora |
|---|---:|---:|
| desde 2010, sem tendência | 41,0% (+84,3%) | 24,7% (+31,9%) |
| desde 2012, sem tendência | 17,4% (+47,8%) | 4,3% (+8,8%) |
| consumo coberto total, desde 2010 | 3,7% (+5,5%) | 2,2% (+1,2%) |
| consumo coberto total, desde 2012 | 1,6% (+2,7%) | 0,9% (−0,5%) |

A escolha usou os mesmos anos do teste retroativo; os dois não são evidências independentes. A
eletricidade total piora um pouco (de 9,1% para 9,9% desde 2010), porque o excesso do setor
energético compensava a falta nos edifícios e na indústria.

## Frota de veículos leves (motorização)

Na primeira rodada do teste, a energia do ciclo Otto ficou 20% abaixo do realizado em 2025: ela
cresceu 50% de 2010 a 2025, com o PIB crescendo 22%, e a motorização estava numa tendência que
a projeção trocava pela referência do PDE. Agora os veículos leves têm estoque por safra e
combustível, como o TDM (FRT-1 a FRT-3 em `docs/rastreabilidade/tdm.md`):

- **Vendas:** emplacamento de automóveis e comerciais leves novos por combustível, 1957–2025
  (Anfavea, `scripts/montar_base_frota.py`).
- **Sobrevivência:** curva de Gompertz do inventário de emissões veiculares do MMA, com a
  inclinação recalibrada para reproduzir a frota estimada pela Anfavea de 2016 a 2025 (erro
  abaixo de 0,5%; vida mediana de 19 anos nos automóveis). A fração flex que sai do estoque
  confere com os pontos do Sindipeças de 2012 e 2016 e substitui a série aproximada.
- **Otto:** frota Otto efetiva × intensidade de uso por veículo, que responde à renda per
  capita (elasticidade de longo prazo 0,35) e ao custo (−0,25), sem tendência.
- **Vendas projetadas:** vendas por habitante com ajuste parcial e uma posse desejada de
  Gompertz na renda, que satura (Dargay e Gately). Simulada sem dados novos de 2011 a 2025,
  erra as vendas em 9% na média e reproduz a frota de 2025 com 0,5% de diferença. Sem a
  saturação, a elasticidade-renda de longo prazo das vendas sai 5,4 e a frota passaria de 170
  milhões em 2050.

No teste desde 2010, o rodoviário total passou de 11,9% para 3,0% de erro médio, e o consumo
coberto total de 4,5% para 1,5%. Com as vendas pela equação, em vez das realizadas, a frota
fica a 0,5% da Anfavea e os resultados quase não mudam. (Medido antes da indústria por
segmento e do setor energético.)

Na projeção (PIB do PDE), a frota de leves vai de 47 milhões em 2025 a 54 milhões em 2035 e 58
milhões em 2050, com vendas em torno de 3 milhões por ano. A energia do Otto fica 10% acima da
do PDE em 2035: o modelo ainda não tem ganho de eficiência por safra, que o PDE embute.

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

Na primeira versão, com a fração flex do Sindipeças, a reestimação levou a gasolina A de −42%
para −38,5% em 2025 no teste desde 2010. Hoje a fração flex sai do estoque de veículos (acima).

## Limites

- As elasticidades da projeção foram estimadas com dados até 2025, então o teste é dentro da
  amostra delas. Mesmo assim os erros aparecem, o que aponta para a forma das equações e para
  as tendências, mais do que para os coeficientes.
- A saturação da posse de veículos é estimada com dados só do Brasil (2003–2025), longe da
  saturação; a curva de longo prazo é pouco precisa. Os eletrificados contam pela metade na
  frota Otto (hipótese).
- Em 2010 houve redução temporária do anidro para 20% (fevereiro a abril). O ano base usa a
  média do ano (23,75%).

## O que fazer com isso

Ficam como próximos passos da fase 5, antes das camadas de preços e de oferta:

1. ~~Reestimar a escolha dos flex (FLEXSHR) com 2010–2025 e uma série de frota única~~ e
   ~~pôr a motorização numa frota explícita~~ (feito, acima). Falta tratar a quebra de 2011 na
   preferência pelo etanol e a eficiência por safra dos veículos novos.
2. ~~Mover a indústria por segmento do BEN com produção física, como o IDM~~ (feito, acima).
   Faltam um motor melhor para "outros" e um índice próprio para a pelotização.
3. ~~Rever os motores do setor energético~~ (feito, acima). Falta explicar a queda do gás e dos
   derivados no refino, que pede dados por refinaria; tendência extrapolada não resolve.
4. Trocar a tendência das demandas por uma regra explícita e testável (por exemplo, posse de
   equipamentos no residencial), porque nem τ = 0 nem a extrapolação da década anterior
   funcionam como regra geral.
