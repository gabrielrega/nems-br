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

**(c) Sistema existente.** Contratadas, térmicas inflexíveis da Lei 14.182/2021 e Angra 3
vêm do PDE e ficam constantes depois de 2035. A geração distribuída é do RFM-BR (`rfm.md`) e segue crescendo.

**(d) Ritmo.** O maior acréscimo anual do ONS desde 2006 (eólica, solar, biomassa), o maior passo do PDE (gás e PCH) ou o
dobro dele (bateria), crescendo com a carga. Até 2027 só as
térmicas recontratadas podem entrar; eólica, solar, gás e bateria a partir de 2028; PCH e biomassa, de 2029.

**(e) Potencial.** PCH: 16 GW no total, do PNE 2050
([apresentação do MME à Câmara, 2023](https://www2.camara.leg.br/atividade-legislativa/comissoes/comissoes-permanentes/cme/apresentacoes-em-eventos/apresentacoes-de-convidados-em-2023/13-09-2023-expansao-das-hidreletricas/1_MME.pdf)),
menos as que já existem ou estão contratadas: 8,2 GW. Bagaço: potencial técnico de exportação de 2035 menos a
curva histórica de 2025 (PDE, figura 8-13): 7,5 GW. Eólica e solar não têm teto: ficam mais caras. Hidrelétricas grandes não são candidatas.

**(f) Mês, não hora.** O despacho é mensal. A bateria só vale pela potência, porque o modelo não vê a sobra solar do meio-dia
nem a rampa do fim da tarde. Pelo mesmo motivo o corte de eólica e solar sai subestimado. O PDE
põe 6,6 GW de armazenamento até 2035; a ECP, zero.

## A água guardada

Até 24/12/2026 o EMM-BR não dava valor à água dos reservatórios, e a ECP foi construída com esse erro conhecido. Agora dá
(`emm.md`, nota a). Na referência:

- o custo marginal do despacho deixa de saltar entre zero e o preço de uma térmica: R$ 82/MWh em 2027, 14 em 2030 e 62 em 2035. Com o PIB do PDE, dá R$ 27 em 2030, dentro da faixa de 19 a 47 do PDE (figura 3-28); antes, 608;
- a sobra dos primeiros anos fica guardada: os reservatórios sobem até 2029 e baixam até 2035;
- a ECP adia a energia nova. Com a razão entre carga e consumo parada (`demandas.md`, nota f), que tira 3% da carga de 2035, não
  entra nada além do gás recontratado até 2035.

O `eletricidade_custo_expansao` inclui o investimento e continua a ser a melhor medida nos anos em que há obra. A tarifa não usa
nenhum dos dois (TAR-1 a TAR-3).

## Resultados

Capacidade nova desde 2026, GW:

| | 2030 | 2035 | PDE, 2035 | 2050 | 2035, PIB do PDE | 2050, PIB do PDE |
|---|---:|---:|---:|---:|---:|---:|
| eólica | 0,0 | 0,0 | 13,6 | 26,8 | 17,0 | 151,1 |
| solar centralizada | 0,0 | 0,0 | 5,6 | 0,0 | 0,0 | 65,5 |
| PCH (no PDE, com 3,2 GW de hidrelétricas grandes) | 0,0 | 0,0 | 7,5 | 8,2 | 8,2 | 8,2 |
| biomassa | 0,0 | 0,0 | 3,7 | 7,5 | 6,8 | 7,5 |
| gás recontratado | 0,4 | 5,3 | 7,3 | 7,3 | 7,3 | 7,3 |
| gás novo flexível | 0,0 | 0,0 | 11,7 | 9,6 | 2,5 | 79,1 |
| bateria | 0,0 | 0,0 | 6,6 | 0,0 | 0,0 | 0,2 |

- **O PIB decide a expansão.** Com o da tendência, a carga de 2035 é 21% maior que a de 2025; com o do PDE, 38%. O que já está
  contratado e a geração distribuída cobrem a energia nova até meados da década de 2030.
- **A ponta medida pede menos gás que a do PDE.** O gás novo de 2050 cai de 18,0 para 9,6 GW; com o PIB do PDE, o de 2035 cai de 10,0
  para 2,5. A potência só começa a faltar em 2034 (2,1 GW; 4,3 em 2035).
- **A hidrelétrica na seca é a incerteza maior.** Com a potência de 2021, o requisito de 2035 vai a 13,3 GW e entram 6,7 GW de gás novo.
- **Os leilões de capacidade de 2026 contrataram bem mais**: 19,5 GW em março
  ([CCEE](https://www.ccee.org.br/documents/80415/31119355/InfoLeil%C3%A3o_04-05_LRC.pdf/36409d58-087d-706d-222e-76460e883baa)), dos quais
  8,9 GW de térmicas novas, e 3,0 GW de baterias em dezembro. O modelo não os conhece. A diferença vem da carga menor, do critério (o pior
  de quatro anos, e não um risco calculado) e das térmicas da lei e da resposta da demanda, que ele já conta como contratadas.
- O custo marginal de expansão fica abaixo de R$ 30/MWh por volta de 2030, com sobra de energia.
- O modelo só compara custos: não vê transmissão, corte por hora nem leilões.
- Gás novo e bateria quase empatam no custo da potência: com crédito 1,0 para a bateria, em 2050 entrariam 7,8 GW dela e nenhum gás novo.
- A solar entra pouco mesmo 30% mais barata (2,3 GW em 2050), porque a eólica passou a valer mais na ponta. A eólica cai de 26,8 a 25,3.

## Limites

1. O valor da água sai do histórico (acima); sem horizonte de 30 anos e com uma chuva só.
2. Existentes e contratadas constantes depois de 2035, sem aposentadoria.
3. Sem hora do dia: bateria e corte subestimados.
4. A tarifa não repassa aos demais consumidores a rede que o dono da geração distribuída deixa de pagar. Desde o RFM-BR ela já não
   cobra a anuidade dessas placas (na fase 4 ainda cobra).
5. A razão entre a carga da hora crítica e a carga média fica parada. Ela caiu até 2023, e as regras testadas superestimam (viés de 2% a
   4%): baterias, tarifa por horário e novas cargas podem mudá-la.
6. A potência das hidrelétricas é a que esteve em operação, no pior de quatro anos. Não é um cálculo de risco como o da EPE e o do ONS.
7. As usinas contratadas, as térmicas da lei e a resposta da demanda ainda são as do PDE, sem os leilões de capacidade de 2026.
