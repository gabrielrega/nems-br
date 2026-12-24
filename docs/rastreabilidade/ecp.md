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
| ECP-6 | Geração nova = N_sf · perfil mensal; o gás novo despacha com o custo variável do existente | fatores de capacidade e despacho das candidatas | adaptada (nota f) | `resolver_despacho` | `test_despacho_usa_a_capacidade_nova` |

## Notas

**(a) Um ano de cada vez.** A cada ano o modelo paga a anuidade inteira e olha só a operação daquele ano.
Não antecipa carga, preço ou custo futuros. O planejamento usa a afluência padrão (média desde 2013), qualquer
que seja a da rodada; a entrada `hidrologia_plano` muda isso. É uma chuva só, sem o risco de seca. Anuidade:
investimento, O&M fixo e encargos do PDE 2035 (figuras 3-19 a 3-21), a 8% ao ano real (hipótese). Eólica e solar
partem do custo da faixa 2, sobem de faixa conforme gastam o recurso e ficam mais baratas com o tempo (`rfm.md`).

**(b) Potência.** Medida nos dados por hora do ONS, sem o PDE (`docs/estimacao/ponta.md`). O aperto está na hora de maior carga
líquida, a carga menos a eólica e a solar. Com as placas nos telhados, ela passou das 15h para as 18h às 21h. Para cada mês:

- carga: a razão média de 2023 a 2026 entre a carga dessa hora e a média do ano, vezes a carga do modelo, mais 5% de reserva operativa
  ([EPE, NT DEE 035/17](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-40/topico-67/NT%20DEE%20035_17.pdf));
- hidrelétricas: a maior potência em operação em uma hora do mês, no pior ano de 2023 a 2026. A entrada `cenario_hidraulica` troca por
  `media` ou por `crise` (2021). É um piso, porque máquina parada por falta de carga não aparece;
- térmicas: a potência contratada vezes a disponibilidade medida (gás 0,81, carvão 0,85, nuclear 0,85, óleo 0,76), que vale também
  para o gás novo e o recontratado. Antes, 0,95, tirado do PDE;
- eólica e solar: a geração nas 10 horas críticas do mês sobre a potência (eólica de 0,17 em abril a 0,50 em setembro; solar até 0,05);
- PCH e bagaço: a média do mês. Bateria: 0,866, a potência contratada sobre a injetada no leilão de 2/12/2026
  ([CCEE](https://www.ccee.org.br/documents/80415/37727269/resumo_vendedor_6LRCAP.pdf/970f7630-51f3-a7f7-6602-a67205b19cae)).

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

**(d) Ritmo.** O maior acréscimo anual do ONS desde 2006 (eólica, solar, biomassa), o maior passo do PDE (gás e PCH) ou o
dobro dele (bateria), crescendo com a carga. Em 2026 nada entra e em 2027 só as
térmicas recontratadas; eólica, solar, gás e bateria a partir de 2028; PCH e biomassa, de 2029.

**(e) Potencial.** PCH: 16 GW no total, do PNE 2050
([apresentação do MME à Câmara, 2023](https://www2.camara.leg.br/atividade-legislativa/comissoes/comissoes-permanentes/cme/apresentacoes-em-eventos/apresentacoes-de-convidados-em-2023/13-09-2023-expansao-das-hidreletricas/1_MME.pdf)),
menos as que já existem ou estão contratadas: 8,2 GW. Bagaço: potencial técnico de exportação de 2035 menos a
curva histórica de 2025 (PDE, figura 8-13), menos o que está em obra: 6,4 GW. Eólica e solar não têm teto: ficam mais caras. Hidrelétricas grandes não são candidatas.

**(f) Mês, não hora.** O despacho é mensal. A bateria só vale pela potência, porque o modelo não vê a sobra solar do meio-dia
nem a rampa do fim da tarde. Pelo mesmo motivo o corte de eólica e solar sai subestimado. O PDE
põe 6,6 GW de armazenamento até 2035; a ECP, zero.

## A água guardada

Até 24/12/2026 o EMM-BR não dava valor à água dos reservatórios, e a ECP foi construída com esse erro conhecido. Agora dá
(`emm.md`, nota a). Na referência:

- o custo marginal do despacho deixa de saltar entre zero e o preço de uma térmica: R$ 47/MWh em 2027, 20 em 2030 (a faixa do PDE é 19 a 47, figura 3-28) e 178 em 2035;
- a sobra dos primeiros anos fica guardada: os reservatórios sobem até 2029 e baixam até 2035;
- a ECP adia a energia nova: nada entra até 2032.

O `eletricidade_custo_expansao` inclui o investimento e continua a ser a melhor medida nos anos em que há obra. A tarifa não usa
nenhum dos dois (TAR-1 a TAR-3).

## Resultados

Capacidade nova desde 2026, GW:

| | 2030 | 2035 | PDE, 2035 | 2050 | 2035, PIB do PDE | 2050, PIB do PDE |
|---|---:|---:|---:|---:|---:|---:|
| eólica | 0,0 | 5,3 | 13,6 | 46,6 | 20,5 | 150,7 |
| solar centralizada | 0,0 | 0,0 | 5,6 | 0,0 | 0,0 | 95,2 |
| PCH (no PDE, com 3,2 GW de hidrelétricas grandes) | 0,0 | 0,0 | 7,5 | 8,2 | 8,2 | 8,2 |
| biomassa | 0,0 | 1,1 | 3,7 | 6,4 | 5,8 | 6,4 |
| gás recontratado | 0,1 | 0,1 | 7,3 | 32,8 | 0,1 | 32,8 |
| gás novo flexível | 0,0 | 0,0 | 11,7 | 2,7 | 0,0 | 77,8 |
| bateria | 0,0 | 0,0 | 6,6 | 0,0 | 0,0 | 5,9 |

As linhas do PDE não incluem os leilões de 2026, que aqui já estão no sistema contratado.

- **Os leilões de 2026 cobrem a potência até 2036.** Com o PIB da tendência e a hidrelétrica no pior de quatro anos, sobram 12 a 13 GW entre 2029 e
  2032, no mês mais apertado. Depois de 2036 os contratos vencem e a ECP recontrata as mesmas usinas.
- **Mesmo com a hidrelétrica como em 2021** quase basta: entram 1,3 GW de gás novo e 1,7 de recontratado até 2035.
- **O PIB decide a energia.** Com o da tendência, a carga de 2035 é 21% maior que a de 2025; com o do PDE, 38%, e a eólica nova passa de 5,3 a 20,5 GW.
- **Sem as térmicas inflexíveis da lei, falta energia barata mais cedo.** O gás gera 4,4 GW médios em 2035, contra 7,7 com elas, e a eólica ocupa parte do lugar.
- Com a solar 30% mais barata, entram 6,6 GW dela em 2035 e 20,1 em 2050, e a eólica de 2050 cai de 46,6 a 34,0.
- O modelo só compara custos: não vê transmissão nem corte por hora.

## Limites

1. O valor da água sai do histórico (acima); sem horizonte de 30 anos e com uma chuva só.
2. As usinas não envelhecem: a térmica recontratada em 2050 pode ter 50 anos. Eólica e solar também não saem.
3. Sem hora do dia: bateria e corte subestimados.
4. A tarifa não repassa aos demais consumidores a rede que o dono da geração distribuída deixa de pagar. Desde o RFM-BR ela já não
   cobra a anuidade dessas placas (na fase 4 ainda cobra).
5. A razão entre a carga da hora crítica e a carga média fica parada. Ela caiu até 2023, e as regras testadas superestimam (viés de 2% a
   4%): baterias, tarifa por horário e novas cargas podem mudá-la.
6. A potência das hidrelétricas é a que esteve em operação, no pior de quatro anos. Não é um cálculo de risco como o da EPE e o do ONS.
7. As usinas dos leilões entram na data prevista pela ANEEL. Mais da metade das térmicas novas ainda não começou a obra, e o leilão de março de 2026
   é contestado na Justiça e no TCU. Se atrasarem, a potência aperta antes.
8. As usinas novas a gás se repartem entre os subsistemas como as existentes; o leilão contratou mais no Nordeste.
9. Do PDE ainda vêm os custos por fonte, o ritmo máximo do gás, da PCH e da bateria e o potencial do bagaço.
