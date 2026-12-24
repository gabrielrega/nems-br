# Oferta de gás da fase 5 (gerado)

Gerado por `scripts/calibrar_gas_fase5.py`. Milhões de m³ por dia, na energia por m³ do gás produzido: 1 m³ de gás seco, importado ou dos projetos, vale 0,885.

## 1. Balanço de 2025

| | com o PDE (até a fase 4) | BEN, ANP e Anuário (fase 5) |
|---|---:|---:|
| gás disponível | 59,8 | 59,8 |
| absorvido nas UPGNs | 11,0 | 12,8 |
| oferta nacional | 48,8 | 47,1 |
| gasoduto | 13,0 | 10,8 |
| GNL | 3,9 | 6,1 |
| demanda do mercado | 65,7 | 64,0 |

## 2. UPGNs

Parte do gás disponível absorvida nas plantas de gás. Origem móvel, partidas de 2013 a 2024, até dez anos; erros em %.

| regra | erro médio | viés |
|---|---:|---:|
| último ano | 9,3 | -5,8 |
| média de 3 anos (adotada) | 8,1 | -5,2 |
| média de 5 anos | 8,9 | -2,5 |
| média desde 2009 | 8,9 | 4,1 |

As diferenças são pequenas. A fração fica em 21,1% depois de 2025.

## 3. Gasoduto da Bolívia

Importação por gasoduto, partidas de 2014 a 2024:

| regra | erro médio | viés |
|---|---:|---:|
| parada | 37,4 | 36,6 |
| tendência de 5 anos | 42,5 | 34,3 |
| tendência de 3 anos | 43,1 | 24,3 |

Nenhuma regra com a própria série presta: todas erram perto de 40%, para cima. A fase 5 usa o que sobra na Bolívia: a produção que a YPFB projeta com as reservas provadas menos o consumo interno (14,2, média de 2023 a 2025), sem passar da exportação prevista para 2026. Não há edições antigas da projeção para testar.

| | 2025 | 2026 | 2028 | 2030 | 2032 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| declinio (referência) | 10,8 | 7,5 | 5,8 | 2,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| mantida: novas reservas ou gás argentino | 10,8 | 7,5 | 7,5 | 7,5 | 7,5 | 7,5 | 7,5 | 7,5 |

## 4. GNL

Limite: a capacidade dos terminais autorizados que têm navio, 111 milhões de m³ por dia de gás seco. Parte deles não está ligada à malha. O limite não aperta na média do ano.

## 5. Projetos novos

Raia e Sergipe Águas Profundas (SEAP) têm investimento decidido e entram à parte do gás que acompanha o petróleo. A previsão que as empresas entregaram à ANP acaba em 2029, antes de Sergipe, e não parece incluir Raia: o gás não reinjetado de Campos cai de 2026 a 2029.

| | 2025 | 2026 | 2028 | 2030 | 2032 | 2035 | 2040 | 2050 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Projeto Raia (Campos) | 0,0 | 0,0 | 3,2 | 12,7 | 12,7 | 12,7 | 12,7 | 6,5 |
| Sergipe Águas Profundas | 0,0 | 0,0 | 0,0 | 3,6 | 14,3 | 14,3 | 14,3 | 8,7 |

Hipóteses: 25% da capacidade no primeiro ano, 75% no segundo; uso médio de 90%; 12 anos no patamar e queda de 8% ao ano depois. O início é o que as empresas anunciam. Cenários (`cenario_projetos_gas`): `todos`, `raia` (o gás de Sergipe não chega à malha, por exemplo se for liquefeito) e `nenhum`.

Pode haver alguma contagem dupla: parte do gás que acompanha o petróleo novo depois de 2029 seria a destes projetos.
