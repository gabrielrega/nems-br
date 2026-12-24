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
| ECP-2 | Σ crédito_f · N_sf + P ≥ ponta − potência firme contratada; o dual é o preço da potência | margem de reserva e crédito de capacidade | adaptada (nota b) | idem | `test_atende_a_carga_e_a_ponta_ate_2050` |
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

**(b) Potência.** A ponta cresce com a carga do modelo. A potência firme contratada é a ponta do PDE menos o
requisito que ele publica até 2032 (figura 3-15). Depois muda só com as usinas contratadas que entram ou saem, porque o
requisito do PDE passa a incluir a falta de energia, que a ECP já vê no despacho. O crédito da eólica (0,22) e o da solar (0,03)
são a geração média nas 100 horas de maior carga líquida de 2023 a 2025 (ONS); o da biomassa e o da PCH, o pior mês de janeiro
a março. O das térmicas, 0,95, é o menor com que a expansão do próprio PDE atende em 2026 o requisito que ele calcula. A falta custa
R$ 5.000/kW.ano (hipótese alta, para só faltar quando nada pode entrar). Em 2026 faltam 0,6 GW:
a tarifa do modelo cai nesse ano, a carga fica 0,5% acima da do PDE e só o retrofit pode entrar.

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
| eólica | 0,0 | 0,0 | 13,6 | 25,9 | 14,6 | 149,7 |
| solar centralizada | 0,0 | 0,0 | 5,6 | 0,0 | 0,0 | 68,7 |
| PCH (no PDE, com 3,2 GW de hidrelétricas grandes) | 0,0 | 0,0 | 7,5 | 8,2 | 8,2 | 8,2 |
| biomassa | 0,0 | 0,0 | 3,7 | 7,5 | 5,8 | 7,5 |
| gás recontratado | 0,7 | 6,5 | 7,3 | 7,3 | 7,3 | 7,3 |
| gás novo flexível | 0,0 | 0,0 | 11,7 | 18,0 | 10,0 | 86,7 |
| bateria | 0,0 | 0,0 | 6,6 | 0,0 | 0,0 | 0,0 |

- **O PIB decide a expansão.** Com o da tendência, a carga de 2035 é 21% maior que a de 2025; com o do PDE, 37%. O que já está
  contratado e a geração distribuída cobrem a energia nova até meados da década de 2030.
- O custo marginal de expansão fica abaixo de R$ 30/MWh de 2029 a 2032, com sobra de energia.
- Com o PIB do PDE, o gás de 2035 fica perto do gás do PDE porque os dois atendem ao mesmo requisito de potência, com custos do PDE
  e um crédito térmico tirado dele. Não é uma confirmação independente.
- O modelo só compara custos: não vê transmissão, corte por hora nem leilões.
- A escolha entre eólica e solar é sensível: com a solar 30% mais barata, a solar de 2050 vai de zero a 30,3 GW, e a eólica cai
  de 25,9 a 8,1.
- O gás novo de 2050 quase só dá potência: gera quase o mesmo que o de 2035 (7,8 e 7,7 GW médios).

## Limites

1. O valor da água sai do histórico (acima); sem horizonte de 30 anos e com uma chuva só.
2. Existentes e contratadas constantes depois de 2035, sem aposentadoria.
3. Sem hora do dia: bateria e corte subestimados.
4. A tarifa não repassa aos demais consumidores a rede que o dono da geração distribuída deixa de pagar. Desde o RFM-BR ela já não
   cobra a anuidade dessas placas (na fase 4 ainda cobra).
5. A ponta ainda acompanha a carga pela razão do PDE.
