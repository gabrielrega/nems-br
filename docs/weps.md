# WEPS (IEO2023): o que vem no pacote público

**Pacote:** `WEPS_IEO23_code_for_public_release_final.zip`, na
[página do código do WEPS](https://www.eia.gov/outlooks/ieo/ieoweps_sourcecode.php).
473 MB, 1.708 arquivos, SHA-256 `dc34fd80a02f291979ae16b3da7f9bf9c43e44d3d4c497481cc28084c7feb36c`
(baixado em 15/12/2026). O pacote não fica no repositório: é grande, e a licença do código
da EIA ainda não está esclarecida.

## Restart

- O restart é um HDFStore do pandas, não um arquivo binário próprio como o do NEMS. Lê-se com
  `pandas.HDFStore` (pacote `tables`), sem nenhuma ferramenta da EIA.
- Há um restart por caso: `Inputs/Restart_final_R.hdf5` (referência, 80 MB) e os casos de
  crescimento alto e baixo, preço alto e baixo e custo de tecnologia zero (HM, LM, HP, LP, HZ, LZ).
- **1.609 variáveis**. A tabela `_variablelisting` traz, para cada uma, dimensões, unidade,
  setor, produto e o módulo dono. Por módulo: GEE 451, macro 320, integração 254, IEMM 173,
  indústria 95, WHAM 66, transporte 51, carvão 35, aquecimento distrital 35.
- **16 regiões**, e o Brasil é uma delas (`BRZ`): USA, CAN, MXC, EUR, JPN, ANZ, SKO, RUS, URA,
  CHI, IND, OAS, MID, AFR, BRZ, CSA. Algumas variáveis vêm por país (219 países, códigos ISO).
- Anos: 2001 a 2050 na maioria das variáveis de projeção.
- O Brent está em `wptpprc` (US$/bbl) e `wptprc` (US$/MMBtu), do WHAM.

## Leitor

`src/weps/restart.py` (`RestartWEPS`) lista variáveis e subtipos e converte qualquer variável
para o formato do barramento (`weps_<variável>`, região, setor = subtipo, ano, valor). Os testes
usam um restart sintético no mesmo formato; com `WEPS_RESTART` apontando para o arquivo real,
um teste a mais confere a leitura do Brent e da produção por país.

## Consequências para o plano

- A validação por ponto fixo da trilha WEPS (W1) é viável: os valores convergidos de todas
  as variáveis estão no restart e podem ser lidos direto.
- Como o Brasil já é uma região do WEPS, o acoplamento da fase 6 (NEMS-BR alimentando a
  região Brasil do WEPS) não precisa mudar a regionalização do WEPS.

## W1: o WEPS sobre o núcleo (dezembro de 2026)

```bash
python scripts/weps_baixar.py      # baixa o pacote para build/ (fora do git) e confere o hash
python scripts/weps_importar.py    # restart e parâmetros → build/weps; nomes → config/
python scripts/weps_ponto_fixo.py  # roda config/rodadas/weps_w1.yaml e grava o portão
```

- **GLAM com PIB exógeno:** espelho do restart (PIB, população, renda, produção bruta). O
  IEO2023 também rodou com o módulo macro desligado.
- **Residencial e comercial:** portados do Python da EIA para módulos do núcleo
  (`src/weps/edificios.py`), com os parâmetros lidos do pacote em tempo de execução.
- **Convergência:** o GPA do Convergence Module portado (`src/weps/convergencia.py`).
- **Portão (ponto fixo):** com as entradas convergidas do restart, os módulos devolvem o
  consumo do restart pelo critério do WEPS (GPA > 3,5) em todas as regiões, e 97,8% das
  células ficam dentro de 0,5% (`docs/comparacao/weps_ponto_fixo.md`).
- Matriz de rastreabilidade: `docs/rastreabilidade/weps_edificios.md`.
- Na CI, a trilha WEPS roda no job `weps`, com o pacote em cache. Na interface, as rodadas do
  WEPS só aparecem com o pacote importado.

## W2: o WHAM (dezembro de 2026)

- O modelo de oferta mundial de petróleo e gás, em AIMMS no original, virou um LP em Pyomo e
  HiGHS (`src/weps/wham.py`), rodado ano a ano de 2022 a 2050 (`config/rodadas/weps_w2.yaml`).
- **O Brent é dado**, como na EIA. O WHAM não o calcula.
- As demandas vêm do restart. A de transportes pode mudar com uma hipótese própria (W3, abaixo).
- Comparação com o IEO2023 nos casos de referência, preço alto e preço baixo:
  `docs/comparacao/weps_wham.md`. Equações: `docs/rastreabilidade/weps_wham.md`.
- **Tetos de produção.** Os do gás vêm do GECF e os do Brasil, do NEMS-BR
  (`dados/parametros/weps_tetos_producao.yaml`), no lugar dos fictícios do pacote. A diferença
  regional do gás em relação à EIA caiu de 11,6% para 7,2%. A do petróleo subiu de 6,8% para 7,8%,
  porque o Brasil do NEMS-BR produz mais que o do IEO2023. O petróleo das outras regiões segue com
  os tetos do pacote.

### O Brasil do NEMS-BR dentro do WHAM

- A rodada `config/rodadas/weps_w2_brasil.yaml` põe o HSM-BR (o módulo de petróleo e gás da fase 5,
  com a mesma calibração) dentro do WHAM. Os dois recebem o mesmo Brent, que passa de US$ de 2015
  para US$ de 2025 pelo índice de preços ao consumidor dos EUA. A produção do Brasil fica dada, e o
  resto do mundo se ajusta em volta (`docs/comparacao/weps_wham_brasil.md`).
- **É uma ligação de mão única.** A de mão dupla é a rodada `nems_weps`, abaixo.
- **As referências de Brent são diferentes.** A do IEO2023 equivale a US$ 110 por barril em 2035, em
  dólares de 2025; a da rodada de referência do NEMS-BR é US$ 82. Por isso a produção do Brasil aqui
  é maior que a da fase 5.
- **O refino do Brasil é separado** desde o passo 1 do plano em `docs/weps_brasil.md`; até então, era uma
  parcela fixa do refino da América do Sul e Central.

### NEMS-BR e WHAM na mesma rodada

- `config/rodadas/nems_weps.yaml` roda a fase 5 e o WHAM juntos até convergir (cerca de 2 minutos),
  com o Brent do NEMS-BR nos dois.
- **Do Brasil para o mundo:** produção de petróleo, gás nacional entregue, demanda de gás e,
  para petróleo e derivados, demanda, importação e exportação. O WHAM só escolhe os parceiros
  (`docs/weps_brasil.md`, passo 2, com as diferenças de definição).
- **Do mundo para o Brasil:** a margem do refino mundial, somada ao preço FOB dos derivados. O
  preço do WHAM não substitui o do NEMS-BR: nos dados de 2000 a 2025, a margem proporcional ao
  Brent, que o NEMS-BR usa, erra menos que a margem fixa do WHAM (`docs/estimacao/preco_derivados.md`).
- **O resto do mundo** são os três casos do IEO2023, interpolados para o Brent da rodada.
- **O Brent não é resultado** nesta rodada. A `nems_weps_brent`, abaixo, o calcula.
- Resultados: `docs/comparacao/nems_weps.md`.
- **O que a rodada mostra:** a volta é pequena, porque a margem do WHAM é pelo custo médio e varia
  menos de US$ 1 por barril. Já a referência de Brent do NEMS-BR, um cenário sintético que cai para
  US$ 57 em 2050, pede 39 milhões de b/d da Opep do Oriente Médio com a demanda do IEO2023. A
  capacidade sustentável desses cinco países era de 27,9 milhões em julho de 2025, segundo a AIE
  (https://www.iea.org/reports/oil-market-report-july-2025). Esse Brent e essa demanda não combinam.
- No fim do horizonte, com o Brent baixo, falta GLP na China (até 1,1 milhão de b/d). É a mesma falha
  do caso de preço baixo da EIA.

### Transportes do resto do mundo: `eletricos_mundo` (W3, opcional)

A W3 calcula a demanda mundial por setor. Ela é opcional também dentro das rodadas com o mundo: por
padrão (`eia`), a demanda do IEO2023 entra pronta, e o tempo e o resultado são os de sempre.

O primeiro setor é o de transportes. O módulo da EIA, em Fortran, foi traduzido para Python e bate com o
original em 0,003% (`docs/comparacao/weps_transportes.md`; equações em
`docs/rastreabilidade/weps_transportes.md`). A entrada `eletricos_mundo` troca as vendas de carros
elétricos no resto do mundo pelas do *Global EV Outlook 2026* da AIE:

```bash
nems rodar config/rodadas/nems_weps.yaml --entrada eletricos_mundo=politicas_declaradas
```

| Diferença para a EIA, milhões de b/d de derivados | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|
| `politicas_atuais` | −0,2 | −0,5 | −1,0 | −1,4 |
| `politicas_declaradas` | −0,2 | −0,8 | −1,7 | −3,0 |

- A parcela de elétricos e plug-in nas vendas mundiais de 2035 passa de 33% para 44% (`politicas_atuais`)
  ou 50% (`politicas_declaradas`).
- A China e o Sudeste Asiático puxam a queda. Nos EUA é o contrário: a AIE vê menos elétricos que a EIA
  de 2023, e o consumo de gasolina sobe.
- A Opep do Oriente Médio, que fecha o balanço, absorve quase toda a diferença.

Indústria, eletricidade, carvão, emissões e o tratamento próprio dos EUA continuam prontos do IEO2023.

### Velocidade: `partida_wham`

O WHAM resolve o mesmo ano muitas vezes, com números um pouco diferentes. Ele é montado uma vez por
ano, e só os números mudam. A entrada `partida_wham` diz de onde cada resolução começa:

- `fria` (padrão): do zero. O resultado só depende das entradas do problema.
- `quente`: da solução anterior. O custo ótimo é o mesmo, mas alguns problemas têm mais de uma solução
  com esse custo (por exemplo, petróleo leve ou médio da mesma região), e qual delas sai depende das
  resoluções anteriores.

Medido em 26/12/2026, de 2026 a 2050, numa máquina de dois núcleos:

| Rodada | Antes | `fria` | `quente` |
|---|---|---|---|
| `nems_weps` | 168 s | 111 s | 57 s |
| `nems_weps_brent` | 417 s | 257 s | 85 s |

A `fria` dá os mesmos resultados de antes, valor a valor. Na `quente`, a produção mundial de petróleo e
a de cada região (até 0,2%) e o Brent (até 0,2%) quase não mudam. Mudam a divisão entre tipos de
petróleo, o refino por região (até 2% do maior), a margem do refino (até US$ 0,42 por barril) e, em alguns
anos, o custo marginal da eletricidade, em cerca de 5% (em 2040, na `nems_weps`, de R$ 151 para
R$ 159/MWh; antes das 100 faixas do valor da água, de 136 para 176, ver `docs/rastreabilidade/emm.md`). Ela serve para explorar cenários; para comparar com as rodadas de referência, use a `fria`.

### Brent pela capacidade da Opep do Oriente Médio

- `config/rodadas/nems_weps_brent.yaml` (cerca de 5 minutos) usa o cenário de Brent como piso. Se a
  produção pedida a Arábia Saudita, Iraque, Emirados, Kuwait e Irã passa da capacidade, o Brent sobe
  até caber. Resultados em `docs/comparacao/brent_endogeno.md`.
- Entradas: `capacidade_opep` (a da AIE ou um número) e `crescimento_capacidade_opep` (% ao ano).
- **Enquanto sobra capacidade, o preço ainda é o do cenário sintético.** A regra não faz o preço cair
  e não descreve a política de cotas da Opep.
- **A reação do mundo é emprestada da EIA:** quanto a demanda cai e os Estados Unidos produzem a mais
  sai da comparação entre os três casos do IEO2023. São reações de longo prazo, usadas ano a ano; um
  aperto repentino daria um salto de preço maior.
- **O Brent de US$ 121 em 2050 fica perto dos US$ 120 da referência da EIA.** Não é confirmação
  independente: nesse caso a EIA também tem a Opep do Oriente Médio perto de 28 milhões de b/d.
- **A capacidade da AIE é de petróleo cru**, e a produção do WHAM inclui condensado. Isso faz o aperto
  chegar um pouco antes.
- **A crise de 2026 no Golfo não está no modelo.** A AIE mantém a capacidade nominal de Arábia
  Saudita, Iraque, Kuwait e Irã (https://www.iea.org/reports/oil-market-report-december-2026), mas a
  produção de 2026 ficou bem abaixo da de 2025.
