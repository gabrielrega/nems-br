# Refino sem o PDE (gerado)

Gerado por `scripts/calibrar_refino_fase5.py`. Origem móvel: partidas de 2010 a 2024, até 10 anos à frente, com PIB e capacidade conhecidos.

## Capacidade e carga

A capacidade é a da tabela da ANP, mais as autorizações de 2026 e o plano de negócios da Petrobras (`config/refino_expansoes_fase5.yaml`). A Rnest de 2025 fica no limite da licença ambiental.

| mil b/d | 2025 | 2026 | 2028 | 2030 | 2032 | 2035 |
|---|---:|---:|---:|---:|---:|---:|
| capacidade | 2324,2 | 2347,2 | 2422,6 | 2502,6 | 2625,6 | 2625,6 |
| capacidade, PDE | 2226,0 | 2226,0 | 2226,0 | 2470,0 | 2470,0 | 2470,0 |
| carga máxima | 1952,2 | 2077,3 | 2073,5 | 2141,8 | 2253,4 | 2253,4 |
| carga máxima, PDE | 1952,2 | 1939,6 | 1958,9 | 2173,6 | 2173,6 | 2173,6 |

2026 é o observado de janeiro ao mês 10. Depois, cada refinaria usa a média dos últimos três anos. As capacidades de Refmat, Refap e Potiguar são maiores na ANP que no PDE, com utilização menor: a carga é que se compara.

| média da utilização de | erro da carga total, % | viés, % |
|---|---:|---:|
| 1 ano | 11,5 | 5,2 |
| 2 anos | 11,9 | 5,7 |
| 3 anos (adotada) | 12,0 | 6,1 |
| 5 anos | 11,7 | 6,9 |

As janelas empatam. A de três anos dilui as paradas de manutenção.

## Petróleo nacional na carga

| regra | erro, pontos percentuais |
|---|---:|
| último ano (adotada) | 4,7 |
| média de 3 anos | 5,4 |
| média de 5 anos | 6,1 |
| tendência de 5 anos | 5,3 |

Fica em 91,2%, o de 2026. O PDE a leva a 96% em 2035.

## Derivados fora do transporte

Erro médio do consumo aparente, %. Em negrito, a regra adotada.

| | último ano | média de 3 anos | último ano e PIB | média de 3 anos e PIB |
|---|---:|---:|---:|---:|
| nafta | 10,7 | **10,3** | 14,4 | 15,3 |
| QAV | 16,3 | 14,0 | 16,6 | **14,1** |
| óleo combustível | **31,7** | 28,8 | 34,1 | 32,1 |
| coque | 10,5 | 10,7 | 9,4 | **9,9** |
| asfalto | 24,4 | 22,4 | 22,2 | **20,6** |
| lubrificantes | 11,4 | 9,8 | 9,3 | **7,4** |
| solventes | 93,1 | 90,4 | 91,1 | **88,3** |
| parafinas | 11,9 | 11,3 | 9,9 | **8,3** |

- **QAV:** com e sem PIB empatam, com a pandemia no meio. Fica com o PIB.
- **Óleo combustível:** a média ganha por pouco, mas o consumo cai desde 2021 no balanço da ANP e desde 2010 no BEN. Partir da média daria um salto de 44% em 2026. Fica no último ano.
- **Solventes:** nenhuma regra serve; o volume é pequeno.
