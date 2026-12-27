# Teste retroativo (fase 5)

O teste retroativo pergunta: se o modelo tivesse sido calibrado em 2010 e alimentado com o que
de fato aconteceu depois (PIB, população, preços, mistura, frota), quanto ele erraria o consumo
de 2011 a 2025? Os números estão em `docs/comparacao/retro2010.md`; aqui ficam o desenho e a
leitura.

```bash
python scripts/calibrar_retro.py     # calibração em 2010 e espelho dos motores realizados
python scripts/comparar_retro.py     # roda as duas variantes e grava a comparação
nems rodar config/rodadas/retro2010.yaml --entrada tendencia=pre_amostra
python scripts/montar_base_precos.py # preços dos produtores (ANP) e oferta de etanol
python scripts/comparar_precos.py    # etapa 5.2: preços endógenos contra os realizados
python scripts/avaliar_precos.py     # equações de preço por origem móvel
python scripts/montar_base_refino.py    # capacidade por refinaria (Anuário da ANP)
python scripts/calibrar_retro_oferta.py # etapa 5.3: refino em 2010 e motores realizados
python scripts/comparar_refino.py       # refino isolado e integrado contra a ANP
python scripts/avaliar_refino.py        # utilização das refinarias por origem móvel
python scripts/montar_base_pde_ep.py    # edições passadas do PDE: petróleo, gás e Brent (240 MB)
python scripts/calibrar_retro_ep.py     # E&P em 2010 com o PDE da época
python scripts/comparar_ep.py           # E&P isolado e integrado contra a ANP
python scripts/avaliar_ep.py            # o PDE como referência, edição por edição
python scripts/montar_base_eletricidade.py    # balanço, afluência e reservatórios do ONS (730 MB)
python scripts/montar_base_termicas.py        # térmicas por motivo de despacho e custo por usina
python scripts/montar_base_gas.py             # importação de gás por origem (Anuário da ANP)
python scripts/calibrar_retro_eletricidade.py # despacho e balanço de gás em 2010
python scripts/comparar_eletricidade.py       # despacho isolado contra o ONS
python scripts/comparar_gas.py                # gás isolado e rodada completa contra o BEN
python scripts/avaliar_despacho.py            # despacho por origem móvel, com as correções
python scripts/sensibilidade_despacho.py      # o peso das correções na projeção
```

## Desenho

**Camadas.** O teste cresce como o modelo: primeiro a demanda condicionada aos preços
realizados (etapa 5.1, as seções até a cocção), depois os preços endógenos (etapa 5.2, seção
"Preços endógenos") e por fim a oferta com as capacidades realizadas (etapa 5.3, seções "Refino",
"Petróleo e gás", "Despacho" e "Balanço de gás"). As três camadas estão feitas.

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
| eletrodomésticos por domicílio | vendas da PMC/IBGE acumuladas, com sucateamento (`docs/estimacao/eletricidade_edificios.md`) |
| área comercial | Atlas da EPE até 2023; 2024 e 2025 pela regra da projeção |
| preços de gasolina C, etanol e diesel B por macrorregião | ANP, ponderados pelas vendas de cada UF |
| preços de GLP e GNV | ANP, ponderados pelos postos pesquisados |
| teor de anidro | portarias do MAPA e Resolução CNPE nº 9/2025 |
| teor de biodiesel | implícito no consumo rodoviário do BEN |
| fração flex e dos carros só a etanol | módulo de frota: emplacamentos da Anfavea e quilometragem por idade do MMA |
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
  PIM-PF começa em 2002; na eletricidade comercial, de 2006–2010, início da área construída). É a regra mais simples que não
  olha o futuro.

**Portão do plano:** agregados nacionais até 3% de erro médio; setores e regiões até 10%.

## Resultado

O portão não é cumprido em nenhuma das variantes. O modelo reproduz 2010 exatamente e as
rodadas convergem. Os números abaixo já incluem a frota de veículos, a reestimação da escolha
dos flex, a indústria por segmento, os motores do setor energético, os estoques dos edifícios e a
cocção nas casas (seções seguintes), e o diesel da fase 5 (TDM-8 e TDM-9); a evolução está no histórico do repositório.

Desde 2010, ficam dentro da tolerância 1 de 6 agregados e 17 de 24 setores e regiões; desde 2012, 3 de 6 e 16 de 24.
A seção "Fechamento da fase 5", no fim, diz o que mudou por último e o que ficou. **A tabela e a lista abaixo são de antes dessas mudanças.**

| desde 2010, erro médio 2011–2025 (erro em 2025) | sem tendência | tendência pré-amostra | vendas pela equação |
|---|---|---|---|
| consumo coberto total | 1,2% (−0,8%) | 4,7% (+8,2%) | 1,1% (−0,5%) |
| residencial | 3,1% (−3,3%) | 7,0% (+5,1%) | 3,1% (−3,3%) |
| eletricidade | 5,7% (−9,6%) | 3,9% (−6,4%) | 5,8% (−9,6%) |
| rodoviário total | 3,2% (−7,3%) | 3,2% (−7,3%) | 3,1% (−6,3%) |
| gasolina A | 5,8% (−3,9%) | 5,8% (−3,9%) | 5,9% (−0,1%) |
| etanol | 4,3% (−3,8%) | 4,3% (−3,8%) | 3,8% (−4,5%) |
| setor energético | 4,2% (+9,8%) | 4,2% (+9,8%) | 3,6% (+9,4%) |
| industrial | 1,1% (+0,2%) | 7,2% (+16,8%) | 1,1% (+0,2%) |

O consumo total fica dentro de 3%, em parte por compensação entre blocos: a eletricidade sai 10%
abaixo em 2025 e o gás natural, 17% acima. O que falta:

1. **Rodoviário: a divisão regional e o diesel.** O total nacional da gasolina A erra 5,8% e o do
   etanol, 4,3%, mas o hidratado do Sul sai 34% acima na média e o do Nordeste, 17% fora. O diesel
   fica 5,3% abaixo, com o Centro-Oeste 19% abaixo, porque a atividade é nacional e a agropecuária cresceu mais lá
   (seção "Diesel dos caminhões").
2. **Setor energético: a queda do consumo no refino.** Os derivados consumidos no refino caíram um
   quarto com a carga 12% maior, e o gás caiu 14%: em 2025 o modelo fica 48% e 30% acima. O diesel
   caiu dois terços, a maior parte só em 2025. O total do setor erra 4,2%, em parte porque a
   eletricidade, 14% baixa, compensa.
3. **Indústria: o total fecha, as fontes e alguns segmentos não.** Com a produção por segmento
   (seção abaixo), o total erra 1,1%. Sem tendência, os derivados de petróleo saem 63% acima em
   2025 e a eletricidade, 14% abaixo: a troca de fontes não está na produção. O segmento
   "outros" fica 42% abaixo.
4. **Edifícios: fora a eletricidade.** Com os estoques (seção abaixo), a eletricidade residencial
   erra 2,5% e a comercial, 3,1%; a dos prédios públicos segue 10,5% baixa. O GLP das casas erra 1,5%
   e a lenha, 12,2% (seção "Cocção nas casas"). O gás encanado das casas fica 32% abaixo em 2025,
   porque a rede cresceu. A tendência pré-amostra exagera onde
   a década de 2000 foi atípica: em 2025 o GNV sai 500% acima do realizado e o gás não
   energético, 446% acima (este já erra 357% sem tendência, com o fechamento de fábricas de
   fertilizantes).

**Preços que faltam.** As tarifas de eletricidade, o gás canalizado e o óleo combustível
ficaram sem série realizada; nessas, o efeito de preço é zero. Incluir as tarifas não fecharia
a diferença da eletricidade: as tarifas subiram (o reajuste extraordinário de 2015, por
exemplo), o que reduziria um consumo que o modelo já subestima. A série de tarifas por classe
está nos dados abertos da ANEEL (dadosabertos.aneel.gov.br), que este ambiente não alcança.

## Diesel dos caminhões

O teste usava a equação da fase 2 (TDM-6), que a projeção já não usa. Agora usa a da fase 5: o diesel segue a agropecuária (30%) e os
serviços (70%), e responde ao preço com elasticidade de −0,3 contada desde o ano base.

| diesel A, erro médio (erro em 2025) | desde 2010 | desde 2012 |
|---|---|---|
| equação antiga (TDM-6) | 8,4% (−12,4%) | 6,5% (−10,2%) |
| atividade, com resposta ao preço (TDM-8 e TDM-9) | 5,5% (−10,7%) | 4,3% (−7,8%) |
| atividade, sem resposta ao preço | 3,6% (−3,5%) | 2,8% (+1,9%) |

- **O erro cai cerca de um terço**, e o diesel do Norte, do Nordeste e do Sul entra na tolerância. O do Centro-Oeste continua fora.
- **Sem a resposta ao preço o erro é menor ainda.** O preço subiu 30% e o consumo não cedeu na mesma medida. Por isso a projeção só usa a resposta nos desvios da
  referência (`docs/estimacao/diesel_caminhoes.md`).
- **Um agregado saiu da tolerância.** Os derivados de petróleo erram 3,1%, contra 2,1%: o diesel baixo demais compensava os derivados da indústria, 63% altos em 2025.
- **O teste não é cego.** Os pesos de 30% e 70% foram escolhidos com os dados até 2025. Escolhidos só com o passado, eles empatam com o PIB.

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
energético compensava a falta nos edifícios e na indústria. (Medido antes da mudança na escolha dos flex, que
leva o erro do setor a 4,2% desde 2010 e a 3,6% desde 2012.)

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
milhões em 2050, com vendas em torno de 3 milhões por ano. A energia do Otto fica 11% acima da
do PDE em 2035, porque o uso por carro cresce com a renda. A eficiência por safra não explica a diferença
(`docs/estimacao/eficiencia_frota.md`).

## Escolha dos flex: a quebra de 2011

O modelo calibrado em 2010 dava etanol demais: 40% de erro médio. Parecia uma queda de preferência
em 2011, porque a participação do etanol entre os flex saía 0,65 em 2010 e 0,29 em 2012. Parte da
queda era erro de medida. A conta também dava 1,04 em 2008, o que é impossível. Três correções
(TDM-2 e FRT-4 em `docs/rastreabilidade/tdm.md`):

- **Uso por idade.** Um carro novo roda 19.400 km por ano e um de dez anos, 14.000 (inventário do
  MMA). Em 2010 os flex eram os carros novos: 41% da frota, 48% do uso.
- **Carros só a etanol à parte.** Eles entravam na conta dos flex. Agora a parcela deles sai do
  estoque, distribuída entre as regiões pelo hidratado vendido em 2001–2002, quando só eles o usavam.
- **Inércia.** A escolha se ajusta aos preços em mais de um ano: o logit do ano anterior pesa 0,31.
  O coeficiente do preço é 0,81 por R$/l no primeiro ano e 1,18 no longo prazo.

| erro médio desde o ano base | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| etanol | 40,4% | 4,3% | 7,3% | 4,2% |
| gasolina A | 18,1% | 5,8% | 6,1% | 7,7% |
| setor energético | 24,7% | 4,2% | 4,3% | 3,6% |
| eletricidade total | 9,9% | 10,5% | 6,2% | 6,4% |
| consumo coberto total | 2,2% | 0,9% | 0,9% | 1,0% |
| setores e regiões dentro do portão | 8 de 24 | 11 de 24 | 17 de 24 | 14 de 24 |

O que a comparação com os benchmarks diz (`docs/estimacao/escolha_flex.md`):

- As duas correções de medida levam o erro do hidratado a partir de 2010 de 70% para 45%; a inércia,
  de 45% para 12%.
- Com os coeficientes da amostra toda, a versão adotada bate o passeio aleatório a um ano (RMSE
  relativo de 0,53, p = 0,03); a três e a cinco anos a diferença não é
  significativa (p = 0,10 e 0,32).
- **Com coeficientes estimados só até o ano de partida, ela não bate o passeio aleatório** (32% de
  erro médio contra 19%). Melhora a versão anterior (58%), mas o ganho no teste depende de
  coeficientes que já conhecem os anos previstos.
- **Desde 2012, o hidratado piora no Norte, no Nordeste, no Centro-Oeste e no Sudeste** e melhora no
  Sul (de 50% para 15%). Partindo do piso de 2012, a inércia puxa a participação para baixo.
- Em 2024 os preços relativos eram os de 2010 e a participação do etanol foi 0,29, contra 0,50.
  Uma parte da queda de 2011 continua sem explicação.

## Eletricidade dos edifícios

A eletricidade das casas seguia só a renda e a do comércio, só o valor adicionado dos serviços. De
2010 a 2025 o PIB por habitante cresceu 12% e o consumo por domicílio, 31%. Agora entram dois
estoques, como no RDM e no CDM (DEM-11 e DEM-12 em `docs/rastreabilidade/demandas.md`): os
eletrodomésticos por domicílio e a área comercial.

| erro médio, sem tendência (erro em 2025) | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| residencial, eletricidade | 9,8% (−19,2%) | 2,5% (−7,2%) | 8,6% (−16,9%) | 2,6% (−8,7%) |
| comercial, eletricidade | 14,6% (−19,7%) | 3,1% (−0,1%) | 10,6% (−14,4%) | 3,0% (+1,2%) |
| eletricidade total | 10,5% (−16,3%) | 5,7% (−9,6%) | 6,4% (−11,5%) | 3,0% (−6,5%) |
| residencial, todas as fontes | 5,1% (+5,9%) | 9,7% (+12,1%) | 1,4% (+1,9%) | 4,5% (+6,2%) |
| consumo coberto total | 0,9% (−0,7%) | 1,0% (+0,6%) | 1,0% (−1,0%) | 0,8% (0,0%) |

O que o teste de origem móvel diz (`docs/estimacao/eletricidade_edificios.md`):

- **Comércio:** com o coeficiente estimado só até o ano de partida, o erro médio cai de 5,8% para
  4,7%. A área bate o passeio aleatório e o AR(1) a oito anos (p < 0,01) e erra menos que uma simples
  tendência no tempo (6,8%).
- **Residencial:** o erro cai de 5,9% para 4,0%, e a oito anos bate o passeio aleatório (p = 0,03) e
  o AR(1) (p = 0,02). **Mas uma tendência no tempo erra ainda menos (3,3%).** Os dados não separam o
  estoque de uma reta; a razão para usá-lo é física, e ele responde à renda nos cenários.
- **Prédios públicos: sem mudança.** A área comercial ajudaria pouco (4,4% para 4,1%) e não mede esses
  prédios.
- O salto de 2023 a 2025 ficou sem explicação até 27/12/2026, quando o calor e a solar entraram no modelo (fim deste
  arquivo).

A tendência pré-amostra desde 2012 piora no residencial (de 2,7% para 4,6%). Na projeção a referência
não muda; muda a resposta a cenários de renda.

## Cocção nas casas: GLP e lenha

O GLP e a lenha seguiam o número de domicílios. Mas as famílias encolheram 18% de 2010 a 2025, e
cozinha-se para pessoas. Agora os dois seguem a população, e a lenha por habitante cai com a renda
(DEM-3, nota k em `docs/rastreabilidade/demandas.md`).

| erro médio, sem tendência (erro em 2025) | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| GLP das casas | 13,5% (+25,0%) | 1,5% (+2,3%) | 10,7% (+20,2%) | 0,9% (+1,0%) |
| lenha das casas | 31,1% (+59,7%) | 12,2% (+11,1%) | 16,5% (+39,1%) | 8,0% (+5,9%) |
| residencial, todas as fontes | 9,7% (+12,1%) | 3,1% (−3,3%) | 4,5% (+6,2%) | 2,1% (−5,1%) |
| consumo coberto total | 1,0% (+0,6%) | 1,0% (−1,1%) | 0,8% (0,0%) | 1,0% (−1,3%) |

O que o teste de origem móvel diz (`docs/estimacao/coccao_residencial.md`):

- **GLP:** só a escala mudou, sem coeficiente novo. O erro médio cai de 7,3% para 1,3% e a versão
  bate o passeio aleatório em um, cinco e oito anos (p ≤ 0,03).
- **Lenha:** o erro cai de 12,1% para 6,3% com a elasticidade estimada só até o ano de partida, e uma
  tendência no tempo erra mais (11,6%). Contra o passeio aleatório (8,6%) o ganho não é
  significativo a 5% (p = 0,06 a oito anos).
- **A lenha do BEN é estimada, não medida.** A EPE a obtém a partir do GLP, do gás e de dados do IBGE.
  A parcela de domicílios que usa lenha na PNAD Contínua sobe e desce junto (correlação de 0,91 em
  oito anos), mas a EPE pode usar a própria PNAD.

**A tendência pré-amostra piora muito a lenha** (desde 2010, de 8,5% para 39,7%): de 2001 a 2010 a lenha
caiu menos do que a renda faria esperar, e a regra extrapola essa diferença.

## Preços endógenos (etapa 5.2)

Nesta etapa os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV deixam de ser os da ANP e
saem dos módulos da projeção (`config/rodadas/retro2010_precos.yaml`), sem mudar nenhuma equação.
Entram realizados só o que vem de fora desses módulos:

| motor | como entra |
|---|---|
| Brent e câmbio | Brent corrente (EIA) e R$ de 2025 por US$ corrente (BCB e IPCA) |
| preço de importação dos derivados | IEM-14: Brent vezes a razão de importação do ano base |
| oferta de etanol (`S_ref` da ETN-1) | ATR da safra (Conab) com a divisão entre açúcar e etanol do ano base, mais o etanol de milho, menos a exportação líquida (BEN) |

Os componentes fixos (tributos, margens, frete) são os do ano base. O preço do gás por origem não tem série
de 2010: é o de 2025 levado pelo Brent, como na PRE-1, e só afeta o GNV. A eletricidade, o gás canalizado
e o óleo combustível continuam sem efeito de preço.

**O consumo total resiste; os preços, não.**

| erro médio, sem tendência | desde 2010: preços realizados | endógenos | desde 2012: preços realizados | endógenos |
|---|---:|---:|---:|---:|
| consumo coberto total | 1,2% | 1,1% | 1,3% | 1,8% |
| rodoviário total | 3,2% | 4,0% | 3,5% | 6,3% |
| gasolina A | 5,8% | 11,1% | 7,7% | 18,2% |
| etanol | 4,3% | 9,8% | 4,2% | 12,5% |
| setor energético | 4,2% | 8,8% | 3,6% | 8,6% |

O erro de preço troca gasolina por etanol sem mudar muito a soma, e o setor energético segue o etanol,
pelo bagaço. O diesel responde ao preço desde a TDM-9, e isso custa caro partindo de 2012: o modelo põe o diesel de 2025
41% abaixo do real, e o consumo sai 5% acima.

| preço: erro médio (erro em 2025) | desde 2010: modelo | preço de 2010 mantido | desde 2012: modelo | preço de 2012 mantido |
|---|---:|---:|---:|---:|
| gasolina C | 9,6% (+5,2%) | 5,9% (−3,0%) | 11,5% (−13,8%) | 6,7% (−8,3%) |
| etanol hidratado | 8,4% (+1,0%) | 8,9% (−11,3%) | 6,7% (−11,0%) | 6,4% (−6,6%) |
| diesel B | 13,6% (−20,9%) | 10,9% (−23,0%) | 29,4% (−40,8%) | 17,1% (−28,5%) |
| GLP | 11,7% (−12,0%) | 12,3% (−17,6%) | 22,0% (−29,9%) | 15,7% (−24,3%) |
| GNV | 12,7% (−9,1%) | 13,6% (−17,8%) | 26,3% (−33,4%) | 15,2% (−23,2%) |

Partir de 2012 é pior porque naquele ano a refinaria vendia o diesel abaixo da paridade, e o modelo leva
essa diferença adiante como se fosse permanente.

O que o teste de origem móvel diz (`docs/estimacao/precos_consumidor.md`):

- **Nenhuma equação de preço bate o passeio aleatório de forma significativa.** Na média das partidas,
  o modelo erra um pouco menos na gasolina (7,1% contra 7,9%), no diesel (12,6% contra 14,5%) e no GLP
  (10,0% contra 13,1%).
- **O etanol é pior que o passeio aleatório** (14,6% contra 9,9%; a cinco anos, p = 0,01), mesmo com a
  demanda realizada. Com oferta mais elástica o erro cai até empatar. O preço do etanol acompanha o da
  gasolina: a razão fixa entre os dois erra 4,9%, mas usa o preço realizado da gasolina.
- **O repasse mudou de regime.** De 2003 a 2016 o preço na refinaria quase não respondeu à paridade. De
  2017 a 2025 o repasse de longo prazo foi de 0,91 no diesel e 0,62 na gasolina, com nove anos de
  dados e tributos federais no meio. Um ajuste parcial estimado só com o passado não ajuda. Por isso o
  repasse integral fica na projeção, como hipótese, e não como resultado.
- **A PRC-3 esquece o biodiesel.** Quando a mistura sobe, ela tira a paridade do diesel A substituído e não
  soma o custo do biodiesel. A mistura foi de 5% a 14%. Com o biodiesel ao preço de 2025, o erro médio
  cai de 12,6% para 10,7% e o de 2025, partindo de 2010, de −20,9% para −12,0%. O ganho não é
  significativo (p = 0,10 a oito anos), mas é uma conta que falta, não um coeficiente. **Ainda não foi
  incluído.**
- O resto do preço da gasolina (ICMS e margens) ficou parado em torno de R$ 2,30/l. O do diesel subiu de R$
  1,68 para R$ 2,86/l, e o biodiesel explica perto da metade.

## Refino (etapa 5.3)

O LFMM-BR foi calibrado em 2010 e em 2012 (rendimentos, petróleo na carga, produção fora das
refinarias e resíduos da ANP) e rodado até 2025, sem mudar nenhuma equação. Entram realizados a
capacidade de cada refinaria, a fração de petróleo nacional, a produção de petróleo e o GLP das
plantas de gás. São três rodadas:

- **utilização do ano base:** a demanda de derivados é a realizada e cada refinaria mantém a
  utilização de 2010 (`config/rodadas/retro2010_refino.yaml`);
- **utilização observada:** a mesma, com a utilização de cada ano. Separa o erro da utilização do
  erro dos rendimentos;
- **integrada:** a demanda e os preços são os do modelo, e o setor energético segue a carga do modelo
  (`config/rodadas/retro2010_oferta.yaml`).

O modelo reproduz o ano base. Depois dele:

| erro médio | desde 2010: utilização do ano base | utilização observada | passeio aleatório | desde 2012: utilização do ano base | utilização observada | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| carga total | 9,1% | 0,0% | 7,0% | 14,5% | 0,0% | 6,4% |
| produção de diesel A | 9,6% | 2,1% | 9,1% | 15,7% | 2,6% | 6,5% |
| produção de gasolina A | 13,8% | 16,4% | 19,2% | 7,5% | 8,3% | 8,1% |
| produção de nafta | 71,4% | 55,1% | 46,0% | 59,8% | 40,7% | 32,7% |
| importação líquida de diesel (mil b/d) | 80 | 25 | 62 | 168 | 71 | 79 |

**A utilização é o maior erro.** O problema linear não tem custo operacional, então cada refinaria roda
no máximo permitido. Com a utilização fixa, a carga acompanha a capacidade. Na prática a capacidade
cresceu 15% entre 2010 e 2016 e a utilização caiu de 95% em 2014 para 73% em 2018. O modelo erra a carga
total mais do que o passeio aleatório, e as importações líquidas de diesel de 2016 a 2020 saem entre 40% e
60% do realizado. A Refmat responde por um quarto a metade do excesso de 2016 a 2025: a capacidade nominal dela
passou de 280 para 377 mil b/d em 2013, e a carga não acompanhou. O PDE 2035, que a projeção usa,
dá 289.

**Os rendimentos fixos servem para o diesel e não para a nafta e a gasolina.** Com a carga certa, a
produção de diesel erra 2% a 3%. A de gasolina erra 8% a 16% para menos e a de nafta, 41% a 55% para mais.
O padrão é o de refinarias que passaram nafta para a gasolina quando a demanda dela subiu: somadas, as duas erram
6% desde 2010 e 4% desde 2012.

**Uma regra de utilização ajuda pouco** (`docs/estimacao/utilizacao_refino.md`). Com a demanda sobre a
capacidade, o erro médio por origem móvel cai de 9,1% para 7,7% com coeficientes só do passado e para 6,6%
com a amostra toda. O ganho sobre o passeio aleatório é significativo a cinco anos (RMSE relativo de
0,84, com poucas previsões, que se sobrepõem), e não a um ano (0,90; p = 0,30). Mas o coeficiente só aparece depois de 2014: estimado
até 2012 é 0,11, e com a amostra toda, 0,44. Quem estivesse em 2010 não teria visto a queda. O preço do
diesel na refinaria sobre a importação acrescenta quase nada. A regra **não foi incluída** na
projeção, que segue o fator de utilização do PDE.

**Na rodada integrada**, a carga é a mesma, porque não depende da demanda, e os erros da demanda somam-se
aos do refino: a importação líquida de diesel erra 88 mil b/d desde 2010 e 86 desde 2012 (eram 123 e 209 com o diesel antigo). O consumo
coberto erra 1,3% desde 2010.

Escolhas de medida:

- **Combustível de bordo.** Até 2018 a ANP separa a exportação para navios e aeronaves
  estrangeiros; aqui ela está somada ao óleo combustível e ao QAV, como a ANP publica desde 2019.
- **Refinarias novas.** A Rnest entra com os rendimentos de 2016 e a Ssoil com os de 2025, que são dado
  de projeto e não previsão. A capacidade da Rnest é limitada pela licença ambiental (70 mil b/d até 2015
  e 100 depois), e não pelos 115 nominais.
- **Potiguar.** Em 2010 a ANP registra derivados que somam só 41% da carga. O valor deles não paga o
  petróleo e o modelo fecharia a refinaria; ela foi marcada para operar sempre.
- **Dias do ano.** A carga e a produção de petróleo em mil b/d passaram a usar 366 dias nos anos
  bissextos, o que mudou os resultados das etapas anteriores em no máximo 0,3 ponto percentual.

## Petróleo e gás (etapa 5.3)

O HSM-BR não prevê a produção do zero: leva o nível do ano base adiante com o crescimento do PDE e aplica
a resposta ao Brent às classes que ainda dependem de investimento. Com o PDE 2035, o teste seria circular.
Por isso a referência é a edição que existia em cada ano base: o **PDE 2019**, que começa em 2010, e o **PDE
2021**, que começa em 2012 (`config/rodadas/retro2010_ep.yaml`). Nenhuma equação muda. Os números estão em
`docs/comparacao/retro2010_ep.md` e `retro2012_ep.md`.

| erro médio | desde 2010: modelo | sem resposta ao preço | passeio aleatório | desde 2012: modelo | sem resposta ao preço | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| petróleo, no horizonte do PDE | 53,7% | 53,5% | 13,8% | 39,3% | 42,6% | 19,9% |
| petróleo, até 2025 | 56,6% | 63,5% | 24,6% | 47,7% | 54,1% | 27,0% |
| gás disponível, até 2025 | 39,1% | 46,5% | 36,5% | 93,3% | 102,2% | 17,3% |

**O erro é da referência, não da equação.** O PDE 2019 previa 5,1 milhões de b/d em 2019; saíram 2,8. O
Brent ficou bem abaixo do que o PDE supunha a partir de 2015, e a resposta ao preço corrige na direção certa,
mas pouco: de 5,5 para 5,0 milhões de b/d em 2022, contra 3,0 realizados.

**Em todas as edições até a de 2027 o petróleo saiu acima do realizado** (`docs/estimacao/referencia_pde.md`).
Usado como o modelo usa, o PDE erra 31% em média, contra 16% do passeio aleatório e 6% da tendência dos dez
anos anteriores. A cinco anos o RMSE é 1,6 vez o do passeio aleatório (p = 0,07) e 5,3 vezes o do AR(1)
(p = 0,01), com nove previsões. **As edições que começam de 2020 em diante erram bem menos**: até 10% a três
anos e 3% na única que já tem cinco.

**No gás o excesso é maior e tem outra causa.** Para 2021, o PDE 2021 errou a produção bruta (236 milhões de
m³/d contra 134) e também a parte que chega ao mercado: previa 70% e foram 41%, porque a reinjeção cresceu.
Em 2025 foram 33%. O gás disponível cresceu pouco desde 2013 (de 52 para 60), e as edições de 2020 a 2027
erraram de 22% a 66% para mais em cinco anos. As que começam de 2020 em diante erram até 16% a três anos, para
os dois lados.

**O que muda na projeção: nada, por ora.** Um desconto estimado nas edições passadas levaria o petróleo de
2030 de 4,9 para 4,2 milhões de b/d, abaixo da média de janeiro a outubro de 2026 (4,4), que está 2% acima
da projeção para o ano. O desconto histórico já não serve para o petróleo. Mas um ano de acerto diz pouco: as
edições antigas também erravam só 5% a um ano. **O gás é o ponto fraco**: a projeção sobe 73% até 2030 (de 60
para 104 milhões de m³/d), e com o desconto das edições recentes subiria 21%. Até outubro de 2026 está 4%
abaixo.

**Na rodada integrada**, o petróleo a mais vira exportação: a exportação líquida erra 1,5 milhão de b/d desde
2010, contra 0,16 com a produção realizada. O consumo quase não sente: o setor energético vai de 8,8% para
10,8%, e o consumo coberto fica em 1,3%.

Escolhas de medida:

- **Brent.** O do PDE está em dólares constantes; foi levado a dólares de cada ano pelo índice de preços dos
  EUA realizado, para a razão com o Brent nominal não misturar inflação.
- **Gás por classe.** As edições de 2019 e 2021 só dão o gás líquido no total; ele foi repartido como o bruto.
- **Escala.** Como na projeção, o PDE entra só como taxa de crescimento sobre o nível da ANP. No gás de 2010
  isso esconde um erro que já estava no primeiro ano: o PDE 2019 previa 58 milhões de m³/d e foram 35.
- **Classes.** O que era contingente vira reserva quando o campo é declarado comercial, então o erro por classe
  não diz qual tipo de projeto atrasou. Nas edições de 2024 a 2027 a reserva sozinha já passava do realizado
  no último ano.

## Despacho (etapa 5.3)

O EMM-BR foi calibrado em 2010 e em 2012 (ONS) e rodado até 2025 com a carga, a capacidade, a afluência e o
custo do combustível realizados. Só saiu o piso das térmicas inflexíveis, que é de uma lei de 2021. O teste
achou quatro problemas e mudou a projeção.

**O que estava errado.** Mesmo conhecendo a chuva e a carga, a versão anterior errava a geração hidráulica tanto
quanto o passeio aleatório:

1. **Água demais.** O modelo usava toda a energia afluente bruta. De 2013 a 2025, entre 12% (Sul) e 31%
   (Nordeste) dela não virou geração nem armazenamento: verteu ou passou por usinas a fio d'água sem
   poder ser usada.
2. **Piso térmico alto demais.** As térmicas não podiam gerar menos que no ano base. De 2022 a 2024 elas
   geraram menos que em 2012.
3. **Afluência padrão otimista.** De 2013 a 2025 a realizada ficou em média em 86% da média de longo termo
   (MLT), e só em 2013 e 2023 chegou a 100%.
4. **Reservatórios que nunca baixam.** A ELE-3 exige terminar o ano no nível em que ele começou. O SIN foi de
   168 GW mês no fim de 2011 para 63 no fim de 2014; o modelo não consegue fazer isso.

**Atualização de 24/12/2026: os quatro foram tratados.** A versão abaixo é a segunda; a primeira só tinha os três primeiros.
O que entrou depois:

- **ELE-10, valor da água:** no lugar da devolução do reservatório, a água guardada vale o que o CMO costumava ser naquele nível.
- **ELE-4, piso:** o que o ONS registra fora da ordem de mérito, em média de três anos, no lugar do menor valor do mês.
- **ELE-11, degraus:** até quatro custos para o gás de cada subsistema, pelo CVU de cada usina.

| por origem móvel, erro médio | hidráulica | térmicas |
|---|---:|---:|
| passeio aleatório | 6,3% | 61,5% |
| versão de origem | 6,7% | 65,8% |
| primeira correção | 4,1% | 38,6% |
| **projeção** | **2,8%** | **19,9%** |

- A cinco anos, o RMSE das térmicas é 0,32 do passeio aleatório (p = 0,01); era 0,50.
- As três peças funcionam juntas: sozinhas, reduzem o erro das térmicas a 34% (piso), 31% (água) ou nada (degraus).
- O modelo agora acompanha o esvaziamento de 2012 a 2014. Ainda gera térmica demais em 2025: 9,3 GW médios partindo de 2010, contra 5,5.
- **Nem tudo melhora.** Na rodada completa desde 2010, em que a carga sai do modelo, a demanda de gás passa a errar 7,8%, contra 17,3%;
  desde 2012, piora de 9,1% para 13,1%.
- As peças foram escolhidas olhando esses anos. Os parâmetros de cada partida só usam o passado, com uma exceção: de 2010 a 2012,
  a potência das usinas a gás é a de 2013.

A seguir, o registro da primeira correção.

**O que mudou na projeção** (24/12/2026). Os três primeiros foram tratados; o quarto, não:

- **ELE-8, água não usada:** a afluência perde, em cada subsistema, a mediana da parcela não usada nos cinco
  anos até o ano base.
- **ELE-4, piso térmico:** o menor valor de cada mês nos mesmos cinco anos.
- **ELE-9, afluência padrão:** a MLT vezes a razão média desde 2013. A MLT virou cenário (`hidrologia: mlt`).
  O teste não diz se a seca é um ciclo ou uma mudança permanente.
- O ano base continua com a água e o piso observados, e o ano seguinte parte sempre do nível observado dos
  reservatórios.

**Por origem móvel, o ganho é claro** (15 partidas, parâmetros só do passado; `docs/estimacao/despacho.md`):

| versão | hidráulica, erro médio | térmicas, erro médio | hidráulica, 5 anos: RMSE relativo ao passeio aleatório | térmicas, 5 anos |
|---|---:|---:|---:|---:|
| passeio aleatório | 6,3% | 61,5% | 1 | 1 |
| anterior | 6,7% | 65,8% | 1,52 (p = 0,08) | 0,97 (p = 0,77) |
| só a água não usada | 6,9% | 70,8% | 1,27 (p = 0,38) | 0,79 (p = 0,44) |
| projeção (água e piso) | 4,1% | 38,6% | 0,64 (p = 0,02) | 0,50 (p = 0,06) |

- As duas correções funcionam juntas; o desconto da água sozinho não ajuda.
- A comparação favorece o modelo, que conhece a afluência e a carga futuras. A um ano ele não bate o passeio
  aleatório (1,20 na hidráulica; 0,95 nas térmicas).
- As correções foram escolhidas olhando esses mesmos anos. Os parâmetros só usam o passado; a escolha, não.

**Partindo só de 2010 ou de 2012, o ganho não aparece** (`docs/comparacao/retro2010_eletricidade.md` e
`retro2012_eletricidade.md`). Com as renováveis observadas:

| erro médio | desde 2010 | com os reservatórios observados | passeio aleatório | desde 2012 | com os reservatórios observados | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| hidráulica | 5,6% | 3,3% | 5,2% | 5,6% | 5,1% | 8,0% |
| gás, carvão e óleo | 37,7% | 24,3% | 49,9% | 36,2% | 33,6% | 39,4% |

O modelo agora gera térmica demais nos anos em que o ONS esvaziou os reservatórios (13,6 GW médios em 2012, contra
5,2) e em 2024 e 2025 (cerca de 10 contra 5). Com o nível observado o erro cai: **o que falta é a regra dos
reservatórios.**

**O efeito na projeção** (`docs/estimacao/despacho_projecao.md`):

| | 2030, antes | 2030, agora | 2035, antes | 2035, agora |
|---|---:|---:|---:|---:|
| água vertida e corte, GW médios | 24,3 | 0,0 | 15,5 | 0,0 |
| CMO, R$ de 2025/MWh | 0 | 608 | 0 | 888 |
| geração a gás, GW médios | 9,9 | 7,3 | 9,9 | 12,1 |
| demanda de gás, milhões de m³/d | 92,0 | 88,8 | 104,1 | 121,7 |
| GNL importado, milhões de m³/d | 11,1 | 7,9 | 7,8 | 25,4 |

Números refeitos em 24/12/2026, depois de corrigir Angra 3, que a projeção contava duas vezes a partir de 2033.

- O CMO zero escondia que a expansão do PDE, com a chuva dos últimos treze anos, não sobra. A ECP agora tem
  um sinal, ainda grosseiro, para investir. Com a afluência na MLT o CMO continua zero em 2030 e vai a R$ 638 em 2035.
- **O nível do CMO não era confiável** (com o valor da água, dá R$ 27 em 2030). O PDE projeta de R$ 12 a 47/MWh em 2026 e 2030 (figura 3-28). O modelo é
  determinístico, repete a mesma chuva todo ano e não pode usar o estoque dos reservatórios, então o CMO salta
  de zero para o custo de uma térmica. Serve como sinal de aperto, não como preço.
- **Em 2049 e 2050 falta gás na fase 4** (12 e 22 milhões de m³/d): a demanda passa do limite de regaseificação do PDE,
  que fica parado depois de 2035. É limite da extrapolação, não previsão de escassez.

Escolhas de medida:

- **Quebras na origem.** O balanço do ONS inclui as usinas pequenas desde 2021 e a geração distribuída desde
  2023. A carga e a biomassa ou a solar sobem juntas; por isso a leitura principal é a versão com as
  renováveis observadas. Na versão com a capacidade, 2024 e 2025 têm a carga com geração distribuída e
  a solar sem ela, e aparece déficit.
- **Solar.** Não existia em 2010 e 2012: entra com o perfil de 2018 e o nível observado, como as refinarias
  novas.
- **Meta de armazenamento.** Com os reservatórios observados a ELE-3 pode ser impossível de cumprir. A falta
  agora custa o dobro do déficit em vez de tornar o problema inviável.
- **Revisões.** O ONS revisou a afluência de 2025 em dezembro de 2026 (menos de 1% no SE, 10% no NE); a
  projeção foi recalibrada com a versão nova.

## Balanço de gás (etapa 5.3)

O NGMM-BR foi calibrado em 2010 e 2012. O BEN e a ANP fecham: a demanda pela oferta e pela soma dos usos difere
no máximo 1,2 milhão de m³/d. Os números estão em `docs/comparacao/retro2010_gas.md` e `retro2012_gas.md`.

| erro médio | gás isolado, desde 2010 | completa, desde 2010 | passeio aleatório | gás isolado, desde 2012 | completa, desde 2012 | passeio aleatório |
|---|---:|---:|---:|---:|---:|---:|
| demanda do mercado | – | 17,3% | 21,5% | – | 9,1% | 13,9% |
| demanda térmica | – | 45,0% | 48,3% | – | 27,8% | 35,4% |
| oferta nacional | 4,4% | 4,4% | 39,4% | 1,6% | 1,6% | 17,1% |
| importação total | 6,8% | 38,2% | 30,8% | 2,5% | 24,9% | 35,6% |

- **Isolado, o total fecha e a origem não.** A fração absorvida nas UPGNs mudou pouco (de 17% a 23%), e a
  importação total erra 7%. Mas o modelo esgota o gasoduto antes de trazer GNL, e a Bolívia passou a
  entregar menos que o contrato desde 2016: em 2025 o modelo dá 17,8 milhões de m³/d por gasoduto e
  nenhum GNL, contra 10,8 e 6,1.
- **Na rodada completa, o erro vem do despacho.** As correções da seção anterior melhoram o teste desde 2012 (a
  importação errava 31,2%) e pioram o de 2010 (errava 32,5%), pela térmica a mais de 2012 e 2013. A carga
  também ajuda: o consumo de eletricidade do modelo é baixo, e a carga fica 6,4% abaixo na média desde
  2010 (12% em 2025, parte pelas quebras do ONS).
- **Com o E&P do modelo, o país para de importar** entre 2019 e 2022. É o gás a mais que o PDE previa.
- **O consumo final quase não sente:** o consumo coberto fica em 1,4%.

**O gás por MWh foi corrigido na projeção.** Desde 2015 as térmicas de serviço público consumiram de 4,5 a 4,9
milhões de m³/d por GW médio de geração a gás (BEN sobre ONS). A projeção partia de 12 milhões de m³/d para 4,3 GW
médios em 2025, o número do PDE, ou 2,8: exigiria uma eficiência de 75%, contra 44% com os dados do BEN.
Desde 24/12/2026 ela parte dos 20,6 do BEN, com a mesma demanda total em 2025.

## Limites

- As elasticidades da projeção foram estimadas com dados até 2025, então o teste é dentro da
  amostra delas. Mesmo assim os erros aparecem, o que aponta para a forma das equações e para
  as tendências, mais do que para os coeficientes.
- A saturação da posse de veículos é estimada com dados só do Brasil (2003–2025), longe da
  saturação; a curva de longo prazo é pouco precisa. Os eletrificados contam pela metade na
  frota Otto (hipótese).
- A quilometragem por idade é uma curva de referência nacional, fixa no tempo; as motos não
  entram na frota Otto, e o consumo delas é atribuído aos carros.
- Em 2010 houve redução temporária do anidro para 20% (fevereiro a abril). O ano base usa a
  média do ano (23,75%).

## O que fazer com isso

Pendências da demanda, deixadas para depois das camadas de preços e de oferta:

1. ~~Reestimar a escolha dos flex (FLEXSHR) com 2010–2025 e uma série de frota única~~ e
   ~~pôr a motorização numa frota explícita~~ (feito, acima). A quebra de 2011 na
   escolha do etanol foi em grande parte tratada (acima). A eficiência por safra foi testada e
   não melhora a previsão; ficou como entrada de cenário. Falta a divisão regional do hidratado.
2. ~~Mover a indústria por segmento do BEN com produção física, como o IDM~~ (feito, acima).
   Faltam um motor melhor para "outros" e um índice próprio para a pelotização.
3. ~~Rever os motores do setor energético~~ (feito, acima). Falta explicar a queda do gás e dos
   derivados no refino, que pede dados por refinaria; tendência extrapolada não resolve.
4. ~~Trocar a tendência da eletricidade das casas e do comércio por estoques~~ (feito, acima).
   ~~Uma regra para a lenha e o GLP das casas~~ (feito, acima). Faltam um motor para os prédios
   públicos e para a agropecuária, a expansão da rede de gás e o efeito da temperatura.

Pendências dos preços (etapa 5.2):

1. Somar o custo do biodiesel à PRC-3. Muda pouco a projeção, em que a mistura fica em 15%.
2. Separar os tributos federais (Cide e PIS/Cofins) do preço na refinaria, para estimar o repasse sem eles.
3. Rever a elasticidade da oferta de etanol, que é da literatura e se refere ao preço ao produtor.

Pendências do refino (etapa 5.3):

1. ~~Deixar as refinarias passarem nafta para a gasolina~~ (feito, abaixo). ~~Mais de um modo de operação~~ (feito em
   26/12/2026: QAV pela demanda e unidades novas; escolher pelo preço piorou, `estimacao/modos_refino.md`).
2. Um motivo para a refinaria rodar abaixo do máximo: custo operacional ou a regra da demanda sobre a
   capacidade.

Pendências do petróleo e do gás (etapa 5.3):

1. ~~Separar no E&P a produção bruta de gás da parte que chega ao mercado, com a reinjeção explícita~~ (feito em
   26/12/2026: `rastreabilidade/hsm.md`, nota h). A previsão do gás disponível não melhora nem piora.

Pendências do despacho e do balanço de gás (etapa 5.3):

1. ~~Levar à projeção a água não usada, o piso térmico mínimo, a afluência recente e o gás térmico do BEN~~
   (feito, acima).
2. ~~Um valor para a água guardada, no lugar da meta fixa da ELE-3~~ (feito em 24/12/2026).
3. Estender depois de 2035 o limite de regaseificação e a expansão, que hoje são extrapolação.
4. Um limite para o gasoduto que acompanhe a produção da Bolívia (o PDE 2035 já o reduz na projeção).

### Estacionamento

Ideias fora da fila, que só voltam por decisão explícita:

- Faixa de incerteza para a produção de petróleo e gás, tirada dos erros de previsões passadas (estacionada em
  26/12/2026). A incerteza da produção segue representada por cenários, como `cenario_recursos` e `cenario_reinjecao`.

## Fechamento da fase 5 (25/12/2026)

Três regras entraram por último: a divisão regional do ciclo Otto, o segmento industrial "outros" pelo PIB
(`docs/estimacao/demandas_fase5.md`) e a nafta que passa para a gasolina (`docs/estimacao/troca_gasolina.md`).

| erro médio, sem tendência | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| agregados dentro de 3% | 1 de 6 | 1 de 6 | 4 de 6 | 3 de 6 |
| setores e regiões dentro de 10% | 15 de 24 | 17 de 24 | 15 de 24 | 16 de 24 |
| eletricidade | 5,7% | 3,9% | 3,0% | 1,5% |
| gás natural | 5,5% | 6,5% | 6,1% | 6,8% |
| derivados de petróleo | 3,1% | 3,4% | 3,0% | 3,3% |
| indústria, total | 1,1% | 2,0% | 1,4% | 3,1% |
| indústria, "outros" | 22,6% | 4,8% | 18,7% | 5,2% |
| gasolina C, Nordeste | 12,3% | 5,8% | 4,8% | 8,2% |
| produção de gasolina A, com a carga certa | 16,4% | 6,6% | 8,3% | 8,5% |
| produção de nafta, com a carga certa | 55,1% | 12,7% | 40,7% | 42,1% |

- **O portão continua não cumprido.** O consumo total erra 1,4% desde 2010 e 1,2% desde 2012.
- **O ganho não é geral.** A eletricidade, a gasolina do Norte e do Nordeste e o refino desde 2010 melhoram. O
  gás, os derivados e o total da indústria pioram: "outros" baixo demais compensava o excesso dos demais
  segmentos. Desde 2012 a nafta não melhora, porque o refino daquele ano já produzia muito mais gasolina.
- **Uma tendência geral não resolve.** Foi testada de novo, amortecida e com os parâmetros escolhidos só com
  dados até 2010: baixaria o erro de 2010 em diante em 2%. A fase 5 segue sem tendência
  (`docs/estimacao/macro.md`).
- **O que segue fora da tolerância desde 2010:** etanol do Norte, do Nordeste, do Centro-Oeste e do Sul; diesel
  do Centro-Oeste; gasolina do Sudeste; gás e eletricidade no transporte. Nos agregados, eletricidade, gás,
  derivados, biomassa e carvão.
- **O que faria diferença** pede dado novo: atividade regional para o diesel (feito em 26/12, abaixo), consumo próprio
  por refinaria, temperatura e expansão da rede de gás. Acertar o passado escolhendo regra caso a caso não melhoraria a
  previsão.

## Pendências revistas (26/12/2026)

**Diesel por região (TDM-11, entrou).** A parcela de cada região anda com a área plantada e o PIB dela, com os pesos que o
modelo já usava. O total do país não muda. Medidas e ressalvas em `estimacao/diesel_regional.md`.

| diesel B, erro médio | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| Centro-Oeste | 19,0% | 7,6% | 10,9% | 6,3% |
| Sudeste | 3,9% | 4,2% | 6,4% | 3,4% |
| Sul | 8,8% | 8,0% | 7,1% | 5,8% |
| Nordeste | 8,1% | 11,8% | 4,4% | 6,0% |
| Norte | 8,3% | 7,2% | 5,2% | 13,4% |
| setores e regiões dentro de 10% | 17 de 24 | 17 de 24 | 16 de 24 | 16 de 24 |

- **O portão não muda.** O Centro-Oeste entra nos dois anos; desde 2010 sai o Nordeste, e desde 2012, o Norte.
- Parte do erro do Nordeste e do Sul é do nível nacional, 5% baixo desde 2010, que antes o Sudeste compensava.

**Testadas e recusadas:** a constante média por região na escolha do etanol e a tendência das parcelas das fontes na
indústria (mesmo arquivo).

**Já estavam feitas** e continuavam na lista do plano: a posse de equipamentos nas casas e o valor da água guardada, que
deixa os reservatórios baixarem de um ano para o outro.

## Eletricidade (26/12/2026)

Sem tendência, a eletricidade saía 6,9% abaixo do BEN em 2025, partindo de 2010: 3,9 milhões de tep. Por setor, em mil tep:
indústria 1.364 (quase tudo no segmento "outros"), casas 1.159, campo 492, prédios públicos 481, setor energético 410.

**Entrou:** a elasticidade de longo prazo dos prédios públicos, estimada em níveis (0,99) no lugar da de variações anuais
(0,50).

| erro médio | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| eletricidade | 3,9% | 3,6% | 1,5% | 1,3% |
| prédios públicos, eletricidade | 10,5% | 6,0% | 7,9% | 5,7% |
| setor público, total | 5,3% | 3,1% | 6,7% | 4,9% |

**Testados e recusados** (`estimacao/eletricidade_setores.md`): temperatura e conta de luz nas casas e no comércio; outros
motores no campo e no segmento industrial "outros".

**Sem explicação ainda:** o salto das casas de 2023 a 2025 e o de "outros" desde 2021. Os dois são recentes. A projeção
parte de 2025 e já os traz no nível; o que não se sabe é se o ritmo continua.


## Eletricidade das casas (27/12/2026)

**Entraram:** o calor, por grau-dia, com efeito que cresce no tempo (DEM-15), e a energia solar usada na própria casa, que o BEN soma e o
medidor não vê (DEM-16). O teste com a temperatura média do país, da véspera, era fraco demais para achar o efeito; com 27
estados e meses ele é claro (`estimacao/calor_solar_casas.md`).

| erro médio | 2010, antes | 2010, agora | 2012, antes | 2012, agora |
|---|---:|---:|---:|---:|
| eletricidade das casas | 2,5% | 1,3% | 2,6% | 1,4% |
| eletricidade das casas, em 2025 | −7,2% | −2,5% | −8,7% | −2,3% |
| casas, todas as fontes | 3,1% | 2,0% | 2,1% | 1,4% |
| eletricidade, total | 3,6% | 3,8% | 1,3% | 1,0% |
| eletricidade, total, em 2025 | −6,1% | −4,8% | −3,7% | −1,9% |

- **O portão não muda.** Desde 2010, o erro médio da eletricidade total sobe um pouco: as casas acima do BEN no meio do período compensavam
  os outros setores.
- O teste usa o clima e os telhados solares observados. Com clima médio, o ganho é menor.
- **Sem explicação ainda:** a indústria "outros" desde 2021 e cerca de 2% das casas.

## Partindo de 2015 (27/12/2026)

`python scripts/calibrar_retro.py --ano-base 2015` e `scripts/comparar_retro.py --ano-base 2015`; tabelas em `comparacao/retro2015.md`.

| erro médio, sem tendência | 2010 | 2012 | 2015 |
|---|---:|---:|---:|
| eletricidade | 3,8% | 1,0% | 0,7% |
| derivados de petróleo | 3,4% | 3,3% | 2,6% |
| biomassa | 3,9% | 2,0% | 3,3% |
| carvão e outros | 6,1% | 5,3% | 3,6% |
| gás natural | 6,5% | 6,8% | 8,6% |
| consumo coberto, total | 1,3% | 1,2% | 1,7% |
| agregados dentro de 3% | 1 de 6 | 3 de 6 | 3 de 6 |
| setores e regiões dentro de 10% | 17 de 24 | 16 de 24 | 20 de 24 |

- **O portão também não é cumprido.** Faltam biomassa e carvão, por pouco, e o gás. Nos detalhes, ficam fora o etanol do Norte, do Nordeste e do Sul e
  o gás e a eletricidade no transporte.
- **Não é prova de que o modelo melhorou:** são 10 anos de projeção, e não 15, e as elasticidades usam a amostra toda nos três casos.
- O gás e o total pioram: o setor energético e a indústria, em recessão em 2015, saem altos demais.

## Indústria "outros" (27/12/2026)

O segmento sobe de 44,9 TWh em 2018 para 65,1 em 2025 no BEN. Nos dados da EPE por ramo (CNAE; energia da rede), os mesmos ramos sobem de 42,7 para 47,6.

| 2018 a 2025, TWh | variação |
|---|---:|
| "outros" no BEN | +20,2 |
| compra da rede, EPE (madeira, plástico, metal, veículos, máquinas etc.) | +4,9 |
| geração própria (BEN, tabela II.2: 1,3 para 5,0, quase tudo solar) | +3,7 |
| sem correspondência nas duas fontes | +11,6 |

- **O sem correspondência aparece quase todo em 2022.** Na mesma época, a diferença entre o BEN e a EPE cai 8,7 TWh em metalurgia, mineração e minerais não
  metálicos. Parece consumo que o BEN passou a pôr em "outros". É inferência: não achei nota da EPE que o diga.
- **O motor não está errado no período recente:** de 2020 a 2025, a compra da rede desses ramos sobe 17,6% e o PIB, 18,1%. Desde 2012, porém, ela sobe só 6%,
  contra 15% do PIB.
- **Nada muda no modelo.** Trocar o motor para acertar "outros" ajustaria o modelo a uma mudança de classificação.
- Fontes: dados abertos de consumo mensal da EPE; BEN 2019, 2023, 2025 e 2026, anexo II.
