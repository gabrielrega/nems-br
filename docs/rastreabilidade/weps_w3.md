# Rastreabilidade do WEPS, etapa W3: a demanda do resto do mundo

**Fontes:** pacote público do WEPS do IEO2023 (o mesmo da W1) e *Annual Energy Outlook 2026* da EIA.
Os transportes têm página própria: `weps_transportes.md`.

## Uma chave só

A entrada `w3` das rodadas `nems_weps` e `nems_weps_brent` vale `desligada` por padrão: a demanda do
resto do mundo é a pronta do IEO2023, e o resultado é idêntico ao de uma versão sem a W3. Com
`ligada`, entram todos os módulos de uma vez. Não há meio-termo. As hipóteses abaixo só valem com ela
ligada, e usá-las sem isso é erro:

| Entrada | Valores | O que muda |
|---|---|---|
| `eletricos_mundo` | `eia`, `politicas_atuais`, `politicas_declaradas` | Vendas de carros de tomada, fora os EUA |
| `pib_mundo` | pontos percentuais por ano | PIB, renda e produção de todas as regiões, desde 2026 |
| `eua_mundo` | `central`, `sem_regras` | Caso do AEO2026 |

## Como a conta funciona

Cada módulo parte do IEO2023 no Brent da rodada e calcula a variação que as hipóteses causam. Sem
hipótese, só os EUA mudam. O Brasil fica fora, porque vem do NEMS-BR.

| Nº | Equação | Origem | Status |
|---|---|---|---|
| W3-1 | Edifícios: Δln Q segue a recursão da W1 na renda por habitante (residencial) ou nos serviços (comercial) | `residential.py`, `commercial.py` | Traduzida |
| W3-2 | Indústria: a energia de cada um dos 18 setores segue a produção bruta dele; o refino é do WHAM | `wepsind.py` | Simplificada |
| W3-3 | Aviação e navegação internacional: elasticidade ao PIB implícita nos casos de PIB alto e baixo | própria | Nova |
| W3-4 | Aquecimento distrital: segue a demanda de calor, com a mesma mistura | `WEPSHeat.py` | Simplificada |
| W3-5 | Eletricidade: Δ de geração e de combustível por fonte = resposta marginal da região × Δ de demanda | IEMM | Substituída |
| W3-6 | Não especificado: mantém a parcela de cada combustível | `unspecified.py` | Traduzida |
| W3-7 | Carvão: importador mantém a parcela importada; exportadores dividem o comércio pelo que exportam | ICMM | Substituída |
| W3-8 | CO2 = (consumo − captura) × fator × parcela queimada | `WEPSGHG.py` | Traduzida |
| W3-9 | EUA: AEO2026 menos o AEO2023 que está no IEO2023, série por série, desde 2025 | `AEOoverwrite.py`, `aeoreader.py` | Atualizada |

**O que foi substituído, e por quê.** O módulo elétrico da EIA (IEMM) roda em GAMS e o de carvão
(ICMM) em AIMMS, os dois com licença paga, que este projeto não usa. No lugar do IEMM entra a resposta
dele: a diferença entre os casos de PIB alto e baixo diz, por região e ano, quanto cada fonte gera a
mais por TWh a mais de demanda. É a mesma ideia já usada na demanda, que interpola os casos de preço.

**A indústria simplificada.** O original projeta a intensidade por métodos estatísticos e a aplica à
produção. Aqui a intensidade é a do resultado dele. A resposta a preço do original quase não age no
IEO2023: a troca de combustíveis só liga com variação de preço acima de 20 vezes.

## Conferência

- Casos do IEO2023: `docs/comparacao/weps_w3.md`. Edifícios, indústria e transportes ficam a menos de
  1 ponto da variação publicada, sem terem usado esses casos.
- CO2: igual ao publicado, fora os EUA.
- Testes: `tests/test_weps_w3.py`.

## Os Estados Unidos

As séries do AEO2026 estão em `dados/base/eua/aeo2026.parquet` (domínio público;
`scripts/atualizar_aeo2026.py`). Elas mudam a demanda, a produção de gás e de líquidos do gás, o
consumo do refino e o Henry Hub que o WHAM recebe. A produção de petróleo segue do WHAM.

- `central` é o *Counterfactual Baseline*, o caso principal da EIA. Ele mantém os limites de emissão de
  2024 para veículos e usinas.
- `sem_regras` retira os dois. Em 2050, a gasolina dos transportes é 54% maior que no central, e ainda
  há carvão nas usinas.
- A edição de 2026 não publica algumas linhas (querosene residencial e os acertos de estatística, por
  exemplo). Nelas, vale o número de 2023.
- O cenário de elétricos da AIE não se aplica aos EUA, porque o AEO2026 já traz a projeção própria.

## Limites

- Os preços de gás, carvão e eletricidade não voltam para a demanda. Isso é a fase 6 do plano.
- A resposta elétrica é a de 2023: não vê a queda de custo da solar e das baterias depois disso.
- Uma mudança grande sai da faixa dos casos de PIB; ali, a resposta marginal é extrapolada.
- No carvão, o repasse aos exportadores exagera a resposta nos casos de PIB: em 2050, 18,6% contra
  14,5% no alto, e −15,8% contra −8,0% no baixo.
- O CO2 é o da queima de combustíveis, sem processos industriais nem uso da terra.
