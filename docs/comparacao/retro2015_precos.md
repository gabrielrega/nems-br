# Teste retroativo com preços endógenos desde 2015 (fase 5, etapa 2)

Gerado por `scripts/comparar_precos.py`. Leitura em `docs/retro.md`.

Os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV saem dos módulos da projeção, com o Brent, o câmbio e a oferta de etanol realizados e as equações calibradas em 2015. Os demais motores são os da etapa 1, sem tendência. Erros em 2016–2025.

Rodadas: preços realizados `20261227-191333-188374_retro`; endógenos `20261227-191334-012355_retro_precos`.

## Preços ao consumidor

Contra a ANP, em R$ de 2025. Passeio aleatório: o preço de 2015 mantido.

| produto | erro médio | viés | erro em 2025 | erro médio do passeio aleatório | em 2025 |
|---|---:|---:|---:|---:|---:|
| Gasolina C | 5,3% | +1,4% | +0,8% | 8,5% | -8,9% |
| Etanol hidratado | 5,3% | -4,3% | -7,1% | 11,9% | -11,7% |
| Diesel B | 6,0% | -2,3% | -12,9% | 13,9% | -21,5% |
| GLP (botijão) | 13,3% | -13,3% | -17,4% | 20,0% | -24,4% |
| GNV | 8,3% | -7,7% | -11,9% | 20,2% | -25,1% |

| R$ de 2025 | 2015 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gasolina C (R$/l), realizado | 5,67 | 5,75 | 6,39 | 5,82 | 6,90 | 6,23 | 6,23 |
| Gasolina C (R$/l), modelo | 5,67 | 5,32 | 6,28 | 5,67 | 7,80 | 6,74 | 6,28 |
| Etanol hidratado (R$/l), realizado | 3,78 | 4,11 | 4,21 | 4,03 | 5,09 | 4,08 | 4,28 |
| Etanol hidratado (R$/l), modelo | 3,78 | 3,71 | 4,16 | 3,80 | 4,99 | 4,17 | 3,98 |
| Diesel B (R$/l), realizado | 4,79 | 4,70 | 5,07 | 4,66 | 7,57 | 6,24 | 6,10 |
| Diesel B (R$/l), modelo | 4,79 | 4,28 | 5,42 | 4,65 | 7,26 | 5,90 | 5,32 |
| GLP (botijão) (R$/GJ), realizado | 137,19 | 142,51 | 166,05 | 161,74 | 210,14 | 182,31 | 181,37 |
| GLP (botijão) (R$/GJ), modelo | 137,19 | 129,12 | 148,82 | 136,95 | 179,30 | 159,55 | 149,88 |
| GNV (R$/GJ), realizado | 88,12 | 88,02 | 99,34 | 107,31 | 144,43 | 124,01 | 117,71 |
| GNV (R$/GJ), modelo | 88,12 | 78,05 | 102,26 | 88,60 | 140,19 | 115,69 | 103,73 |

## Consumo

Contra o BEN (regiões: vendas da ANP), com preços realizados (etapa 1) e endógenos.

| série | erro médio, realizados | em 2025 | erro médio, endógenos | em 2025 |
|---|---:|---:|---:|---:|
| Residencial | 1,8% | -2,9% | 1,9% | -3,1% |
| Comercial | 4,9% | +3,4% | 5,0% | +3,5% |
| Público | 3,9% | +9,2% | 3,9% | +9,3% |
| Agropecuário | 2,5% | +9,2% | 2,5% | +9,2% |
| Industrial | 2,9% | +3,9% | 2,9% | +4,0% |
| Não energético | 4,2% | +0,6% | 4,2% | +0,6% |
| Setor energético | 8,2% | +14,4% | 16,4% | +24,9% |
| Transportes: gás natural e eletricidade | 15,7% | +21,5% | 14,9% | +24,9% |
| Rodoviário: Gasolina A | 6,2% | -10,0% | 13,2% | -23,7% |
| Rodoviário: Etanol (anidro e hidratado) | 6,1% | -1,7% | 19,8% | +17,2% |
| Rodoviário: Diesel A | 4,8% | -6,8% | 4,7% | -4,9% |
| Rodoviário: Biodiesel | 4,8% | -6,8% | 4,7% | -4,9% |
| Rodoviário (TDM-BR) | 4,1% | -6,6% | 4,4% | -5,5% |
| Biomassa | 3,3% | +0,6% | 8,6% | +7,9% |
| Carvão e outros | 3,6% | -6,6% | 3,6% | -6,6% |
| Derivados de petróleo | 2,6% | +0,7% | 3,7% | -1,7% |
| Eletricidade | 0,7% | -0,8% | 0,9% | -0,5% |
| Gás natural | 9,6% | +23,8% | 9,6% | +24,1% |
| Consumo coberto (total) | 1,7% | +0,9% | 2,6% | +2,1% |
| Norte: gasolina C | 4,6% | -0,7% | 5,0% | -4,8% |
| Norte: etanol hidratado | 18,0% | -2,1% | 85,7% | +32,9% |
| Norte: diesel B | 9,9% | +18,1% | 10,3% | +20,6% |
| Nordeste: gasolina C | 9,0% | +1,9% | 7,0% | -7,2% |
| Nordeste: etanol hidratado | 34,8% | +64,3% | 102,2% | +133,3% |
| Nordeste: diesel B | 6,8% | -8,8% | 6,7% | -6,7% |
| Centro-Oeste: gasolina C | 6,4% | -0,1% | 14,0% | -22,7% |
| Centro-Oeste: etanol hidratado | 5,9% | -6,5% | 28,9% | +30,3% |
| Centro-Oeste: diesel B | 7,1% | -6,4% | 7,4% | -5,3% |
| Sudeste: gasolina C | 8,4% | -17,0% | 19,7% | -35,7% |
| Sudeste: etanol hidratado | 8,5% | +6,5% | 33,7% | +41,5% |
| Sudeste: diesel B | 4,0% | -4,7% | 4,0% | -2,7% |
| Sul: gasolina C | 7,1% | -16,7% | 13,6% | -25,9% |
| Sul: etanol hidratado | 47,4% | +53,0% | 129,8% | +133,2% |
| Sul: diesel B | 7,2% | -12,8% | 7,4% | -10,9% |

Portão (agregados até 3%, setores e regiões até 10%):

- preços realizados: 3 de 6 agregados e 20 de 24 setores e regiões.
- preços endógenos: 2 de 6 agregados e 13 de 24 setores e regiões.
