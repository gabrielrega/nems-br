# O Brasil como região própria no WEPS

Plano combinado em 25/12/2026. Meta: tirar o Brasil de tudo o que o WEPS calcula junto com a América do
Sul e Central e, depois, deixar o NEMS-BR ocupar a região.

## Onde o Brasil estava misturado

| Módulo | Situação no pacote do IEO2023 |
|---|---|
| PIB, residencial, comercial, indústria | Região própria (`BRZ`). No comercial, a gasolina sem histórico usa a participação do resto da América do Sul e Central |
| WHAM, oferta e demanda | Região própria |
| WHAM, refino | **Junto:** uma refinaria (`ref_CSA`), e 39,6% fixos do resultado iam para o Brasil |
| Carvão (ICMM) | Oferta e demanda próprias |
| Eletricidade (IEMM) | Região própria, com um processo de importação vinda da América do Sul e Central (`TU_ELC_CSA-BRZ`) |
| Transporte | O código não tem regra por região; falta conferir nos dados |

## Dois modos

- **WEPS:** o Brasil é calculado com os dados da EIA, só que separado. Continua comparável ao IEO2023
  (rodada `weps_w2`).
- **NEMS-BR:** a região sai do NEMS-BR (rodadas `nems_weps` e `nems_weps_brent`).

## Passos

| Passo | O que é | Critério | Situação |
|---|---|---|---|
| 1 | Separar o refino no WHAM | A soma fica perto da refinaria única e o resto do mundo quase não muda | Feito |
| 2 | Refino do Brasil vindo do NEMS-BR: carga, produção e comércio de derivados | Comércio igual nos dois modelos | Feito |
| 3 | Fronteira única da região (petróleo, derivados, gás, eletricidade, carvão, PIB, emissões) e tabela de definições | Teste acusa dado do Brasil calculado por parcela da região | Feito |
| 4 | Demandas do Brasil vindas do NEMS-BR, em todos os setores | Definições conciliadas | Feito |
| 5 | Balanço mundial = NEMS-BR + 15 regiões | Nada contado duas vezes | Feito |

## Passo 1: refino separado (WHM-22)

- **Capacidade:** 2,18 milhões de b/d para o Brasil e 3,33 para o resto, da tabela por país do pacote.
- **Unidades e expansão:** divididas pela mesma parcela da destilação (39,6%). As capacidades das
  unidades no pacote são fictícias; trocá-las só no Brasil misturaria dado real e fictício. No passo
  2, os rendimentos do NEMS-BR tomam o lugar delas.
- **Rotas:** petróleo do Brasil para a refinaria do Brasil e desta para a demanda do Brasil são
  internas (US$ 0,10/b). Entre o Brasil e o resto da região, tudo passa a ir de navio.
- **Frete com os vizinhos é aproximado:** o pacote não traz frete entre o Brasil e os vizinhos. Uso o
  frete médio do resto da região aos Estados Unidos, cerca de US$ 2,15/b para derivados claros e
  US$ 1,47/b para petróleo, já com o adicional fixo. Com os outros países, vale o frete do Brasil no pacote.
- **Gás:** os três dutos que o pacote liga à demanda do Brasil passam a servir a refinaria do Brasil.
- **Gás das refinarias:** nas rodadas ligadas, a demanda de gás do NEMS-BR já o inclui, e a refinaria do
  Brasil no WHAM não pede mais nada. Com os dados da EIA, ele é somado, como no original.
- **Volta ao original:** `refino_brasil: junto`, no contrato.
- **Resultado:** `docs/comparacao/weps_refino_brasil.md`. A separação corrige as rotas e o comércio, mas
  não o nível: a carga continua acima da observada em 2022 a 2025 e abaixo da do NEMS-BR depois.

## Passo 2: refino vindo do NEMS-BR (WHM-23)

Vale nas rodadas ligadas (`nems_weps` e `nems_weps_brent`), de 2026 em diante. `refino: wham`, no
contrato, volta a deixar o WHAM decidir o refino do Brasil. A rodada `weps_w2` não muda.

- **O que vem do NEMS-BR:** petróleo nacional que fica no país, petróleo importado e, por derivado,
  demanda, importação e exportação. A produção de cada derivado é o que fecha o balanço.
- **O que o WHAM decide:** de quem o Brasil compra, para quem vende e como o resto do mundo se
  ajusta. A refinaria do Brasil no WHAM perde rendimentos, unidades e limites de utilização, e as
  rotas do Brasil saem do limite de variação anual.
- **Resultado:** petróleo e cada derivado entram e saem do Brasil nas mesmas quantidades nos dois
  modelos (`docs/comparacao/nems_weps.md`; teste em `tests/test_nems_weps.py`).

| Diferença de definição | Tratamento | Milhões de b/d |
|---|---|---:|
| Navios e aviões em rota internacional: demanda do Brasil na EIA, exportação no NEMS-BR | Saem da exportação e entram na demanda do WHAM, constantes no valor de 2026 | 0,20 |
| Outros derivados do refino, que o NEMS-BR não acompanha | Entram na demanda do WHAM, atendidos pela refinaria do Brasil | 0,06 |
| Resíduo do balanço de petróleo da ANP no NEMS-BR | Fica na carga do WHAM, que sai acima da do NEMS-BR | 0,13 |
| Coque | Fora: o WHAM não o transporta | – |

Tomar a diferença entre a EIA e o NEMS-BR em 2026 como consumo de rota internacional é uma
aproximação: nela também cabe diferença entre as duas fontes.

## Passo 3: fronteira única

- **A tabela é `config/fronteira_brasil.yaml`:** 15 grandezas (PIB, população, petróleo, derivados, gás,
  carvão, eletricidade, emissões e edifícios), cada uma com a definição, a conta em cada modelo e a
  situação da ligação. `src/weps/fronteira.py` a lê; `docs/comparacao/fronteira_brasil.md` mostra os
  valores.
- **O teste** (`tests/test_fronteira_brasil.py`) falha em três casos: variável do WEPS sem definição na
  tabela; item marcado como igual que diverge entre os modelos; dado do Brasil calculado por parcela
  da região que não esteja na lista de exceções. Para achar parcelas, ele procura razões fixas entre o
  Brasil e a região vizinha no IEO2023 e aumenta em 10% os dados dos vizinhos no WHAM e nos edifícios.
- **Ainda sai de parcela:** no IEO2023 publicado, eletricidade, gás, coque e ganho de volume do refino, na
  razão fixa de 0,597 com a região vizinha (37,4% da soma). No porte, as unidades e a expansão do
  refino, o frete com os vizinhos e a gasolina do comércio.
- **Nas rodadas ligadas, isso pesa pouco:** o refino e a demanda do Brasil vêm do NEMS-BR. Sobra o
  frete com os vizinhos e um efeito pequeno do coque do refino na diferença de 2026 entre a EIA e o NEMS-BR.
- **Carvão, eletricidade e emissões** entraram nos passos 4 e 5, abaixo.

## Passos 4 e 5: demandas do Brasil e balanço do mundo (26/12/2026)

As rodadas `nems_weps` e `nems_weps_brent` passam a gravar o balanço de energia das 16 regiões e do mundo, com a W3
ligada ou desligada: consumo primário por fonte, energia entregue por setor, eletricidade, geração, carvão, CO2, PIB e
população. As 15 regiões de fora vêm do IEO2023 (ou da W3); o Brasil vem sempre do NEMS-BR. O módulo
`src/weps/regiao_brasil.py` roda no fim e não devolve nada ao resto, a não ser a importação de carvão. Equações em
`docs/rastreabilidade/weps_brasil.md`; valores em `docs/comparacao/fronteira_brasil.md`.

**O que poderia contar duas vezes, e como ficou:**

| Risco | Tratamento |
|---|---|
| Brasil da EIA somado ao do NEMS-BR | O da EIA não entra em nenhuma soma; um teste o dobra e confere que o mundo não muda |
| Eletricidade e o combustível que a gerou | O consumo primário não soma eletricidade, calor nem hidrogênio |
| Parte paraguaia de Itaipu, na geração do Brasil e na da região vizinha | Sai do Brasil e vira importação: 10,6 TWh, o valor de 2025, constante |
| Navios e aviões em rota internacional | Na demanda, e não na exportação, como já era no WHAM |
| Etanol e biodiesel | Dentro dos líquidos, como na EIA, e fora da demanda de petróleo |
| Carvão que o Brasil compra | A compra da EIA sai do comércio mundial e a do NEMS-BR entra; exportação e importação fecham |

**O que faltava no NEMS-BR para a definição da EIA:**

- **Gás das plataformas.** O mercado de gás do NEMS-BR não o inclui; o BEN e a EIA, sim. A diferença de 2025 é quase
  igual ao consumo próprio informado à ANP (razão de 1,07), o que confirma a causa.
  Essa razão usa o BEN como publicado; o 1,03 milhão de tep que o ano base da demanda completa com a ANP (31/12/2026) não
  entra aqui.
- **Geração própria fora do SIN,** cerca de 80 TWh em 2026: é o que falta para cobrir consumo e perdas do BEN. Os
  combustíveis dela ficam na proporção de 2025.
- **Lenha das casas:** sai, porque a EIA não conta biomassa tradicional.

**Limites:**

- Os transportes ficam com o resto dos líquidos, depois dos outros setores. O valor fica 4% acima do que sai somando
  rodovias, aviões, trens e navios.
- A passagem do poder calorífico inferior ao superior usa um fator por grupo (5% nos sólidos e biocombustíveis, 6,5% nos
  derivados), e não um por combustível.
- O nível do PIB em dólares é o da EIA em 2025; só o crescimento é do NEMS-BR.
- O preço mundial do gás chega ao Brasil pelo GNL (WHM-25) e o do carvão, pelas usinas a carvão importado (WHM-26). Nas outras regiões, os preços de gás, carvão e
  eletricidade voltam para a demanda desde 27/12/2026, com a W3 ligada (`docs/rastreabilidade/weps_w3.md`).
