# Rastreabilidade do WEPS, etapa W3: transportes

**Fonte:** pacote público do WEPS do IEO2023 (o mesmo da W1), arquivos `Source/WEPSTran2.f90` (Fortran)
e `Inputs/TranBase.xml` (parâmetros); documentação da EIA: *World Energy Projection System:
International Transportation Energy Demand Determinants Model* (ITEDD). As linhas abaixo são as do
`WEPSTran2.f90`.

## O que cobre, e o que não

- **Cobre:** carros por tecnologia, duas e três rodas, ônibus, trem de passageiros, caminhões, trem de
  carga e navegação doméstica, nas 16 regiões, ano a ano de 2022 a 2050.
- **Segue pronto do IEO2023:** aviação, navegação internacional e gás dos dutos.
- **Fora:** o modelo novo de caminhões, que existe no código, mas está desligado em todas as regiões no
  IEO2023 (`SwitchTR = 0`). O modelo em uso não tem caminhão elétrico.

## É opcional

A entrada `eletricos_mundo` das rodadas `nems_weps` e `nems_weps_brent` vale `eia` por padrão. Nesse caso
a demanda do resto do mundo é a pronta do IEO2023, nada do módulo roda e o resultado é idêntico ao de
antes. Nos cenários da AIE, o módulo roda duas vezes com os mesmos preços, com e sem a hipótese, e só a
**diferença** de consumo entra na demanda do WHAM. A conta mundial de 2022 a 2050 leva 0,2 segundo.

## Matriz

| Nº | Equação | Origem | Status | Implementação |
|---|---|---|---|---|
| WTR-1 | Carros por habitante: curva de Gompertz da renda com ajuste parcial (Dargay, Gately e Sommer, 2007) | PASSMDL, 1325–2031 | Traduzida | `_frota_por_habitante` |
| WTR-2 | Vendas = frota projetada − frota que sobrevive, com mínimo de 25% das do ano anterior | PASSMDL | Traduzida | `_vender` |
| WTR-3 | Carros usados importados, pela renda | PASSMDL | Traduzida | `_usados` |
| WTR-4 | Eficiência de menor custo por tecnologia e norma da frota nova, pelo menor custo marginal | FuelEconomy, 2032–2300 | Traduzida | `_escolher`, `_norma` |
| WTR-5 | Parcela das tecnologias nas vendas: logit no preço do carro, combustível, familiaridade e postos | DoLogit | Traduzida | `_logit` |
| WTR-6 | Limite de 5 pontos por ano na mudança de parcela | LimitShares | Traduzida | `_limitar` |
| WTR-7 | Frota e eficiência por idade e tecnologia | PASSMDL | Traduzida | `_envelhecer` |
| WTR-8 | Postos de cada combustível em relação aos de gasolina | PASSMDL | Traduzida | `_postos` |
| WTR-9 | Gás e eletricidade nos ônibus, por difusão de Bass | TInput, 1250–1322 | Traduzida | `_onibus` |
| WTR-10 | Percurso por habitante: renda, petróleo, emprego e defasagens | PASSMDL | Traduzida | `_percurso` |
| WTR-11 | O que a frota não atende vai para ônibus e trem | PASSMDL | Traduzida | `_passageiros` |
| WTR-12 | Parcela dos carros de tomada deslocada no logito até a meta do cenário | própria | Nova | `_seguir`, `TransporteMundo` |
| WTR-13 | Carga: toneladas-milhas seguem a produção bruta de nove grupos; diesel cede ao gás pelo preço | FreightMdl, 3151–3478 | Traduzida | `_carga` |

As particularidades do original que mudam o número foram mantidas e estão marcadas com "no original" no
código. Exemplos: a lotação dos ônibus cai 10% em 2022, porque o ajuste ao histórico não acha a base; a
norma de consumo ordena só 8 das 16 opções de custo.

## Conferência

- Contra o original em Fortran, compilado e rodado com as mesmas entradas: maior diferença de 0,003%.
- Contra o restart publicado: `docs/comparacao/weps_transportes.md`.
- Testes: `tests/test_weps_w3_transportes.py`.

## A hipótese dos elétricos (WTR-12)

**Dados:** AIE, *Global EV Outlook 2026* (CC BY 4.0), em `dados/parametros/eletricos_mundo.yaml`: a
parcela observada de 2025 e a de 2035 nos cenários de políticas atuais e de políticas declaradas. Entre
os anos, a trajetória é uma reta no logito. Depois de 2035, a distância para a projeção da EIA, no
logito, fica constante. Rússia, Eurásia, Oriente Médio e África não têm número da AIE e seguem a EIA. O
Canadá, a Austrália e, no cenário de políticas atuais, a Coreia só têm o de 2025.

**Só muda a parcela.** A eficiência de cada tecnologia é a da projeção da EIA. No modelo dela, a norma de
consumo vale para a média da frota nova; com mais elétricos, sobra folga e o carro a gasolina piora. Na
China de 2035, ele cairia de 60 para 46 milhas por galão. Isso misturaria duas hipóteses numa só.

**Conferência com números que não entraram na conta** (AIE, 2035): metade das vendas mundiais nos
cenários; o módulo dá 44% no de políticas atuais e 50% no de políticas declaradas.

**Limites:**

- O WHAM não tem setor elétrico: o consumo a mais de eletricidade sai no resultado, mas o gás e o carvão
  para gerá-la, não.
- Só os carros mudam. A AIE atribui 1,3 a 1,5 milhão de b/d de petróleo deslocado em 2035 a caminhões e
  ônibus elétricos, que aqui seguem a EIA.
- Os elétricos do modelo da EIA deslocam menos petróleo por carro que os da AIE, porque os carros a
  gasolina dela rodam menos e são mais eficientes. Leia a queda de demanda como conservadora.
- O etanol misturado à gasolina não muda: a diferença sai toda da gasolina de petróleo.
