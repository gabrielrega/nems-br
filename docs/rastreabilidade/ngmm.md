# Rastreabilidade do NGMM-BR (gás natural)

**Fonte do método:** Natural Gas Market Module (NGMM) do NEMS, versão AEO2025, escrito em
AIMMS (`models/ngas/mainproject/natgas.ams`, no repositório
[EIAgov/NEMS](https://github.com/EIAgov/NEMS), commit `1bfbb2af`). A conferência com a
documentação em PDF do NGMM ainda não foi feita.

## Como o NGMM funciona no NEMS e o que o NGMM-BR faz nesta etapa

O NGMM representa a rede de gasodutos dos EUA (nós por estado, arcos com capacidade e tarifa),
a oferta de cada região (curvas do HSM), o comércio com Canadá e México, a exportação de GNL e
a demanda dos setores. Ele acha o equilíbrio de fluxos e preços em cada nó e expande a
capacidade dos gasodutos quando compensa.

O NGMM-BR desta etapa é um nó só (a malha nacional, sem separar a malha integrada dos sistemas
isolados). Ele fecha o balanço com as fontes em ordem de mérito: gás nacional, importação por
gasoduto e GNL. Não calcula preço: os custos só ordenam as fontes. A rede, as tarifas e os
preços entram com as demandas setoriais da fase 4, que precisam deles.

## Matriz

| Nº | Equação no NGMM-BR | Origem no NGMM | Status | Implementação | Teste |
|---|---|---|---|---|---|
| GAS-1 | Oferta nacional ao mercado = produção líquida do E&P × (1 − fração absorvida nas UPGNs ou indisponível) | oferta regional vinda do HSM, depois do processamento | adaptada (nota a) | `BalancoGas.rodar` | `test_portao_gas_ano_base` |
| GAS-2 | Importação por gasoduto ≤ potencial; GNL ≤ capacidade de regaseificação (PDE 2035) | importação do Canadá e do México por gasoduto; GNL | adaptada (nota b) | `resolver_gas` | `test_gas_segue_a_ordem_nacional_gasoduto_gnl` |
| GAS-3 | Balanço: nacional + gasoduto + GNL + déficit = demanda; menor custo pela ordem de mérito | equilíbrio de fluxos na rede | adaptada (um nó, sem preço) | `resolver_gas` | `test_gas_aponta_deficit_quando_faltam_fontes` |
| GAS-4 | Demanda = demanda do ano base × índice da demanda média do PDE 2035 (figura 7-6) | demandas dos módulos de consumo | espelho até a fase 4 | `BalancoGas.rodar` | `test_portao_gas_ano_base` |
| GAS-5 | Fase 5: oferta nacional = GAS-1 + gás dos projetos novos | projetos no HSM | adaptada (nota e) | `BalancoGas.rodar` | `test_balanco_e_oferta_nacional` |
| REF-9 | GLP das plantas de gás = GLP de 2025 (BEN) × gás absorvido nas UPGNs / gás absorvido em 2025 | produção de LGN no processamento (módulo de líquidos de gás) | adaptada | `Refino._outros` | `test_portao_gas_ano_base` |

## Notas

**(a) Produção líquida e UPGNs.** A produção líquida é a do E&P (gás disponível da ANP no ano
base, com o crescimento do PDE; na fase 5, o das reservas, EP-10 a EP-14 em `hsm.md`). A fração absorvida nas UPGNs ou indisponível vem da figura
7-7 do PDE (17% em 2025, 24% em 2030); o gás absorvido alimenta o GLP das plantas de gás no
refino, o que aproxima a produção de GLP do PDE (diferença abaixo de 4% de 2026 a 2035).

**(b) Importação no ano base.** O BEN 2025 dá a importação total (16,9 milhões m³/d). A divisão
entre gasoduto e GNL supõe o gasoduto no limite potencial do PDE para 2025 (13 milhões m³/d) e
o resto em GNL. O potencial do gasoduto cai para 5 milhões m³/d em 2030 (figura 7-8).

No teste retroativo (`docs/retro.md`, seção "Balanço de gás"), a ordem de mérito esgota o gasoduto
antes do GNL, e a Bolívia entregou menos que o contrato desde 2016.

**(c) Demanda.** A demanda é a média do PDE (figura 7-6), que já embute um despacho médio das
térmicas. A demanda termelétrica de fato depende da hidrologia, que entra com a eletricidade
na fase 4.

**(d) Unidades.** Milhões de m³ por dia. O BEN mede o gás em tep; a conversão usa a razão
entre a produção do BEN e a da ANP em 2025.

**(e) Oferta na fase 5.** O balanço de 2025 passa a ser o do BEN, com a divisão entre gasoduto e GNL do Anuário da ANP, e os
limites não vêm mais do PDE (`scripts/calibrar_gas_fase5.py`, `docs/estimacao/oferta_gas.md`):

- **Bolívia:** a produção que a YPFB projeta com as reservas provadas menos o consumo interno. Acaba em 2032. No cenário
  `mantida`, fica no nível de 2026.
- **GNL:** a capacidade dos terminais autorizados pela ANP que têm navio.
- **UPGNs:** média de 2023 a 2025, 21% do gás disponível.
- **GAS-5, projetos novos:** Raia desde 2028 e Sergipe Águas Profundas desde 2030, somados à oferta nacional. A partida, o uso
  de 90%, os 12 anos de patamar e a queda de 8% ao ano são hipóteses.

| milhões de m³/d | 2028 | 2030 | 2035 | 2050 |
|---|---:|---:|---:|---:|
| demanda | 61 | 62 | 70 | 60 |
| oferta nacional usada | 57 | 62 | 70 | 60 |
| gás nacional que sobra | 0 | 7 | 6 | 0 |
| gasoduto | 4 | 0 | 0 | 0 |
| GNL | 0 | 0 | 0 | 0 |
| GNL, só com Raia | 0 | 0 | 8 | 8 |
| GNL, sem projetos novos | 1 | 8 | 20 | 14 |
| GNL, sem projetos novos e com a reinjeção parada | 0 | 0 | 10 | 5 |
| GNL, recursos baixos | 0 | 0 | 2 | 17 |
| GNL, PIB do PDE | 0 | 0 | 4 | 28 |

**Reinjetar menos só ajuda se faltar gás.** Com Raia e Sergipe no prazo, manter a parcela reinjetada de 2026 apenas aumenta a sobra (de
6 para 17 em 2035). Sem os dois, corta o GNL de 2035 pela metade.

A demanda caiu 16 milhões de m³/d em 2035 quando saíram as térmicas inflexíveis da Lei 14.182 que não têm contrato (`ecp.md`, nota c). O gás que sobra não
tem destino no modelo: na prática seria reinjetado, ou os projetos atrasariam. O GNL depende quase só de os dois projetos entrarem no prazo. A média do ano também esconde os meses secos, em que as
térmicas puxam GNL mesmo com o ano equilibrado.

**(f) 2026.** O modelo dá uma demanda de 65 milhões de m³/d e importa 13. A ANP mediu 16 de importação de janeiro a outubro (14 na
unidade do balanço), o que põe a demanda perto de 66. As térmicas a gás geram 4,5 GW médios, contra 4,3 do ONS até 22 de dezembro.
