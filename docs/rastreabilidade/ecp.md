# ECP-BR: expansão da capacidade elétrica (fase 5)

Referência: submódulo *Electricity Capacity Planning* (ECP) do EMM,
[documentação da EIA, AEO2025](https://www.eia.gov/outlooks/aeo/nems/documentation/electricity/pdf/EMM_AEO2025.pdf),
capítulo 3. O ECP do NEMS é um problema linear que minimiza o valor presente de investimento e operação
em 30 anos, em três períodos, com previsão perfeita, margem de reserva fixa por região e crédito de
capacidade por fonte.

O ECP-BR é a versão de um ano desse problema. Usa as mesmas equações do despacho (`emm.md`, ELE-1 a ELE-9)
e acrescenta a capacidade nova como decisão. Rodada: `config/rodadas/fase5.yaml`. Calibração:
`scripts/calibrar_expansao.py`. Comparação com o PDE: `docs/comparacao/pde2035_expansao.md`.

## Matriz

| Nº | Equação no ECP-BR | Origem no ECP | Status | Implementação | Teste |
|---|---|---|---|---|---|
| ECP-1 | min custo do despacho + Σ anuidade_f · N_sf + penalidade · P | função objetivo: investimento e operação a valor presente | adaptada (nota a) | `resolver_despacho` | `test_solar_mais_barata_entra_mais` |
| ECP-2 | Em cada mês m: Σ crédito_fm · N_sf + P ≥ carga na hora crítica com reserva − potência contratada; a soma dos duais é o preço da potência | margem de reserva e crédito de capacidade | adaptada (nota b) | idem | `test_atende_a_carga_e_a_ponta_ate_2050` |
| ECP-3 | N_sf(t) ≥ N_sf(t−1) | capacidade construída não volta | igual, sem aposentadoria (nota c) | `Expansao.rodar` | `test_capacidade_nova_nao_diminui_e_respeita_ritmo_e_potencial` |
| ECP-4 | Σ_s N_sf(t) ≤ Σ_s N_sf(t−1) + ritmo_f · carga(t)/carga(2025), a partir do primeiro ano de cada fonte | encarecimento de curto prazo quando a construção acelera | adaptada (nota d) | idem | idem |
| ECP-5 | Σ_s N_sf ≤ potencial_f: PCH, bagaço e térmicas recontratadas | curvas de oferta de recurso por fonte | adaptada (nota e; eólica e solar, `rfm.md`) | idem | idem |
| ECP-7 | Bateria: Σ_i B_i = N, B_i ≤ faixa_i · carga crítica(t), com crédito c_im decrescente | crédito de capacidade do armazenamento cai com a penetração | adaptada (nota b) | `faixas_bateria`, `resolver_despacho` | `test_bateria_vale_menos_quando_ha_muitas` |
| ECP-6 | Geração nova = N_sf · perfil mensal; o gás novo despacha com o custo variável do existente | fatores de capacidade e despacho das candidatas | adaptada (nota f) | `resolver_despacho` | `test_despacho_usa_a_capacidade_nova` |

## Notas

**(a) Um ano de cada vez.** A cada ano o modelo paga a anuidade inteira e olha só a operação daquele ano.
Não antecipa carga, preço ou custo futuros. O planejamento usa a afluência padrão (média desde 2013), qualquer
que seja a da rodada; a entrada `hidrologia_plano` muda isso. É uma chuva só, sem o risco de seca. Anuidade:
investimento, O&M fixo e transmissão, a 8% ao ano real (hipótese). Eólica e solar sobem de custo conforme gastam o recurso e
ficam mais baratas com o tempo (`rfm.md`).

Os custos não vêm mais do PDE (`scripts/custos_fontes.py`, tabela em `docs/estimacao/custos_eletricos.md`):

- **gás e bateria:** a receita fixa dos leilões de reserva de capacidade de 2026, em reais de 2025. É preço, e não custo. No gás o
  leilão saiu perto do teto, então ele pode embutir lucro; na bateria, 54% abaixo. O gás recontratado, que no PDE custa R$ 430/kW.ano, vai a
  1.746, e a bateria cai de 1.033 a 711. **Esta é a escolha que mais muda o resultado de 2050:** com o gás recontratado pela metade do preço, a
  bateria de 2050 cai de 42 para 11 GW;
- **eólica, solar e PCH:** investimento medido no Brasil em 2025 pela [IRENA](https://www.irena.org/-/media/Files/IRENA/Agency/Publication/2026/Jul/IRENA_TEC_RPGC_2025_Executive_summary_2026.pdf)
  (US$ 1.282, 672 e 2.540 por kW, da imprensa: [Energía Estratégica](https://www.energiaestrategica.com/energiaestrategica/en/notes/latam-desafia-a-asia-en-renovables-brasil-ya-genera-energia-solar-casi-al-coste-de-china) e
  [Canal Solar](https://canalsolar.com.br/custo-nivelado-lcoe-energia-solar-brasil-irena/)). A solar é por kW de painel e vira kW de inversor vezes 1,3
  (hipótese). A PCH da IRENA custa bem mais que a declarada nos leilões, e bate melhor com o preço do A-5 de 2025
  ([R$ 393/MWh](https://cocenergia.substack.com/p/custo-de-capital-elevado-limita-desagio)): a conta daqui dá 300;
- **bagaço:** investimento declarado nos leilões de 2021 e 2022 (ANEEL), pelo IPCA;
- **transmissão:** a [TUST média de geração](https://movimentoeconomico.com.br/economia/energia/2026/06/29/aneel-conclui-tarifas-de-transmissao-e-ne-sai-favorecido-no-ciclo-2026-2027/)
  de 2026/2027, igual para todas;
- **O&M fixo** de eólica, solar, PCH e bagaço: ainda o parâmetro técnico da EPE (R$ 60 a 110/kW.ano, de 9% a 15% da anuidade; 4% na PCH).

**(b) Potência.** Medida nos dados por hora do ONS, sem o PDE (`docs/estimacao/ponta.md`). O aperto está na hora de maior carga
líquida, a carga menos a eólica e a solar. Com as placas nos telhados, ela passou das 15h para as 18h às 21h. Para cada mês:

- carga: a razão média de 2023 a 2026 entre a carga dessa hora e a média do ano, vezes a carga do modelo, mais 5% de reserva operativa
  ([EPE, NT DEE 035/17](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-40/topico-67/NT%20DEE%20035_17.pdf));
- hidrelétricas: a maior potência em operação em uma hora do mês, no pior ano de 2023 a 2026. A entrada `cenario_hidraulica` troca por
  `media` ou por `crise` (2021). É um piso, porque máquina parada por falta de carga não aparece;
- térmicas: a potência contratada vezes a disponibilidade medida (gás 0,81, carvão 0,85, nuclear 0,85, óleo 0,76), que vale também
  para o gás novo e o recontratado. Antes, 0,95, tirado do PDE;
- eólica e solar: a geração nas 10 horas críticas do mês sobre a potência (eólica de 0,17 em abril a 0,50 em setembro; solar até 0,05);
- PCH e bagaço: a média do mês. Bateria: até 0,866, a potência contratada sobre a injetada no leilão de 2/12/2026
  ([CCEE](https://www.ccee.org.br/documents/80415/37727269/resumo_vendedor_6LRCAP.pdf/970f7630-51f3-a7f7-6602-a67205b19cae)).

**A bateria vale menos quanto mais baterias há.** As primeiras cortam um pico curto; as seguintes precisam de mais horas do que as quatro que
têm. Medido na carga líquida por hora de 2023 a 2026, cada kW vale 0,86 até 5% da carga crítica, 0,54 entre 10% e 15% e 0,29 entre 30% e
40%. As contratadas (3,5 GW) ocupam a primeira faixa. O perfil do dia fica o de hoje: mais solar estreita o pico da noite e ajudaria a bateria.

A mesma conta feita para trás dá falta de 1 a 5 GW entre junho e outubro de 2021, o ano da crise, antes de somar PCH e bagaço, e folga
pequena em novembro e dezembro de 2023 e em setembro e outubro de 2024. A falta custa R$ 5.000/kW.ano (hipótese alta, para só faltar
quando nada pode entrar).

**(c) Sistema existente e contratado.** Sem o PDE desde 24/12/2026 (`docs/estimacao/contratadas.md`, `scripts/contratadas.py`). As
usinas vêm do cadastro da ANEEL (SIGA) e da lista do ONS; as obras, do acompanhamento da ANEEL (RALIE), com a data prevista pela
fiscalização; os contratos, dos leilões de energia desde 2005 e dos de reserva de capacidade de 2021 a dezembro de 2026.

- **Entra** o projeto em obra, ou com contrato de leilão e obra não paralisada. Ficam de fora 52 GW de solar e 13 de eólica com outorga e
  sem obra nem contrato, a resposta da demanda do PDE e Angra 3, que a ANEEL lista como parada e sem data.
- **Lei 14.182/2021.** O PDE conta com 7,2 GW de térmicas inflexíveis em 2032. A
  [Lei 15.269/2025](https://www.gov.br/mme/pt-br/acesso-a-informacao/legislacao/leis/lei-n-15-269-2025.pdf) revogou a obrigação de contratá-las
  ([resumo](https://www.bmalaw.com.br/conteudo/energia/informativos-e-newsletters/novo-marco-do-setor-eletrico-sancionada-lei-n-152692025-promove-alteracoes-em-leis-centrais-do-setor-de-energia-eletrica-e-de-petroleo-e-gas)).
  Ficam os 0,75 GW já contratados em 2022: Azulão II e IV e Manaus I.
- **Todo contrato acaba no prazo.** A usina a gás passa então à lista das que a ECP pode recontratar, pagando O&M e encargos; a óleo sai.
  O carvão nacional vai até 2040, por lei.
- **Reserva de capacidade.** Conta a potência contratada. A receita fixa vai para a tarifa (`precos.md`, nota g). O resultado das baterias é
  provisório até a habilitação.

A geração distribuída é do RFM-BR (`rfm.md`) e segue crescendo.

**(d) Ritmo.** A maior entrada em um ano, das que já operaram desde 2001 (ANEEL) ou das que têm contrato, crescendo com a carga: 4,9 GW de
eólica (2023), 5,7 de solar (2024), 1,6 de biomassa (2010), 0,7 de PCH (2008), 5,6 de gás novo e 3,5 de bateria (leilões de 2026 para 2028).
Primeiro ano (hipótese, decisão em 2027): solar e bateria em 2028; eólica, gás e bagaço em 2029; PCH em 2031. As térmicas recontratadas, desde 2027.

**(e) Potencial.** PCH: 16 GW no total, do PNE 2050
([apresentação do MME à Câmara, 2023](https://www2.camara.leg.br/atividade-legislativa/comissoes/comissoes-permanentes/cme/apresentacoes-em-eventos/apresentacoes-de-convidados-em-2023/13-09-2023-expansao-das-hidreletricas/1_MME.pdf)),
menos as que já existem ou estão contratadas: 8,2 GW. Bagaço: acompanha a cana do modelo (`rfm.md`, RFM-4), de 9,2 GW em 2026 a 6,9 em 2050. Quem já
construiu mais do que a cana sustenta gera menos. Eólica e solar não têm teto: ficam mais caras. Hidrelétricas grandes não são candidatas.

**(f) Mês, não hora.** O despacho é mensal. A bateria só vale pela potência, porque o modelo não vê a sobra solar do meio-dia
nem a rampa do fim da tarde. Pelo mesmo motivo o corte de eólica e solar sai subestimado. O PDE
põe 6,6 GW de armazenamento até 2035; a ECP, zero além dos 3,5 já contratados.

## A água guardada

Até 24/12/2026 o EMM-BR não dava valor à água dos reservatórios, e a ECP foi construída com esse erro conhecido. Agora dá
(`emm.md`, nota a). Na referência:

- o custo marginal do despacho deixa de saltar entre zero e o preço de uma térmica: R$ 47/MWh em 2027, 20 em 2030 (a faixa do PDE é 19 a 47, figura 3-28) e 229 em 2035;
- a sobra dos primeiros anos fica guardada: os reservatórios sobem até 2029 e baixam até 2035;
- a ECP adia a energia nova: nada relevante entra até 2034.

O `eletricidade_custo_expansao` inclui o investimento e continua a ser a melhor medida nos anos em que há obra. A tarifa não usa
nenhum dos dois (TAR-1 a TAR-3).

## Resultados

Capacidade nova desde 2026, GW:

| | 2030 | 2035 | PDE, 2035 | 2050 | 2035, PIB do PDE | 2050, PIB do PDE |
|---|---:|---:|---:|---:|---:|---:|
| eólica | 0,0 | 0,0 | 13,6 | 52,6 | 23,0 | 158,6 |
| solar centralizada | 0,0 | 0,0 | 5,6 | 0,0 | 0,0 | 53,8 |
| PCH (no PDE, com 3,2 GW de hidrelétricas grandes) | 0,0 | 0,0 | 7,5 | 6,2 | 0,9 | 8,2 |
| biomassa | 0,0 | 1,9 | 3,7 | 8,2 | 9,5 | 10,9 |
| gás recontratado | 0,1 | 0,0 | 7,3 | 9,1 | 0,0 | 32,8 |
| gás novo flexível | 0,0 | 0,0 | 11,7 | 0,0 | 0,0 | 32,3 |
| bateria | 0,0 | 0,0 | 6,6 | 41,9 | 0,5 | 67,7 |

As linhas do PDE não incluem os leilões de 2026, que aqui já estão no sistema contratado.

- **Os leilões de 2026 cobrem a potência até 2036.** Com o PIB da tendência e a hidrelétrica no pior de quatro anos, sobram 12 a 13 GW entre 2029 e
  2032, no mês mais apertado. Depois de 2036 os contratos vencem. Quem repõe a potência é sobretudo a bateria, porque o leilão dela saiu a um
  terço do preço do gás: 42 GW em 2050, contra 9,1 de gás recontratado.
- **Mesmo com a hidrelétrica como em 2021** quase basta: entram 1,7 GW de gás recontratado e 1,9 de bateria até 2035.
- **O PIB decide a energia.** Com o da tendência, a carga de 2035 é 21% maior que a de 2025; com o do PDE, 38%, e a eólica nova passa de 0 a 23 GW.
- **Eólica mais cara chega mais tarde e passa do que entrava antes.** Em 2035 não entra nenhuma, e a água e o gás fecham a conta. Em 2050 entram 53 GW, em
  parte porque ela também entrega potência, que ficou cara, e o custo marginal do despacho cai a R$ 11/MWh.
- Com a solar 30% mais barata, entram 6,1 GW dela em 2035 e 18,1 em 2050, e a eólica de 2050 cai de 52,6 a 47,6.
- O modelo só compara custos: não vê transmissão nem corte por hora.

## Limites

1. O valor da água sai do histórico (acima); sem horizonte de 30 anos e com uma chuva só.
2. As usinas não envelhecem: a térmica recontratada em 2050 pode ter 50 anos. Eólica e solar também não saem.
3. Sem hora do dia: corte subestimado, e a bateria não ganha com a energia que desloca.
4. A tarifa não repassa aos demais consumidores a rede que o dono da geração distribuída deixa de pagar. Desde o RFM-BR ela já não
   cobra a anuidade dessas placas (na fase 4 ainda cobra).
5. A razão entre a carga da hora crítica e a carga média fica parada. Ela caiu até 2023, e as regras testadas superestimam (viés de 2% a
   4%): baterias, tarifa por horário e novas cargas podem mudá-la.
6. A potência das hidrelétricas é a que esteve em operação, no pior de quatro anos. Não é um cálculo de risco como o da EPE e o do ONS.
7. As usinas dos leilões entram na data prevista pela ANEEL. Mais da metade das térmicas novas ainda não começou a obra, e o leilão de março de 2026
   é contestado na Justiça e no TCU. Se atrasarem, a potência aperta antes.
8. As usinas novas a gás se repartem entre os subsistemas como as existentes; o leilão contratou mais no Nordeste.
9. A bateria de 2050 supõe o perfil do dia de 2023 a 2026 e recarga sempre disponível. O custo dela na energia (perdas) não entra.
10. O preço do gás nos leilões de 2026 vale para sempre. Com mais disputa ele cairia, e as térmicas voltariam (tabela de sensibilidade em
    `docs/comparacao/pde2035_expansao.md`).
