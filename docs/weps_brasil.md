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
- **NEMS-BR:** a região sai do NEMS-BR (rodadas `nems_weps` e `nems_weps_brent`; hoje em parte).

## Passos

| Passo | O que é | Critério | Situação |
|---|---|---|---|
| 1 | Separar o refino no WHAM | A soma fica perto da refinaria única e o resto do mundo quase não muda | Feito |
| 2 | Refino do Brasil vindo do NEMS-BR: carga, produção e comércio de derivados | Comércio igual nos dois modelos | A fazer |
| 3 | Fronteira única da região (petróleo, derivados, gás, eletricidade, carvão, PIB, emissões) e tabela de definições | Teste acusa dado do Brasil calculado por parcela da região | A fazer |
| 4 | Demandas do Brasil vindas do NEMS-BR: residencial e comercial primeiro; as outras já nascem separadas na W3 | Definições conciliadas | A fazer |
| 5 | Balanço mundial = NEMS-BR + 15 regiões | Nada contado duas vezes | A fazer |

## Passo 1: refino (WHM-22)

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
