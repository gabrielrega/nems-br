# Rastreabilidade do WEPS, etapa W2: WHAM

**Fonte:** `Source/models/WHAM/` do pacote público do WEPS do IEO2023 (SHA-256
`dc34fd80…7feb36c`): `WHAM.ams` (o modelo, em AIMMS), `wham.py` (preparo e gravação) e as
tabelas de `data/` e `Inputs/`. Os números de linha abaixo são do `WHAM.ams`, salvo indicação.
Nada do código nem das tabelas fica no repositório.

## O que é

A cada ano, um modelo de menor custo escolhe os fluxos de petróleo (seis tipos), gás, líquidos de
gás natural e derivados entre 21 regiões de oferta, 15 de refino e 19 de demanda, por duto, navio,
trem ou consumo local, e os modos de operação do refino. O original roda no AIMMS com CPLEX; aqui
são Pyomo e HiGHS.

**O Brent entra de fora.** No WHAM, o preço do petróleo não sai do balanço entre oferta e demanda:
é um dado do caso (`WOP`). O bloco que faria o preço reagir à demanda está comentado no
original. O modelo responde quem produz, por onde passa e a que preço chega, **dado** o Brent. A rodada `nems_weps_brent`
acrescenta uma regra própria para achá-lo (WHM-21).

## Matriz

| Nº | Equação | Origem | Status |
|---|---|---|---|
| WHM-1 | Produção de cada tipo ≤ a que a curva de custo da região permite ao Brent do ano (gás: ao Brent de referência) | `SOS_constraint`, `cons_wop`, 1134, 1160 | adaptado: a curva é convexa, e o SOS2 vira um teto; o MIP vira LP |
| WHM-2 | Preço na oferta: Brent × razão do tipo; gás: Brent de referência ÷ razão da região; EUA: Henry Hub; México: Henry Hub + 0,818 US$/MMBtu | `PSUP` | porte |
| WHM-3 | Entregas = demanda por região e produto; o GLP soma o do refino e o do gás; óleo combustível dividido em baixo e alto enxofre | `cons_demand`, 1633; `cons_hgl_demand`, 1639 | porte, com folga penalizada |
| WHM-4 | Petróleo que chega = carga dos processos, por tipo | `cons_oil_import_q`, 1333 | porte |
| WHM-5 | Rendimentos por carga, modo e tipo de refinaria = derivados que saem + estoque | `cons_valid_yield`, 1413; `cons_refinery_export_q`, 1373 | porte |
| WHM-6 | Carga ≤ 93% da capacidade; a utilização varia entre −4 e +2,5 pontos por ano; a região que chega a 93% ganha uma expansão no ano seguinte | `cons_utilization_cap`, 1354; `cons_util_change`, 1362 | porte; capacidade por país |
| WHM-7 | Coqueamento, FCC e hidrotratamento dentro da capacidade das unidades; gás do refino; ganho de volume dos EUA igual ao do AEO | `cons_refinery_capacity`, 1381; 1386; `cons_AEO_refgain_benchmark`, 1660 | porte, com folga (a capacidade é fictícia) |
| WHM-8 | Petróleo: igual ao STEO até 2024 (nos casos de preço, só em 2022, com margem de 2%); depois, −1% a +5% ao ano, com teto por região; a Opep do Oriente Médio fica livre e fecha o balanço; EUA pelo AEO2023 | `cons_STEO_benchmark`, 1714; `cons_side_case_crude_start`, 1718; 1033, 1070, 1089; `cons_AEO_benchmark`, 1647 | porte |
| WHM-9 | Gás: o aumento do consumo do mundo, fora os EUA, dividido por igual entre as regiões abaixo do teto | `cons_natgas_change`, 1097 | porte |
| WHM-10 | Líquidos de gás natural ≤ gás × razão da região | `cons_ngpl_supply`, 1440 | adaptado: sem o estoque que, no original, deixa o Japão produzir líquidos quase sem gás |
| WHM-11 | Dutos com capacidade; rota de derivado entre 60% e 150% do ano anterior; embargo do petróleo russo na Europa e nos EUA; saldo de gás da Rússia ≤ 16 Bcf/d | 1597, 1605, 1618, 1722, 1726, 1736 | porte |
| WHM-12 | Mínimo de petróleo e gás na oferta, frete, catalisadores e estoque | função objetivo | porte, sem a eletricidade do refino |
| WHM-13 | Preço de saída do refino: custo total da região ÷ derivados entregues, igual para todos os produtos; no atacado, mais o frete | `REF_GATE_PRICE`, 1236; `WHOLESALE_PRICE`, 1254 | porte, sem a eletricidade do refino |
| WHM-14 | Ajuste regional = preço de 2021 − preço do modelo em 2021, somado em todos os anos; produto sem preço observado usa o da gasolina mais o diferencial | `calibrate_prices`, 2574 | porte, com o GLP corrigido |
| WHM-15 | Gás com as perdas: arrendamento, planta, liquefação, regaseificação e duto | `wham.py` | porte |
| WHM-16 | Preço do gás no atacado = na chegada + 0,517 US$/MMBtu | `wham.py`, 1200 | porte |
| WHM-17 | Brasil: produção de petróleo e gás do HSM-BR (EP-5 a EP-10) a partir de 2025, com o Brent do WHAM; fica fora da divisão do gás da WHM-9 | própria; papel igual ao do `cons_AEO_benchmark` para os EUA | própria, nas rodadas `weps_w2_brasil` e `nems_weps`; o gás nacional não sai do país |
| WHM-18 | Margem do refino mundial: frete até a refinaria e catalisadores, por barril entregue, fora a América do Sul e Central | derivada da WHM-13 | própria, só em `nems_weps` |
| WHM-19 | Resto do mundo: demandas, produção dos EUA e Henry Hub interpolados entre os casos de referência, preço alto e preço baixo, no log do Brent | restart do IEO2023 | própria, só em `nems_weps` |
| WHM-20 | Preço FOB dos derivados no NEMS-BR: k · Brent + (margem do ano − margem de 2025) | IEM-14 mais WHM-18; `docs/estimacao/preco_derivados.md` | própria, só em `nems_weps` |
| WHM-21 | Brent = o do cenário ou, se a produção pedida à Opep do Oriente Médio passar da capacidade, o menor preço em que ela cabe, até o teto do caso de preço alto | própria; capacidade da AIE (`dados/parametros/weps_capacidade_opep.yaml`) | própria, só em `nems_weps_brent` |
| WHM-22 | Refino do Brasil (`ref_BRZ`) separado do da América do Sul e Central, pela capacidade por país | `ref_proportion_cap.txt`; o original usa a mesma parcela só para repartir o resultado | própria; `refino_brasil: junto` volta ao original |
| WHM-23 | Refino e comércio de derivados do Brasil dados pelo NEMS-BR; o WHAM escolhe só os parceiros | `docs/weps_brasil.md`, passo 2 | própria, só nas rodadas ligadas; `refino: wham` desliga |
| WHM-24 | Se a margem do refino alterna entre dois valores na mesma iteração do ano, fica a média, e o ano só é refeito se as entradas do Brasil mudarem mais de 5% | própria: o LP troca de rota com 0,5 mil b/d de diferença | própria, só em `nems_weps` |
| WHM-25 | Preço do gás na origem, fora dos EUA e do México, depois de 2025: o de 2025 da EIA · Brent da rodada / Brent de 2025 · `gas_mundial` | WHM-2, com o Brent da rodada no lugar do de referência; `docs/estimacao/preco_gas_mundial.md` | própria, só nas rodadas ligadas |
| WHM-26 | Índice do preço mundial do carvão: o do carvão térmico no Japão no IEO2023, interpolado para o Brent da rodada, 2025 = 1; com a W3, vezes a resposta à demanda mundial (W3-14) | preços do IEO2023; `docs/estimacao/preco_carvao.md` | própria, só nas rodadas ligadas |

Implementação: `src/weps/wham.py` (modelo e preços), `wham_dados.py` (tabelas),
`wham_entradas.py` (restart), `wham_modulo.py` (módulo do núcleo), `brasil.py` e `ligacao.py`
(ligação com o NEMS-BR). Testes:
`tests/test_weps_w2.py`.

## Adaptações

- **Duas passadas.** Como no original, cada ano é resolvido duas vezes: a primeira dá a variação da
  produção do mundo, e a segunda a usa para saber que região está no teto. O original faz o
  horizonte inteiro em cada passada; aqui as duas correm juntas, ano a ano, com o mesmo resultado.
- **Capacidade de refino.** A tabela do pacote é fictícia (`crude_cap.txt`). A rodada usa a soma por
  país de outra tabela do mesmo pacote (`ref_proportion_cap.txt`, 90,5 milhões de b/d);
  `capacidade_refino: pacote`, no contrato, volta à fictícia.
- **Tetos de produção.** Os do pacote (`max_prod.txt`, `max_ng_prod.txt`) são fictícios. O do gás passa a
  ser a maior produção projetada pelo GECF (*Global Gas Outlook 2050*, 9ª edição): por país no
  Oriente Médio e, no resto, o total da região repartido pela produção de 2021. A Europa fica com a
  produção de 2021. Os do Brasil, de petróleo e gás, são os picos da rodada de referência do
  NEMS-BR (`scripts/calibrar_tetos_wham.py`). O petróleo das outras regiões segue com os do pacote;
  a Opep do Oriente Médio não tem teto no petróleo. Fontes e valores:
  `dados/parametros/weps_tetos_producao.yaml`. `tetos: pacote`, no contrato, volta aos fictícios.
- **O que esses tetos não são.** São projeções de produção de um cenário, e não capacidade. O GECF
  reúne exportadores de gás e tende a projetar mais gás que outras fontes. O teto é fixo no
  tempo; no Brasil, a rodada `weps_w2_brasil` o troca pela trajetória ano a ano do HSM-BR.
- **Demanda.** Total de líquidos e de gás do restart, menos o consumo do próprio WHAM e os líquidos
  que não vêm do petróleo, repartido entre as sub-regiões pelo PIB (a EIA usa a Oxford Economics,
  paga).
- **Folgas.** Demanda, limites do refino e do gás têm folga com penalidade de até US$ 1.000 por
  barril. As que sobram aparecem na comparação.
- **GLP.** O original soma duas vezes o diferencial de 56 US$/b nas regiões com GLP calibrado. O
  porte não repete.

## Restrições do original que ficaram fora

- Frota de navios e capacidade de GNL (1579 a 1591): nunca limitam. Na segunda passada, a de GNL é o
  fluxo da primeira mais 1,5 Bcf/d.
- Estoque de gás na origem, até 1,5 Bcf/d por região (`cons_natgas_precision`, 1141). O porte não tem
  estoque na origem.
- As que o próprio original desliga na rodada completa (uso mínimo de duto, parcela mínima do GLP do
  refino e produção máxima de gás, entre outras).
- Suavização de três anos dos preços nos casos alto e baixo (`wham.py`, 1228): os preços desses
  casos ainda não são comparados com os da EIA.

## Dados fictícios do pacote

A EIA trocou por valores fictícios o que é pago: capacidade das refinarias e das unidades, produção
máxima de petróleo e de gás e razões de preço do gás. As capacidades das refinarias e os tetos do gás e
do Brasil já foram trocados. Por isso, a etapa não tem portão de ponto fixo:
o portão é a rastreabilidade e a explicação das diferenças (`docs/comparacao/weps_wham.md`).
