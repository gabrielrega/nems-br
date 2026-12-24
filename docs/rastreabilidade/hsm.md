# Rastreabilidade do HSM-BR (produção de petróleo e gás natural)

**Fonte do método:** Hydrocarbon Supply Module (HSM) do NEMS, versão AEO2025, escrito em
Python; o submódulo de águas profundas é `models/hsm/offshore.py` (SHA-256
`5c7ddbaf…5e4841`, no repositório [EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit
`1bfbb2af`). A conferência com a documentação em PDF do HSM ainda não foi feita.

Nenhum trecho do código nem dos dados da EIA é copiado para este repositório: só as fórmulas
e a referência de linha.

## Como o HSM offshore funciona no NEMS e o que o HSM-BR faz nesta etapa

No HSM offshore, os campos em produção seguem curvas de declínio (`run_producing_resources`,
linha 779; `run_producing_production`, linha 1013). Os campos descobertos e não descobertos
são candidatos a desenvolvimento: para cada um, o módulo calcula custos de exploração,
plataforma, desenvolvimento e operação (linhas 1684–1946), monta o fluxo de caixa com o preço
esperado e calcula o VPL (`run_cash_flow`, linha 2196); os campos com VPL positivo são
escolhidos em ordem de VPL até esgotar as sondas disponíveis (`select_fields`, linha 2239).
A perfuração exploratória responde a preços defasados (`determine_nfws`, linha 1388).

O Brasil não tem dados públicos de custo por projeto no formato que esse cálculo exige. O
HSM-BR desta etapa usa a mesma divisão por maturidade dos recursos que o PDE 2035 publica e
aplica a resposta a preço só às classes que ainda dependem de decisão de investimento, com
defasagem. É uma versão provisória: a próxima é o fluxo de caixa por projeto, com os dados
públicos dos planos de desenvolvimento aprovados pela ANP.

## Matriz

| Nº | Equação no HSM-BR | Origem no HSM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| EP-1 | `Q_c(t) = Q_ref,c(t) · (Pe/Pe_ref)^ε` para contingente e não descobertos; ε = 0,25 | seleção de campos por VPL, `select_fields` (2239), com o preço esperado | adaptada (nota a) | `ProducaoEP.rodar`, `resposta_preco` | `test_resposta_preco_tem_a_elasticidade_do_iem`, `test_resposta_ao_brent_so_depois_da_defasagem` |
| EP-2 | Preço esperado: média do Brent de t−7 a t−3 | preços defasados, `determine_nfws` (1388) e `load_prices` (1608) | adaptada (nota b) | `preco_esperado` | `test_preco_esperado_e_a_media_da_janela` |
| EP-3 | Reserva (campos em produção e projetos contratados) segue a referência do PDE | declínio dos campos em produção, `run_producing_production` (1013) | substituída pela trajetória do PDE | `ProducaoEP.rodar` | `test_com_o_brent_do_pde_a_producao_e_a_do_pde` |
| EP-4 | Gás natural líquido de cada classe acompanha o petróleo da classe | produção de gás associado por campo | adaptada | `ProducaoEP.rodar` | `test_portao_ep_ano_base_igual_a_anp` |

## Notas

**(a) Resposta a preço.** Sem custos por projeto, o VPL vira uma elasticidade aplicada à
produção de referência das classes não contratadas. O valor (0,25) é o da oferta mundial no
IEM da EIA (`intallin.xml`, AEO2025), não uma estimativa para o Brasil. O efeito total é
pequeno até 2030 e cresce depois, quando as classes novas passam a pesar.

**(b) Defasagem.** A janela de t−7 a t−3 é uma hipótese do modelo para o tempo entre a decisão
de investimento e a produção; pode ser mudada em `scripts/calibrar_ep.py`. Com ela, a produção
até 2028 não responde a nenhum cenário de Brent, porque depende só de preços até 2025.

**(c) Referência e escala.** Decisão do projeto (dezembro de 2026): a produção fica na escala
da ANP, não na da EPE; as trajetórias do PDE entram só como taxas de crescimento. As
trajetórias por classe são as das figuras 5-2 (petróleo) e 5-6 (gás natural líquido) do PDE
2035, escaladas para a ANP em 2025 (petróleo: 0,982, porque o PDE inclui LGN; gás: 0,922, com o
gás disponível da ANP). O Brent de referência é o do caderno de preços do PDE (figura 14, em
US$ de dezembro de 2024; o modelo o compara com cenários em US$ de 2025 sem ajuste).

**(d) Depois de 2035.** O PDE vai até 2035. A reserva segue a taxa de declínio de 2030–2035 e
as classes novas crescem pelo incremento médio anual de 2031–2035, limitadas ao dobro do nível
de 2035. É uma extrapolação, não uma projeção.

## Fase 5: produção pelas reservas, sem o PDE

A fase 5 troca EP-1 a EP-4 por `src/nemsbr/hsm/reservas.py`. As fases 3 e 4 continuam com o PDE.

| Nº | Equação | Origem no HSM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| EP-5 | 2025 e 2026: produção medida pela ANP (2026, média dos meses publicados) | ano base | nativa | `ProducaoReservas._producao` | `test_portao_anos_observados_iguais_a_anp` |
| EP-6 | Até 2029: `Q(t) = Q(t−1) · g(t)`, com g da previsão das empresas | projetos já anunciados | adaptada (nota e) | idem | `test_trecho_das_empresas_e_depois_fracao_fixa_das_reservas` |
| EP-7 | Depois: `Q(t) = θ · R(t−1)`, com θ de 2029 | declínio dos campos | adaptada (nota f) | idem | idem |
| EP-8 | `R(t) = R(t−1) − Q(t) + D(t)`, reservas totais (3P) | balanço de recursos | nativa | `ProducaoReservas.rodar` | `test_balanco_das_reservas` |
| EP-9 | `D(t) = D₀ · (Pe/P̄)^0,25`, Pe = Brent médio de três anos, P̄ = média real desde 2001 (US$ 93) | descobertas respondem ao preço | adaptada (nota g) | idem | `test_cenarios_de_recursos_e_de_brent` |
| EP-10 | Gás disponível = gás de 2026 × (Q/Q₂₀₂₆)^0,5 | gás associado por campo | adaptada (nota h) | idem | `test_classes_somam_e_gas_segue_o_petroleo` |

**(e) Previsão das empresas.** É a soma dos programas anuais entregues à ANP. Só entra o crescimento de um ano para o
outro: o nível previsto para 2026 ficou 3% abaixo do medido até outubro. Não há edições antigas públicas, então não dá para
testar quanto ela costuma errar.

**(f) Fração das reservas.** θ fica em 6% das reservas totais ao ano. Cada barril novo entra na mesma fila dos antigos: não
há prazo entre descobrir e produzir, nem curva por campo.

**(g) Entrada nas reservas.** D₀ é a média de 2001 a 2025, 1,5 bilhão de barris por ano, com cenários de 2,2 e 0,8. Os anos
variam muito, e a média inclui a descoberta do pré-sal. A resposta ao preço usa a elasticidade da oferta mundial do IEM da
EIA e é hipótese para o Brasil.

**(h) Gás.** O expoente 0,5 é o que errou menos entre três valores redondos. De 2026 a 2029, dá +2,4%; a previsão das
empresas para o gás não reinjetado dá +2,7%. Raia e Sergipe Águas
Profundas entram à parte, no balanço de gás (`ngmm.md`, nota e).

### Resultados

| | 2026 | 2030 | 2035 | 2050 |
|---|---:|---:|---:|---:|
| petróleo, mil b/d | 4371 | 4544 | 4360 | 4014 |
| recursos: alto | 4371 | 4648 | 4900 | 5286 |
| recursos: baixo | 4371 | 4425 | 3758 | 2664 |
| Brent alto | 4371 | 4538 | 4407 | 4207 |
| Brent baixo | 4371 | 4520 | 4198 | 3770 |
| PDE 2035 (extrapolado em 2050) | 4278 | 4859 | 4782 | 3879 |
| gás disponível, milhões m³/d | 65,9 | 67,2 | 65,8 | 63,2 |
| PDE 2035 (extrapolado em 2050) | 68,5 | 103,7 | 117,4 | 119,6 |

- O pico é em 2028, com 4,7 milhões de barris por dia.
- Em 2050, 73% da produção vem de reservas que ainda não existem. De 2026 a 2050 saem 39 bilhões de barris, dos quais 23
  dos 29 bilhões das reservas de 2025.
- O gás é a maior diferença em relação ao PDE, que supõe muito menos reinjeção. A
  linha do modelo não inclui Raia nem Sergipe, que somam 27 em 2035 (`ngmm.md`, nota e).

## Teste retroativo

O HSM-BR das fases 3 e 4 com o PDE da época (PDE 2019 em 2010, PDE 2021 em 2012) está em `docs/retro.md` ("Petróleo e
gás"), e o desempenho de 13 edições do PDE como referência, em `docs/estimacao/referencia_pde.md`. A nota (c)
é a hipótese que mais pesa: até a edição de 2027, seguir o PDE errou o petróleo mais do que manter o nível
do ano base. As edições desde 2020 erram bem menos no petróleo; no gás, a parte reinjetada continua a ser o
problema. A resposta a preço (EP-1) atua na direção certa e explica pouco do erro.
