# NEMS-BR e WEPS

Reprodução do NEMS da EIA aplicada ao Brasil (NEMS-BR, nome provisório) e do WEPS, sobre um
núcleo comum em Python. Plano completo: documento "Plano de reprodução do NEMS e do WEPS".

O projeto não usa nenhum dado nem software pago.

**WEPS, etapa W1 (trilha internacional).** O caso de referência do IEO2023 roda sobre o
núcleo comum: GLAM com PIB exógeno, módulos residencial e comercial portados do WEPS e o
critério de convergência do WEPS. Portão: ponto fixo do IEO2023 (`docs/weps.md`,
`docs/comparacao/weps_ponto_fixo.md`).

**WEPS, etapa W2.** O WHAM, a oferta mundial de petróleo e gás da EIA, roda em código aberto
(Pyomo e HiGHS), com o Brent dado de fora. A produção mundial de petróleo fica a até 3% da do IEO2023
nos três casos de preço. Os tetos fictícios de produção do gás e do Brasil deram lugar a dados do GECF e do
próprio NEMS-BR; por região, a diferença média é de 7,8% no petróleo e 7,2% no gás
(`docs/comparacao/weps_wham.md`). Na rodada `weps_w2_brasil`, a produção de petróleo e gás do Brasil
sai do próprio NEMS-BR (`docs/comparacao/weps_wham_brasil.md`). A rodada `nems_weps` junta os dois
modelos, nos dois sentidos (`docs/comparacao/nems_weps.md`), e a `nems_weps_brent` também acha o Brent pela
capacidade da Opep do Oriente Médio (`docs/comparacao/brent_endogeno.md`).
Nessas rodadas, o Brasil é uma região própria, que sai inteira do NEMS-BR, e o balanço de energia do mundo é ele mais 15 regiões. O desenho está em
`docs/weps_brasil.md`, e a tabela de
definições, em `docs/comparacao/fronteira_brasil.md`.

**Situação do NEMS-BR: fase 5 encerrada, com o portão do teste retroativo não cumprido.** Todos os módulos previstos rodam sem o PDE. No teste, que
desde 27/12/2026 parte de 2015 (antes, de 2010), o consumo total erra 1,7%; 3 de 6 agregados ficam dentro de 3% e 20 de 24 setores e regiões, dentro de 10%
(`docs/retro.md`).

**Fase 5, hidrogênio e captura de CO2.** O HMM-BR escolhe entre reforma do gás, reforma com captura e eletrólise; o CCATS-BR captura CO2 do etanol, do hidrogênio e da
siderurgia quando o preço de carbono paga. Na referência, só entra o projeto em obra de Lucas do Rio Verde; a captura mais barata, a do etanol, custa US$ 71 por tonelada
(`docs/rastreabilidade/hmm_ccats.md`, `docs/estimacao/hidrogenio_ccs.md`).

**Fase 5, expansão elétrica.** A ECP-BR escolhe a cada ano
a capacidade nova por fonte, ao menor custo de investimento e operação, com atendimento da ponta, no lugar da expansão do
PDE 2035 (`config/rodadas/fase5.yaml`). Com o PIB da tendência, os leilões de capacidade de 2026 cobrem a potência até 2036, e até 2035 entram só
5,2 GW de eólica e 3,9 de biomassa, sem gás novo; no PDE são 13,6 de eólica e 11,7 de gás. Em 2050 são 55 GW de eólica e 43 de bateria. Limites conhecidos: o modelo resolve um ano de cada vez e não vê a hora do dia;
os números de 2040 e 2050 são os mais frágeis (`docs/rastreabilidade/ecp.md`, `docs/comparacao/pde2035_expansao.md`).

**Fase 5, macro e demandas.** O MAM-BR dá o PIB pela população de 15 a 64 anos e pela produtividade média desde 2000: 1,3% ao ano até 2035 e 0,6%
depois, contra 2,8% e 3,0% da trajetória do PDE, que virou o cenário alto. Os setores somam o PIB, e petróleo, refino e eletricidade vêm da própria
rodada. As demandas não têm mais a tendência ajustada ao PDE. No teste desde 2010, a regra do PIB erra 9,2%, contra 14,2% do PDE da época
(`docs/rastreabilidade/mam.md`, `docs/estimacao/macro.md`). O petróleo desloca o PIB fora da referência (`volta_ao_pib`, `docs/estimacao/volta_ao_pib.md`), e o câmbio real é um cenário (`cenario_cambio`, `docs/estimacao/cambio.md`).

**Fase 5, petróleo e gás.** A produção parte da medida pela ANP em 2026, segue até 2029 a previsão que as empresas entregam à agência e, depois,
uma fração fixa das reservas totais, que crescem com a entrada média desde 2001: 4,4 milhões de barris por dia em 2035 e 4,0 em 2050 (PDE: 4,8 em 2035).
O que entra nas reservas decide 2050: de 2,7 a 5,3 milhões entre os cenários baixo e alto. No teste desde 2010, a regra erra 6,9%, contra 25,4% do PDE da
época e 6,6% da tendência simples (`docs/rastreabilidade/hsm.md`, `docs/estimacao/petroleo_reservas.md`).

**Fase 5, modos de operação do refino.** A produção de QAV segue a demanda dele, trocando volume com o diesel e a nafta, e o Boaventura e o
Trem 2 da Rnest convertem óleo combustível em diesel e QAV desde 2030, quando compensa: 24 mil barris por dia a menos de diesel importado. Deixar
o modelo escolher o perfil pelo preço foi testado contra a história e piorou (`docs/estimacao/modos_refino.md`).

**Destino do gás.** O E&P separa o gás produzido em reinjeção, uso nas plataformas, queima e mercado. Pela previsão das empresas à ANP, a
produção vai de 209 a 249 milhões de m³ por dia entre 2026 e 2029, e a parcela reinjetada, de 57% a 63%: o mercado fica com os mesmos 66
(`docs/rastreabilidade/hsm.md`, nota h). O cenário `cenario_reinjecao: parada` mantém os 57%.

**Fase 5, balanço de gás.** A importação da Bolívia segue o que sobra lá, pela projeção da YPFB, e acaba em 2032; Raia (2028) e Sergipe Águas Profundas
(2030) entram à parte. Com os dois no prazo, o gás nacional cobre a média do ano e sobra; sem eles, entram 20 milhões de m³ por dia de GNL em 2035
(`docs/rastreabilidade/ngmm.md`, `docs/estimacao/oferta_gas.md`).

**Fase 5, renováveis e diesel.** O RFM-BR projeta a geração distribuída até 2050 pela difusão e pelo retorno, a partir do cadastro da ANEEL (85 GW em 2035 e
105 em 2050; o PDE para em 78 em 2035), põe degraus de custo no recurso eólico e solar e faz o investimento cair com o tempo (`docs/rastreabilidade/rfm.md`). O diesel deixou de seguir o PDE: segue a
agropecuária, os serviços e o comércio, com a parcela das rodovias constante (`docs/estimacao/diesel_caminhoes.md`).

**Fase 5, carros eletrificados.** As vendas de elétricos e híbridos plug-in partem das observadas no Brasil (14,6% em 2026) e seguem o ritmo médio de 32 países, com
desvio pelo preço da gasolina: 68% das vendas em 2035, de 45% a 77% entre os ritmos lento e rápido (`docs/estimacao/eletrificados.md`). A frota dá a eletricidade que eles consomem.

**O PDE é comparação, e não alvo.** Na fase 5, saiu do PIB, da população, dos setores, das demandas, da produção de petróleo e gás e do balanço de gás e da razão entre carga e consumo. A ponta do sistema vem da carga por hora do ONS (`docs/estimacao/ponta.md`). As usinas contratadas vêm da ANEEL, do ONS e dos leilões (`docs/estimacao/contratadas.md`). O refino segue a ANP e o plano de negócios da Petrobras (`docs/estimacao/refino.md`). A oferta de etanol segue o preço (`docs/estimacao/etanol.md`). A parcela das rodovias na carga fica constante (`docs/estimacao/diesel_caminhoes.md`), e os custos e ritmos da expansão elétrica vêm dos leilões, da IRENA e da ANEEL (`docs/estimacao/custos_eletricos.md`). As emissões fugitivas vêm do inventário nacional, e a população, do IBGE. **Nenhum número do PDE entra no resultado:** `scripts/auditar_pde.py` altera o PDE, refaz as calibrações e lista o que mudou, e `tests/test_fase5_sem_pde.py` estraga essa lista e exige que a rodada fique igual. A exceção é de propósito: os cenários `cenario_pib: alto` e `ferrovia: pde`. A fase 4 continua a reproduzi-lo.

**Fase 5, emissões.** O EPM-BR contabiliza CO2, metano e óxido nitroso da produção e do uso de energia, por setor e
combustível, com os fatores padrão do IPCC. Aplicados ao BEN, os fatores ficam a menos de 3% do total da EPE entre 2000 e 2025.
Na referência, o total vai de 437 Mt de CO2 equivalente em 2025 a 459 em 2035 (PDE: 516) e 451 em 2050. O preço de carbono é um cenário (`cenario_carbono`, zero na referência),
e a resposta do modelo é um piso (`docs/estimacao/carbono.md`, `docs/rastreabilidade/epm.md`, `docs/comparacao/pde2035_emissoes.md`).

**Fase 5, etapa 3 (teste retroativo da oferta; números da base 2010, anterior à mudança para 2015).** As
demandas setoriais e o TDM-BR, recalibrados no BEN de 2010 e alimentados com os motores
realizados até 2025, reproduzem 2010 e convergem, mas não cumprem o portão do plano: a
divisão regional do etanol hidratado e a do diesel, a lenha das casas e a eletricidade dos prédios
públicos e da agropecuária ainda erram mais de 10%. Os veículos leves passaram a ter estoque por safra e combustível
(emplacamentos da Anfavea desde 1957), e o Otto é frota × intensidade de uso: a motorização
sai da frota, e não mais da referência do PDE. A indústria segue a produção física dos 11
segmentos do BEN, como no IDM, e o bagaço do setor energético, o etanol de cana. Na média desde
2010, o rodoviário total erra 3%, a indústria 1,1%, o setor energético 4% e o consumo coberto
1,0%. A eletricidade das casas passou a seguir também o estoque de eletrodomésticos, e a do
comércio, a área construída: o erro caiu de 10% para 2,5% e de 15% para 3%. O GLP e a
lenha das casas passaram a seguir a população, e a lenha, também a renda: o residencial erra 3%. A escolha dos flex passou a pesar a frota pela quilometragem por idade, a separar os carros
só a etanol e a ter inércia: o erro do etanol caiu de 40% para 4%, com coeficientes que ainda
usam os anos do teste. Com os preços calculados pelo modelo no lugar dos realizados, o consumo
coberto erra o mesmo (0,9%), mas gasolina e etanol erram perto do dobro ou mais, e as equações de preço não
batem o passeio aleatório de forma significativa. No refino, o diesel erra 2% quando a carga é a
realizada, mas a utilização fixa erra a carga total mais do que o passeio aleatório (9% contra
7%). No despacho, o teste mostrou que o modelo usava água
que as usinas não aproveitam, com um piso térmico alto demais; a correção, já na projeção, corta o erro
das térmicas de 66% para 20% por origem móvel, com valor para a água guardada, piso pelo que roda fora do
mérito e custo por usina a gás. Desenho, resultado e próximos passos em
`docs/retro.md`; números em `docs/comparacao/retro2015.md` e, com os outros anos base,
`retro2010.md` e `retro2012.md` (por etapa: `retro<ano>_precos.md`,
`_refino.md`, `_ep.md`, `_eletricidade.md` e `_gas.md`, na mesma pasta).

**Fase 4 concluída (etapa 3b: tarifa de eletricidade).** O EFP-BR forma a tarifa
por classe pelo custo médio: energia existente ao custo de compra das distribuidoras em 2025,
variação do custo variável das térmicas do despacho e anuidade da capacidade nova do PDE
(`docs/rastreabilidade/precos.md`). As demandas de eletricidade respondem à tarifa (Schmidt e
Lima, 2004), e a tarifa responde à carga e ao preço do gás: o laço oferta–demanda–preço da
fase 4 está fechado.

**Fase 4, etapa 3a (preços do gás e dos derivados).** O preço do gás sai da
carteira de suprimento do NGMM-BR (nacional, Bolívia e GNL, indexados ao Brent), com margens e
tributos por segmento; GLP e óleo combustível seguem a paridade de importação do IEM-BR
(`docs/rastreabilidade/precos.md`). As demandas respondem a esses preços com defasagem, em
torno de uma rodada de referência que reproduz o PDE 2035. O consumo de gás das térmicas sai
do despacho do EMM-BR, e o custo variável das térmicas a gás e a óleo segue o preço do
combustível. O despacho passou a ter piso por grupo térmico (geração por usina do ONS),
térmicas a gás inflexíveis novas (Lei 14.182) e biomassa não despachável.

**Fase 4, etapa 2 (demandas setoriais).** Os análogos do RDM, do CDM e do IDM dão o
consumo residencial, comercial, público, agropecuário, industrial, não energético e do setor
energético por grupo de fontes, calibrado no BEN 2025 e movido por domicílios, renda e valor
adicionado, com uma tendência que reproduz o PDE 2035 (`docs/rastreabilidade/demandas.md`).
Essas demandas passam a mover a carga do SIN, a demanda de gás e a de GLP. O PIB é uma entrada
da rodada (`pib_delta`, em pontos percentuais ao ano sobre o PDE).

**Fase 4, etapa 1 (eletricidade).** O EMM-BR despacha o SIN mês a mês em quatro subsistemas,
com energia afluente, armazenamento, térmicas por custo variável, eólica, solar e
intercâmbio; o custo marginal de operação sai do dual do balanço
(`docs/rastreabilidade/emm.md`). As capacidades seguem o PDE 2035, e a hidrologia é uma
entrada da rodada: `recente` (padrão, média desde 2013), `mlt`, `2025` ou um fator sobre a MLT.

**Situação: fase 3 concluída (petróleo e gás).** Ao laço da fase 2 (IEM-BR, preços ao
consumidor, transporte rodoviário e mercado de etanol) somaram-se o HSM-BR, que dá a produção
de petróleo e gás por classe de recurso respondendo ao Brent com defasagem
(`docs/rastreabilidade/hsm.md`), o NGMM-BR, que fecha o balanço de gás natural com gás
nacional, gasoduto e GNL (`docs/rastreabilidade/ngmm.md`), e o LFMM-BR: um problema
linear por ano, em Pyomo com HiGHS, que decide a carga de 13 refinarias, o petróleo nacional e
importado e a importação e exportação de 11 derivados ao menor custo, aos preços do IEM-BR.
O saldo externo de petróleo e derivados passa a sair do refino. Detalhes:
`docs/rastreabilidade/lfmm.md` e a comparação com o PDE 2035 em
`docs/comparacao/pde2035_refino.md`.

Ainda são espelho ou hipótese simples: a rede de gasodutos, os derivados fora do transporte além do GLP (PDE 2035) e, até a fase 4, a macro (PIB e
população do PDE 2035, com o desvio `pib_delta`). As refinarias têm
rendimentos fixos do ano base, então não mudam de perfil como no PDE. O preço de importação é
o FOB implícito da ANP.

## Interface

```bash
nems interface      # abre em http://127.0.0.1:8000
```

A interface roda no seu computador, sem internet, e só visualiza. Cada cenário é um `nems rodar`
num processo separado do Python, o mesmo comando do terminal: fechar a página ou a interface não
interrompe a rodada. Os cenários rodados no terminal aparecem sozinhos.

- **Painel.** Quinze indicadores-chave de um cenário base e a diferença de até três outros, num ano
  à escolha, com o gráfico do indicador ao lado e os gráficos por tema (economia, petróleo,
  derivados, gás, eletricidade, transporte, consumo e emissões). Avisa quando os cenários foram
  feitos com versões diferentes do modelo ou dos dados (mudar só a interface não conta). Mostra
  também o observado de 2010 a 2025, com a passagem para a projeção marcada; no teste contra o
  passado, o observado aparece ao lado do modelo.
- **Novo cenário.** Todas as entradas do modelo escolhido, por tema e em palavras, com as que
  fogem do padrão realçadas e o comando equivalente do terminal. As comparações prontas (Brent,
  PIB, reservas, carbono, eletrificação e hidrologia) rodam a referência e duas variações,
  aproveitando o que já existe. Roda um de cada vez, com fila; a fila se perde se a interface for
  encerrada, mas a rodada em andamento, não.
- **Cenários.** O que já foi rodado, com nome, o que muda, data, duração e convergência. Dá para
  renomear, arquivar e criar outro a partir de um deles. O nome e o arquivamento ficam em
  `rotulo.json`, na pasta da rodada, fora dos resultados.
- **Explorar.** Qualquer variável, por região e detalhe, em valores, índice ou diferença para a
  base, e todos os resultados num CSV.
- **Preço do Brent.** Os cenários sintéticos de preço.
- **Por dentro do modelo.** Passo a passo (percorre uma rodada pronta por módulo, iteração ou ano),
  Passagens e Convergência.

O observado sai de `python scripts/montar_historico.py`, que junta as séries da ANP, do BEN, do ONS,
do IBGE e das outras fontes nas definições do modelo (`--conferir` compara 2025 com o modelo). Rode
de novo quando atualizar uma base. O preço do gás, o CO₂ capturado, o preço de carbono e a
capacidade nova não têm série observada.

Todo gráfico tem tabela, CSV e PNG. Uma entrada nova do modelo deve ser cadastrada em
`src/interface/entradas.py`, e um indicador ou gráfico novo, em `src/interface/indicadores.py`.

## Como usar

```bash
pip install -e ".[dev]"

pytest -q                                              # testes
nems rodar config/rodadas/fase5.yaml                  # fase 5 (o modelo decide a expansão elétrica)
nems rodar config/rodadas/fase5.yaml --entrada cenario_pib=alto      # PIB do PDE 2035 (ou baixo; padrão: tendencia)
nems rodar config/rodadas/fase5.yaml --entrada cenario_recursos=baixo  # entrada nas reservas de petróleo (ou alto)
nems rodar config/rodadas/fase5.yaml --entrada unidades_refino=nenhuma  # sem o Boaventura e o ganho da Rnest
nems rodar config/rodadas/fase5.yaml --entrada cenario_reinjecao=parada  # parcela do gás reinjetada fica na de 2026
nems rodar config/rodadas/fase5.yaml --entrada ganho_eficiencia=2   # carros novos 2% ao ano mais eficientes (padrão: 1)
nems rodar config/rodadas/fase5.yaml --entrada cenario_carbono=100 --entrada cenario_amonia=planos  # hidrogênio e captura
nems rodar config/rodadas/fase4.yaml                  # rodada da fase 4 (com a eletricidade)
nems rodar config/rodadas/fase4.yaml --entrada hidrologia=0.8
nems rodar config/rodadas/fase4.yaml --entrada pib_delta=1   # PIB 1 p.p. ao ano acima do PDE
nems rodar config/rodadas/fase3.yaml                  # fase 3 (petróleo e gás)
nems rodar config/rodadas/fase2.yaml                  # fase 2 (primeiro laço)
nems rodar config/rodadas/fase2.yaml --entrada cenario_brent=alto
nems rodar config/rodadas/mvp_fase1.yaml              # MVP da fase 1 (só IEM-BR)
nems rodar config/rodadas/retro.yaml --entrada tendencia=pre_amostra  # teste retroativo
nems rodar config/rodadas/fase5.yaml --entrada cenario_pib=baixo --titulo "PIB fraco"  # nome na interface
nems brent gerar meu_cenario --nivel-longo-prazo 85    # novo cenário sintético
nems interface                                         # interface em http://127.0.0.1:8000
```

## Estrutura

```
config/
  dimensoes.yaml        regiões (macrorregiões IBGE e subsistemas do SIN) e setores
  variaveis.yaml        registro de variáveis do barramento (unidade, regiões, setores)
  rodadas/*.yaml        configurações de rodada (anos, ordem dos módulos, convergência)
contratos/*.yaml        contrato de cada módulo: o que lê, o que grava, tipo e parâmetros
dados/entradas/brent/   cenários de Brent (Parquet + metadados em YAML)
src/nucleo/             barramento, contratos, integrador, espelho, rodada, CLI
src/nemsbr/             modelo nacional: entradas, dados da base Brasil e IEM-BR
src/interface/          interface em Shiny for Python
docs/rastreabilidade/   matriz equação da EIA -> código -> teste
docs/retro.md           teste retroativo: desenho, resultado e próximos passos
rodadas/                saída de cada rodada (fora do git)
```

## Como o núcleo funciona

- **Barramento de estado** (`nucleo/barramento.py`): tabela longa
  `(variavel, regiao, setor, ano, valor)`, gravada em Parquet. Guarda também o histórico de
  todas as iterações.
- **Contratos** (`contratos/*.yaml`): cada módulo declara o que lê e o que grava. O núcleo
  recusa leitura não declarada, leitura de ano futuro e saída fora do contrato (variável
  não declarada, região ou setor não permitido, NaN, linha duplicada).
- **Tipos de módulo:** `espelho` (devolve uma trajetória de referência), `real` (método do
  NEMS ou do WEPS) e `nativo` (o que a EIA não tem, como a hidrologia).
- **Integrador** (`nucleo/integrador.py`): Gauss-Seidel ano a ano, com relaxação por
  variável. A convergência é medida no resíduo bruto do ponto fixo (antes da relaxação),
  com tolerância padrão de 0,1%. Com `aceleracao: secante` em `convergencia`, o λ de cada
  variável relaxada vem da inclinação estimada nas duas últimas iterações (método da secante
  no resíduo), em vez de fixo: no laço do etanol das fases 2 a 4, que oscila, as iterações
  por ano caem de 12 para 6–7. A validação das saídas e a gravação no barramento são feitas
  em Python puro, sem pandas por linha; a rodada da fase 4 leva uns 10 s
  (antes, 56 s).
- **Passagens** (`nucleo/fluxo.py`): dos contratos e da ordem da rodada sai o mapa de quem
  passa o quê para quem. Uma passagem é *adiante* quando quem grava roda antes de quem lê
  (valor desta iteração) e de *retorno* quando roda depois (valor da iteração anterior); os
  retornos formam o laço que itera a cada ano. Na interface, a aba Passagens mostra esse mapa
  (diagrama de arcos ou matriz), o que cada módulo recebe e entrega com os valores da rodada,
  e como uma mudança atravessa os módulos de uma iteração para a outra.
- **Trilha** (`nucleo/trilha.py`): durante a rodada, o núcleo anota o que cada módulo leu, com
  a origem de cada valor (adiante, retorno da iteração anterior, ano anterior ou sem valor), a
  saída bruta, o que foi gravado depois da relaxação, o λ e o valor anterior. Na fase 4 são
  cerca de 1,3 MB por rodada, sem mudança perceptível no tempo; os resultados não mudam. A
  opção `--sem-trilha` desliga.
- **Passo a passo** (`interface/passo.py`): lê a trilha e reproduz a rodada parada por parada.
  Em cada módulo mostra o que entrou, o que saiu, o que foi gravado, a variação contra a
  iteração anterior e como ficou o barramento; no fim de cada iteração, a conta da
  convergência módulo a módulo. Rodadas sem trilha abrem só nas outras abas.
- **Execução** (`nucleo/execucao.py`): `nems rodar` mantém `andamento.json` na pasta da rodada
  (situação, ano, iteração, erro), que a interface lê; a saída do processo disparado pela
  interface vai para `log.txt`.
- **Rodada** (`nucleo/rodada.py`): cada rodada grava `estado.parquet`, `historico.parquet`,
  `convergencia.parquet`, `trilha/` e `manifesto.yaml` (configuração, entradas, hashes dos arquivos e
  commit do código).

## Brent

Os cenários de Brent são sintéticos, gerados por código (AR(1) no log do preço em torno de
um nível de longo prazo, com semente fixa e choques opcionais). **Não são projeção de
preço.** O Brent entra no barramento por um módulo espelho (`contratos/brent.yaml`), que
ocupa o lugar do futuro modelo de Brent. Os cenários `referencia`, `alto` e `baixo` já vêm
gerados.

## Base Brasil

`python scripts/montar_base_brasil.py` baixa as fontes oficiais e grava `dados/base/`:

- **BEN 2026 (EPE), ano base 2025:** balanços consolidados de 1970 a 2025, em 10³ tep, com
  28 fontes e 47 contas. No barramento, cada fonte é uma variável (`ben_<fonte>`) e cada conta
  é um setor.
- **Comércio exterior (ANP):** importação e exportação de petróleo e de 16 derivados, 2000 a
  2025, em mil bbl/d, com preço implícito em US$/bbl.
- **Brent histórico (EIA):** média anual do spot, 1987 a 2025.

`python scripts/montar_base_industria.py` monta a produção física dos 11 segmentos industriais do
BEN, 2002 a 2025 (toneladas do BEN e da Conab, PIM-PF do IBGE nos demais), em
`dados/base/industria/`. Fontes, escolhas e limites em `docs/estimacao/producao_segmentos.md`. Ela
move a demanda industrial no teste retroativo. Na projeção, a produção de cada segmento sai do
PDE 2035: `python scripts/extrair_pde_industria.py` lê o consumo por segmento no gráfico do caderno
de demanda, e `scripts/calibrar_demandas.py` o divide pelo consumo específico.

`dados/base/fontes.yaml` registra URL, edição, data e SHA-256 de cada arquivo baixado. Os
arquivos `config/dimensoes_base.yaml` e `config/variaveis_base.yaml` são gerados pelo script.

**Portão da fase 0 (cumprido):** `config/rodadas/fase0_ben.yaml` carrega o BEN de 1970 a 2025 no
barramento, e o teste `test_portao_fase0_ben_refeito_a_partir_do_barramento` confere que o
balanço sai do barramento célula a célula igual ao arquivo da EPE e que as identidades
contábeis fecham. A única exceção é o alcatrão de 1970 a 1972, que já vem inconsistente no
arquivo da EPE e está registrado em `nemsbr/dados/ben.py`.

## Regiões

Cada UF pertence a uma macrorregião do IBGE (API de localidades do IBGE) e a um subsistema do
SIN: o subsistema onde está a maior parte da sua capacidade instalada ativa no cadastro do ONS.
Acre e Distrito Federal, sem usina no cadastro, ficam no Sudeste/Centro-Oeste. Somar de UF
para macrorregião ou subsistema é exato. Passar de subsistema para macrorregião, ou o
contrário, exige um peso por UF, dado explicitamente (por exemplo, consumo de eletricidade
por UF do BEN).

## IEM-BR (fase 1)

```bash
python scripts/calibrar_iem_br.py   # recalibra com a ANP e o Brent da EIA (ano base 2025)
```

Gera `dados/parametros/iem_br.yaml` (razão preço/Brent de cada fluxo em 2025, com média e
faixa de 2016–2025 ao lado), o espelho de volumes e `config/variaveis_iem.yaml`. Os parâmetros
do IEM da EIA (elasticidades, razão do pesado ácido, oferta mundial de referência) estão em
`dados/parametros/iem_eia_aeo2025.yaml`.

Portão da fase 1 (`tests/test_iem_br.py`): rodando 2025 com o Brent histórico, os saldos de
petróleo, de derivados e total ficam dentro de 1% da ANP, e cada fluxo dentro de 3%.

## Transporte e etanol (fase 2)

```bash
python scripts/montar_base_fase2.py   # baixa ANP (vendas e preços), IBGE, BCB e PDE 2035
python scripts/calibrar_fase2.py      # estima o TDM-BR e calibra o ano base 2025
```

O primeiro grava `dados/base/{anp,ibge,bcb,pde2035}` e acrescenta os arquivos a
`dados/base/fontes.yaml`, com URL e SHA-256. O segundo gera `dados/parametros/tdm_br.yaml`,
`dados/parametros/calibracao_fase2.yaml`, o espelho de premissas e o relatório
`docs/estimacao/tdm_br.md`.

Estimação, com dados públicos: intensidade de uso do Otto por veículo com elasticidade-renda
de longo prazo 0,35 e elasticidade-custo −0,25 (2002–2025); diesel B com elasticidade-PIB de
longo prazo 1,34 (preço sem efeito significativo, zerado); logit da frota flex com 0,81 por R$
de diferença por litro de gasolina C equivalente no primeiro ano e 1,18 no longo prazo (painel
anual das 27 UFs, 2010–2025); vendas
de leves por habitante com posse desejada de Gompertz (2003–2025).

## Frota de veículos leves

```bash
python scripts/montar_base_frota.py   # emplacamentos e frota estimada (Anuários da Anfavea)
```

O módulo de frota (`contratos/fase2/frota.yaml`) monta o estoque de automóveis e comerciais
leves por safra e combustível com os emplacamentos desde 1957 e a curva de sobrevivência do
inventário do MMA, recalibrada na frota estimada pela Anfavea. Depois do ano base, as vendas
saem da equação de posse; a participação dos eletrificados nas vendas é a entrada
`eletrificados_alvo` (padrão: a que leva a frota eletrificada aos 8% do PDE em 2035). Na fase 5 vale a entrada `eletrificados`. O módulo dá a
frota Otto efetiva, que move o Otto do TDM-BR, e as parcelas dos flex e dos carros só a etanol no
uso, com a quilometragem por idade do inventário do MMA. No teste retroativo, a entrada
`vendas_leves=realizadas` usa as vendas da Anfavea até 2025. Testes em `tests/test_frota.py`.

Portão da fase 2 (`tests/test_fase2.py`): a rodada converge em todos os anos (4 a 6
iterações); rodando 2025 com o Brent histórico, o consumo rodoviário fica dentro de 3% do BEN
por fonte e de 1% no total, as vendas por macrorregião dentro de 3% da ANP e o saldo externo
dentro de 1%. Testes de resposta: com Brent 50% mais alto, a participação do etanol e o seu
preço sobem, e a gasolina C e a importação de gasolina A caem.

## Refino e abastecimento (fase 3, etapa 1)

```bash
python scripts/montar_base_fase3.py   # baixa refino, produção de derivados e E&P (ANP)
python scripts/calibrar_refino.py     # rendimentos, capacidades e premissas do refino
python scripts/calibrar_etanol.py     # oferta de etanol sem o PDE (fase 5)
python scripts/calibrar_refino_fase5.py  # premissas do refino sem o PDE (fase 5)
python scripts/comparar_pde_fase3.py  # compara a última rodada com o PDE 2035
```

As capacidades vêm do PDE 2035, com as ampliações da carteira de investimentos
(`config/refino_expansoes.yaml`). Os rendimentos de cada refinaria são os de 2025 (produção
sobre carga, ANP).

Portão (`tests/test_fase3_refino.py`): rodando 2025 com o Brent histórico, a produção das
refinarias fica dentro de 3% do BEN por derivado (gasolina, diesel, óleo combustível, QAV,
nafta e GLP) e de 1% no total; a carga de petróleo e os principais fluxos de comércio dentro
de 3% da ANP; e o saldo externo dentro de 1%. A rodada até 2050 converge em todos os anos.

O Pyomo monta o problema, `src/nemsbr/otimizacao.py` passa a matriz pela memória e o HiGHS (highspy)
resolve, com a mesma instância do solver reaproveitada entre os problemas.

## E&P (fase 3, etapa 2)

```bash
python scripts/calibrar_ep.py   # trajetórias do PDE por classe, escala ANP, Brent de referência
```

Portão (`tests/test_fase3_ep.py`): em 2025 a produção é a da ANP; com o Brent do PDE, a
produção até 2035 é a do PDE; com Brent 50% mais alto, nada muda até 2028 e a produção das
classes novas sobe depois.

## Gás natural (fase 3, etapa 3)

```bash
python scripts/calibrar_gas.py   # balanço de 2025 (BEN e ANP) e premissas do PDE 2035
```

Portão (`tests/test_fase3_gas.py`): em 2025 a importação é a do BEN e a oferta nacional a da
ANP, sem déficit; com Brent alto, mais gás nacional depois da defasagem reduz o GNL.

## Eletricidade (fase 4, etapa 1)

```bash
python scripts/calibrar_eletricidade.py   # ONS 2025 e premissas do PDE 2035
```

Portão (`tests/test_fase4_eletricidade.py`): com a hidrologia de 2025, a geração por fonte do
SIN fica dentro de 3% do ONS, sem déficit; hidrologia seca (50% da MLT) aumenta a térmica e o
CMO; a rodada até 2050 não tem déficit.

## Demandas setoriais (fase 4, etapa 2)

```bash
python scripts/calibrar_demandas.py   # BEN 2025, VA do IBGE, PDE 2035 (capítulos 1, 2 e 7)
```

Estimação e elasticidades em `docs/estimacao/demandas_br.md`. Portão
(`tests/test_fase4_demandas.py`): em 2025 o consumo de cada setor e grupo é o do BEN; com o
PIB do PDE, o consumo de cada setor fica a 0,5% da figura 2-2 do PDE em 2030 e 2035; a carga
do SIN e o GLP ficam a 2% do PDE em 2035 e o gás a 3%; um PIB 1 p.p. maior ao ano aumenta as
demandas, a carga e a demanda de gás, com a eletricidade comercial respondendo com a
elasticidade estimada e com a área construída a mais.

## Preços do gás, dos derivados e tarifa de eletricidade (fase 4, etapa 3)

```bash
python scripts/calibrar_precos.py              # preços e tarifas de 2025 (MME, ANP, PDE)
python scripts/calibrar_precos_referencia.py   # preços da rodada de referência (pivô)
```

Rode `calibrar_precos_referencia.py` de novo sempre que mudar a calibração da fase 4. Portão
(`tests/test_fase4_precos.py`): os preços de 2025 batem com o MME e a ANP; na rodada de
referência os preços ficam nos de referência; com o Brent 50% acima, o gás encarece, cai o
consumo de derivados na indústria e o gás ganha participação, cai o GLP e sobe a lenha
residencial, e a resposta segue a elasticidade com a defasagem; com hidrologia seca, mais
geração a gás aumenta a demanda e a oferta de gás; a tarifa de 2025 é a do Informativo
Tarifário do MME; com o Brent alto, a tarifa sobe e o consumo de eletricidade cai, com a
elasticidade e a defasagem.

## Expansão da capacidade elétrica (fase 5)

```bash
python scripts/montar_base_ponta.py   # ponta e potência disponível por mês, dos dados por hora do ONS
python scripts/avaliar_ponta.py       # teste da razão da ponta e balanço de 2021 a 2026
python scripts/montar_base_usinas.py  # usinas existentes, em obra e contratadas (ANEEL e ONS)
python scripts/avaliar_contratadas.py  # contra as do PDE 2035
python scripts/calibrar_expansao.py   # custos, créditos, ritmos, potenciais e potência na hora crítica
python scripts/montar_base_difusao.py   # cadastro de MMGD da ANEEL e tarifa do IPCA
python scripts/calibrar_cambio.py        # cenários de câmbio real
python scripts/calibrar_volta_pib.py     # efeito do petróleo no PIB
python scripts/calibrar_eletrificados.py # ritmo dos carros elétricos, painel de países
python scripts/calibrar_renovaveis.py # geração distribuída, recurso e custo das renováveis (depois da anterior)
python scripts/comparar_expansao.py   # contra o PDE 2035 e cenários
nems rodar config/rodadas/fase5.yaml --entrada custo_renovaveis=moderado                       # ou constante
nems rodar config/rodadas/fase5.yaml --entrada cenario_brent=baixo --entrada volta_ao_pib=desligada  # sem efeito do petróleo no PIB
nems rodar config/rodadas/fase5.yaml --entrada cenario_cambio=valorizado                    # desvalorizado ou um número, como 4.8
nems rodar config/rodadas/fase5.yaml --entrada cenario_carbono=aie_nze                      # sbce ou um número em US$/t, como 50
nems rodar config/rodadas/fase5.yaml --entrada cenario_carbono=50 --entrada cobertura_carbono=industria_e_eletricidade
nems rodar config/rodadas/fase5.yaml --entrada cenario_hidraulica=crise                     # ou media
nems rodar config/rodadas/fase5.yaml --entrada eletrificados=lento                          # ou rapido, parado
nems rodar config/rodadas/fase5.yaml --entrada mercado_gd=amplo                             # geração distribuída
nems rodar config/rodadas/fase5.yaml --entrada elasticidade_diesel=-0.46 --entrada cenario_brent=alto  # resposta do diesel ao preço (padrão -0.3)
nems rodar config/rodadas/fase5.yaml --entrada ferrovia=pde --entrada ganho_caminhoes=1  # diesel
nems rodar config/rodadas/fase5.yaml --entrada hidrologia=0.8                                  # seca só na operação
nems rodar config/rodadas/fase5.yaml --entrada hidrologia=0.8 --entrada hidrologia_plano=0.8   # e no plano
```

Portão (`tests/test_fase5_expansao.py`): o ano base não constrói nada e repete a fase 4; a carga e, desde 2028, a ponta
são atendidas até 2050; a capacidade não diminui e respeita ritmo e potencial; com a solar mais barata entra mais solar.

## Petróleo e gás pelas reservas (fase 5)

```bash
python scripts/montar_base_reservas.py   # reservas da ANP desde 2000 e previsão de produção das empresas
python scripts/avaliar_reservas.py       # teste retroativo contra tendência, passeio aleatório e PDE
python scripts/calibrar_reservas.py      # depois de calibrar_ep.py
python scripts/calibrar_regiao_brasil.py  # o Brasil nas definições do WEPS
python scripts/avaliar_troca_gasolina.py       # nafta que passa para a gasolina
python scripts/avaliar_modos_refino.py         # QAV pela demanda e modos por preço
python scripts/avaliar_demandas_fase5.py       # divisão regional do Otto e segmento "outros"
python scripts/montar_base_regional.py         # área plantada e PIB por macrorregião (IBGE)
python scripts/avaliar_diesel_regional.py      # divisão regional do diesel
python scripts/avaliar_eletricidade.py         # erro da eletricidade por setor
python scripts/calibrar_precos_referencia.py --rodada fase5   # sempre que a fase 5 mudar
python scripts/comparar_hidrogenio_ccs.py      # hidrogênio e captura em quatro preços de carbono
```

Portão (`tests/test_fase5_reservas.py`): os anos observados repetem a ANP, as reservas fecham o balanço ano a ano e não se
produz mais do que havia nelas.

## Balanço de gás (fase 5)

```bash
python scripts/calibrar_gas_fase5.py     # depois de calibrar_precos.py; BEN, YPFB, terminais e projetos novos
python scripts/calibrar_macro.py         # leva o balanço de 2025 às demandas
python scripts/calibrar_precos_referencia.py --rodada fase5
```

Portão (`tests/test_fase5_gas.py`): 2025 fecha com o BEN, a oferta soma a demanda sem falta de gás e o GNL só entra com o
gasoduto no limite. Cenários: `cenario_bolivia` (`declinio`, `mantida`) e `cenario_projetos_gas` (`todos`, `raia`, `nenhum`).

## Macro (fase 5)

```bash
python scripts/montar_base_macro.py      # contas nacionais, população por idade e PIB das edições do PDE
python scripts/avaliar_carga.py          # da eletricidade consumida à carga do SIN
python scripts/avaliar_macro.py          # teste retroativo do PIB, dos setores e da tendência das demandas
python scripts/calibrar_macro.py         # depois de calibrar_demandas.py
python scripts/calibrar_precos_referencia.py --rodada fase5   # sempre que a fase 5 mudar
```

Portão (`tests/test_fase5_macro.py`): a população reproduz a revisão 2024 do IBGE; os setores somam o PIB; os de energia
vêm da rodada; o petróleo desloca o PIB quando o preço ou a produção saem da referência (`volta_ao_pib`, `docs/estimacao/volta_ao_pib.md`); nenhuma demanda usa a calibração do PDE.

## Emissões (fase 5)

```bash
python scripts/montar_base_emissoes.py   # emissões do PDE 2035 (capítulo 10)
python scripts/calibrar_emissoes.py      # fatores do IPCC e composição do BEN; rode depois de calibrar_demandas
python scripts/calibrar_carbono.py       # cenários de preço de carbono; depois de calibrar_emissoes
python scripts/comparar_emissoes.py      # contra a EPE, por setor e combustível, e cenários
```

Portão (`tests/test_fase5_emissoes.py`, `tests/test_fase5_carbono.py`): 2025 a menos de 3% do BEN no total; os fatores reproduzem 2005; setores, fontes e
gases somam o total; seca e PIB maior aumentam as emissões.

## Teste retroativo (fase 5, etapas 1 a 3)

```bash
python scripts/calibrar_retro.py   # calibração no BEN de 2015 e motores realizados até 2025
python scripts/comparar_retro.py   # roda as variantes de tendência e compara com o BEN
python scripts/avaliar_flex.py        # escolha da equação dos flex (origem móvel)
python scripts/montar_base_eficiencia.py # km por litro por safra (inventário veicular)
python scripts/avaliar_diesel.py         # atividade que move o diesel dos caminhões (e calibra a TDM-8)
python scripts/avaliar_eficiencia.py     # eficiência por safra: origem móvel, desvio contra o PDE e cenários
python scripts/avaliar_energetico.py  # escolha dos motores do setor energético (origem móvel)
python scripts/montar_base_edificios.py  # vendas de eletrodomésticos (PMC) e área comercial (EPE)
python scripts/avaliar_gas_energetico.py  # gás das plataformas e das refinarias no BEN
python scripts/avaliar_edificios.py   # escolha dos motores da eletricidade dos edifícios
python scripts/avaliar_coccao.py      # escolha da escala e da renda no GLP e na lenha das casas
python scripts/montar_base_precos.py  # preços dos produtores (ANP) e oferta de etanol (Conab, BEN)
python scripts/comparar_precos.py     # etapa 2: preços do modelo contra os realizados
python scripts/avaliar_precos.py      # equações de preço contra passeio aleatório e AR(1)
python scripts/montar_base_refino.py     # capacidade por refinaria, 2005–2025 (Anuário da ANP)
python scripts/calibrar_retro_oferta.py  # etapa 3: refino calibrado em 2015 (depois de calibrar_retro)
python scripts/comparar_refino.py     # refino isolado e integrado contra a ANP
python scripts/avaliar_refino.py      # utilização das refinarias contra passeio aleatório e AR(1)
python scripts/montar_base_pde_ep.py  # petróleo, gás e Brent nas edições do PDE desde a de 2019 (240 MB)
python scripts/calibrar_retro_ep.py   # etapa 3: E&P em 2015 com o PDE 2024
python scripts/comparar_ep.py         # E&P isolado e integrado contra a ANP
python scripts/avaliar_ep.py          # o PDE como referência contra passeio aleatório e AR(1)
python scripts/montar_base_eletricidade.py     # etapa 3: séries do ONS desde 2006 (baixa 730 MB)
python scripts/montar_base_termicas.py         # térmicas por motivo, custo por usina e o ano em curso (130 MB)
python scripts/montar_base_gas.py              # importação de gás por origem (Anuário da ANP)
python scripts/calibrar_retro_eletricidade.py  # despacho e balanço de gás em 2015
python scripts/comparar_eletricidade.py        # despacho isolado contra o ONS
python scripts/comparar_gas.py                 # gás isolado e rodada completa contra o BEN
python scripts/avaliar_despacho.py             # despacho por origem móvel, com as correções
python scripts/sensibilidade_despacho.py       # o peso das correções na projeção
```

A rodada `config/rodadas/retro.yaml` troca a calibração das demandas e do TDM-BR pela do
ano base, 2015 por padrão (`dados/parametros/retro/`; 2010 e 2012 também existem), e põe no lugar da atividade e das premissas do PDE um
espelho com os motores realizados (`contratos/retro/motores.yaml`): PIB e valor adicionado, produção dos segmentos industriais,
população, domicílios, estoques dos edifícios, preços da ANP, teores de anidro e biodiesel, frota flex, carga das
refinarias e produção de petróleo. A entrada `tendencia` escolhe entre `nenhuma` (τ = 0) e
`pre_amostra` (tendência dos dez anos até o ano base). Tarifas de eletricidade e preços do gás ainda não têm
série realizada.

Na etapa 2 (`config/rodadas/retro_precos.yaml`), os preços da gasolina, do etanol, do diesel, do
GLP e do GNV saem dos módulos da projeção, movidos pelo Brent, pelo câmbio e pela oferta de etanol
realizados (`contratos/retro/motores_precos.yaml`).

Na etapa 3, o refino roda isolado, com a demanda realizada (`config/rodadas/retro_refino.yaml`,
entrada `utilizacao`: `fixa` ou `realizada`), ou ligado às demandas e aos preços do modelo
(`config/rodadas/retro_oferta.yaml`). O E&P roda com a referência do PDE que existia no ano base, isolado
(`config/rodadas/retro_ep.yaml`) ou na rodada integrada (`config/rodadas/retro_oferta_ep.yaml`). O
balanço de gás e o despacho ainda não entraram.

Uma rodada pode trocar parâmetros de um módulo sem duplicar o contrato: na lista `modulos`, o
item aceita `parametros` (e `fonte`, nos espelhos), com campos das entradas como
`{tendencia}`. O manifesto registra a troca e o hash dos arquivos.

Testes (`tests/test_retro.py`): a troca de parâmetros, as séries dos motores, os preços
realizados contra as calibrações de 2025, a reprodução do ano base e a convergência das duas
variantes. O portão do plano (agregados até 3%, setores e regiões até 10%) é medido em
`docs/comparacao/retro2015.md` e ainda não é cumprido.

## WEPS (trilha internacional, etapas W1 e W2)

```bash
python scripts/weps_baixar.py      # pacote público do IEO2023, cerca de 470 MB, em build/
python scripts/weps_importar.py
python scripts/weps_ponto_fixo.py
python scripts/weps_transportes_portao.py  # W3: transportes contra o publicado
python scripts/weps_w3_portao.py           # W3: todos os módulos contra os casos da EIA
python scripts/weps_gas_referencia.py     # preço do gás do WHAM sem a W3 (3 min)
nems rodar config/rodadas/weps_w2.yaml   # WHAM, cerca de 1 minuto
nems rodar config/rodadas/weps_w2_brasil.yaml   # com o Brasil do NEMS-BR
nems rodar config/rodadas/nems_weps.yaml        # NEMS-BR e WHAM juntos, cerca de 2 minutos
nems rodar config/rodadas/nems_weps.yaml --entrada partida_wham=quente   # cerca de 1 minuto
python scripts/comparar_wham.py          # contra a EIA, cerca de 5 minutos
```

Os dados e o código da EIA ficam fora do repositório; o projeto guarda os métodos, com as
linhas do original, e o hash do pacote. Detalhes em `docs/weps.md` e
`docs/rastreabilidade/weps_edificios.md`; do WHAM, em `docs/rastreabilidade/weps_wham.md`. A
entrada `fator_brent` da rodada W2 multiplica o Brent desde 2023.

## Pendências da fase 0

- [x] Base Brasil: BEN, comércio exterior da ANP e Brent histórico.
- [x] Portão da fase 0: BEN refeito a partir do barramento.
- [x] Lista de setores: as 47 contas do BEN (`config/dimensoes_base.yaml`).
- [x] Equações do IEM na matriz de rastreabilidade, conferidas com o PDF da EIA
      (`docs/rastreabilidade/iem.md`).
- [x] Pacote do WEPS do IEO2023 e leitura do restart (`docs/weps.md`, `src/weps/restart.py`).
- [x] Mapeamento entre subsistemas do SIN e macrorregiões do IBGE, por UF
      (`config/dimensoes_uf.yaml`, gerado por `scripts/gerar_mapeamento_uf.py`; funções em
      `src/nucleo/regioes.py`).
