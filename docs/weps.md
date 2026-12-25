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
- As demandas ainda vêm do restart. Quando os outros módulos de demanda existirem (W3), elas
  passam a vir deles, e os preços do WHAM voltam para eles.
- Comparação com o IEO2023 nos casos de referência, preço alto e preço baixo:
  `docs/comparacao/weps_wham.md`. Equações: `docs/rastreabilidade/weps_wham.md`.
- **Tetos de produção.** Os do gás vêm do GECF e os do Brasil, do NEMS-BR
  (`dados/parametros/weps_tetos_producao.yaml`), no lugar dos fictícios do pacote. A diferença
  regional do gás em relação à EIA caiu de 11,5% para 7,1%. A do petróleo subiu de 6,7% para 7,5%,
  porque o Brasil do NEMS-BR produz mais que o do IEO2023. O petróleo das outras regiões segue com
  os tetos do pacote.

### O Brasil do NEMS-BR dentro do WHAM

- A rodada `config/rodadas/weps_w2_brasil.yaml` põe o HSM-BR (o módulo de petróleo e gás da fase 5,
  com a mesma calibração) dentro do WHAM. Os dois recebem o mesmo Brent, que passa de US$ de 2015
  para US$ de 2025 pelo índice de preços ao consumidor dos EUA. A produção do Brasil fica dada, e o
  resto do mundo se ajusta em volta (`docs/comparacao/weps_wham_brasil.md`).
- **É uma ligação de mão única.** O NEMS-BR não recebe nada do WHAM: o consumo e o refino do Brasil
  ainda são os do IEO2023, e os preços internacionais dos derivados no NEMS-BR seguem como estavam.
- **As referências de Brent são diferentes.** A do IEO2023 equivale a US$ 110 por barril em 2035, em
  dólares de 2025; a da rodada de referência do NEMS-BR é US$ 82. Por isso a produção do Brasil aqui
  é maior que a da fase 5.
