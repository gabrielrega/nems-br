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

## Teste retroativo

O HSM-BR com o PDE da época (PDE 2019 em 2010, PDE 2021 em 2012) está em `docs/retro.md` ("Petróleo e
gás"), e o desempenho de 13 edições do PDE como referência, em `docs/estimacao/referencia_pde.md`. A nota (c)
é a hipótese que mais pesa: até a edição de 2027, seguir o PDE errou o petróleo mais do que manter o nível
do ano base. As edições desde 2020 erram bem menos no petróleo; no gás, a parte reinjetada continua a ser o
problema. A resposta a preço (EP-1) atua na direção certa e explica pouco do erro.
