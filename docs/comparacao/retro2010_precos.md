# Teste retroativo com preços endógenos desde 2010 (fase 5, etapa 2)

Gerado por `scripts/comparar_precos.py`. Leitura em `docs/retro.md`.

Os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV saem dos módulos da projeção, com o Brent, o câmbio e a oferta de etanol realizados e as equações calibradas em 2010. Os demais motores são os da etapa 1, sem tendência. Erros em 2011–2025.

Rodadas: preços realizados `20261222-173413-601964_retro2010`; endógenos `20261222-173414-377665_retro2010_precos`.

## Preços ao consumidor

Contra a ANP, em R$ de 2025. Passeio aleatório: o preço de 2010 mantido.

| produto | erro médio | viés | erro em 2025 | erro médio do passeio aleatório | em 2025 |
|---|---:|---:|---:|---:|---:|
| Gasolina C | 9,6% | +9,3% | +5,2% | 5,9% | -3,0% |
| Etanol hidratado | 8,4% | +6,9% | +1,0% | 8,9% | -11,3% |
| Diesel B | 13,6% | -2,5% | -20,9% | 10,9% | -23,0% |
| GLP (botijão) | 11,7% | +1,4% | -12,0% | 12,3% | -17,6% |
| GNV | 12,7% | +5,0% | -9,1% | 13,6% | -17,8% |

| R$ de 2025 | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gasolina C (R$/l), realizado | 6,04 | 5,70 | 5,50 | 5,74 | 6,39 | 5,82 | 6,89 | 6,22 | 6,22 |
| Gasolina C (R$/l), modelo | 6,04 | 6,82 | 6,78 | 5,71 | 6,54 | 6,01 | 7,88 | 6,93 | 6,55 |
| Etanol hidratado (R$/l), realizado | 3,81 | 4,01 | 3,80 | 4,12 | 4,22 | 4,04 | 5,11 | 4,09 | 4,29 |
| Etanol hidratado (R$/l), modelo | 3,81 | 4,42 | 4,55 | 4,16 | 4,55 | 4,19 | 5,31 | 4,52 | 4,34 |
| Diesel B (R$/l), realizado | 4,70 | 4,36 | 4,64 | 4,69 | 5,06 | 4,65 | 7,57 | 6,23 | 6,10 |
| Diesel B (R$/l), modelo | 4,70 | 5,55 | 5,36 | 4,04 | 4,90 | 4,32 | 6,30 | 5,27 | 4,83 |
| GLP (botijão) (R$/GJ), realizado | 149,44 | 137,32 | 133,27 | 142,51 | 166,05 | 161,74 | 210,14 | 182,31 | 181,37 |
| GLP (botijão) (R$/GJ), modelo | 149,44 | 171,84 | 167,44 | 133,31 | 158,33 | 143,26 | 197,05 | 171,96 | 159,68 |
| GNV (R$/GJ), realizado | 96,80 | 90,42 | 87,38 | 88,02 | 99,34 | 107,31 | 144,43 | 124,01 | 117,71 |
| GNV (R$/GJ), modelo | 96,80 | 118,99 | 114,63 | 80,80 | 105,61 | 90,67 | 143,99 | 119,11 | 106,95 |

## Consumo

Contra o BEN (regiões: vendas da ANP), com preços realizados (etapa 1) e endógenos.

| série | erro médio, realizados | em 2025 | erro médio, endógenos | em 2025 |
|---|---:|---:|---:|---:|
| Residencial | 3,1% | -3,3% | 3,2% | -3,5% |
| Comercial | 3,3% | -3,1% | 3,4% | -3,1% |
| Público | 5,3% | -4,5% | 5,2% | -4,3% |
| Agropecuário | 4,3% | +12,5% | 4,3% | +12,5% |
| Industrial | 1,1% | +0,2% | 1,1% | +0,2% |
| Não energético | 6,7% | +6,2% | 6,7% | +6,2% |
| Setor energético | 4,2% | +9,8% | 8,8% | +14,3% |
| Transportes: gás natural e eletricidade | 13,8% | +45,2% | 12,1% | +48,1% |
| Rodoviário: Gasolina A | 5,8% | -3,9% | 11,1% | -12,0% |
| Rodoviário: Etanol (anidro e hidratado) | 4,3% | -3,8% | 9,8% | +4,1% |
| Rodoviário: Diesel A | 8,4% | -12,4% | 8,4% | -12,4% |
| Rodoviário: Biodiesel | 8,4% | -12,4% | 8,4% | -12,4% |
| Rodoviário (TDM-BR) | 3,2% | -8,2% | 4,0% | -8,8% |
| Biomassa | 3,6% | +0,8% | 5,3% | +3,8% |
| Carvão e outros | 6,2% | -10,8% | 6,2% | -10,8% |
| Derivados de petróleo | 2,1% | +2,1% | 2,9% | +0,2% |
| Eletricidade | 5,7% | -9,6% | 5,7% | -9,5% |
| Gás natural | 5,5% | +17,0% | 5,6% | +17,3% |
| Consumo coberto (total) | 1,0% | -1,1% | 0,9% | -0,9% |
| Norte: gasolina C | 7,0% | -15,3% | 10,7% | -17,8% |
| Norte: etanol hidratado | 14,3% | -27,7% | 31,4% | -19,6% |
| Norte: diesel B | 11,1% | -12,4% | 11,1% | -12,4% |
| Nordeste: gasolina C | 12,3% | -25,2% | 17,0% | -29,2% |
| Nordeste: etanol hidratado | 17,2% | +12,8% | 42,7% | +31,2% |
| Nordeste: diesel B | 10,7% | -13,9% | 10,7% | -13,9% |
| Centro-Oeste: gasolina C | 10,4% | +12,3% | 11,4% | +0,2% |
| Centro-Oeste: etanol hidratado | 12,1% | -20,5% | 19,8% | -5,9% |
| Centro-Oeste: diesel B | 21,6% | -32,8% | 21,6% | -32,8% |
| Sudeste: gasolina C | 15,9% | +9,3% | 17,5% | -2,8% |
| Sudeste: etanol hidratado | 6,3% | +1,4% | 23,8% | +19,6% |
| Sudeste: diesel B | 2,4% | -0,0% | 2,4% | -0,0% |
| Sul: gasolina C | 3,8% | -9,3% | 8,2% | -14,8% |
| Sul: etanol hidratado | 34,2% | +49,8% | 68,2% | +84,6% |
| Sul: diesel B | 12,2% | -15,5% | 12,2% | -15,5% |

Portão (agregados até 3%, setores e regiões até 10%):

- preços realizados: 2 de 6 agregados e 12 de 24 setores e regiões.
- preços endógenos: 2 de 6 agregados e 10 de 24 setores e regiões.
