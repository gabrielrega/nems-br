# Teste retroativo com preços endógenos desde 2010 (fase 5, etapa 2)

Gerado por `scripts/comparar_precos.py`. Leitura em `docs/retro.md`.

Os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV saem dos módulos da projeção, com o Brent, o câmbio e a oferta de etanol realizados e as equações calibradas em 2010. Os demais motores são os da etapa 1, sem tendência. Erros em 2011–2025.

Rodadas: preços realizados `20261226-120000-436945_retro2010`; endógenos `20261226-120001-718082_retro2010_precos`.

## Preços ao consumidor

Contra a ANP, em R$ de 2025. Passeio aleatório: o preço de 2010 mantido.

| produto | erro médio | viés | erro em 2025 | erro médio do passeio aleatório | em 2025 |
|---|---:|---:|---:|---:|---:|
| Gasolina C | 9,5% | +9,3% | +5,1% | 5,9% | -3,0% |
| Etanol hidratado | 8,3% | +6,8% | +0,8% | 8,9% | -11,3% |
| Diesel B | 13,6% | -2,5% | -20,9% | 10,9% | -23,0% |
| GLP (botijão) | 11,7% | +1,4% | -12,0% | 12,3% | -17,6% |
| GNV | 12,7% | +5,0% | -9,1% | 13,6% | -17,8% |

| R$ de 2025 | 2010 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gasolina C (R$/l), realizado | 6,04 | 5,70 | 5,50 | 5,74 | 6,39 | 5,82 | 6,89 | 6,22 | 6,22 |
| Gasolina C (R$/l), modelo | 6,04 | 6,82 | 6,78 | 5,71 | 6,54 | 6,01 | 7,88 | 6,93 | 6,54 |
| Etanol hidratado (R$/l), realizado | 3,81 | 4,01 | 3,80 | 4,12 | 4,22 | 4,04 | 5,11 | 4,09 | 4,29 |
| Etanol hidratado (R$/l), modelo | 3,81 | 4,42 | 4,55 | 4,15 | 4,54 | 4,19 | 5,30 | 4,51 | 4,33 |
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
| Residencial | 3,1% | -3,2% | 3,2% | -3,4% |
| Comercial | 3,3% | -3,1% | 3,4% | -3,1% |
| Público | 5,3% | -4,5% | 5,2% | -4,3% |
| Agropecuário | 4,3% | +12,5% | 4,3% | +12,5% |
| Industrial | 2,0% | +3,7% | 2,0% | +3,7% |
| Não energético | 6,7% | +6,2% | 6,7% | +6,2% |
| Setor energético | 4,0% | +9,6% | 8,8% | +14,2% |
| Transportes: gás natural e eletricidade | 13,8% | +45,2% | 12,1% | +48,1% |
| Rodoviário: Gasolina A | 5,8% | -3,7% | 11,1% | -11,9% |
| Rodoviário: Etanol (anidro e hidratado) | 4,1% | -4,2% | 9,8% | +4,0% |
| Rodoviário: Diesel A | 5,5% | -10,7% | 5,4% | -6,0% |
| Rodoviário: Biodiesel | 5,5% | -10,7% | 5,4% | -6,0% |
| Rodoviário (TDM-BR) | 3,2% | -7,3% | 4,0% | -5,6% |
| Biomassa | 3,9% | +1,4% | 5,7% | +4,8% |
| Carvão e outros | 6,1% | -10,6% | 6,1% | -10,6% |
| Derivados de petróleo | 3,4% | +3,2% | 3,8% | +3,1% |
| Eletricidade | 3,9% | -6,9% | 3,9% | -6,8% |
| Gás natural | 6,5% | +21,9% | 6,4% | +22,1% |
| Consumo coberto (total) | 1,4% | +0,3% | 1,4% | +1,3% |
| Norte: gasolina C | 3,5% | -3,2% | 4,5% | -6,0% |
| Norte: etanol hidratado | 13,0% | -17,3% | 39,2% | -7,2% |
| Norte: diesel B | 8,3% | -10,4% | 8,2% | -5,8% |
| Nordeste: gasolina C | 5,8% | -14,6% | 10,5% | -19,3% |
| Nordeste: etanol hidratado | 20,8% | +28,7% | 51,5% | +51,1% |
| Nordeste: diesel B | 8,1% | -12,8% | 7,2% | -7,6% |
| Centro-Oeste: gasolina C | 7,7% | +6,1% | 11,3% | -5,7% |
| Centro-Oeste: etanol hidratado | 14,0% | -24,8% | 20,4% | -10,5% |
| Centro-Oeste: diesel B | 19,0% | -30,9% | 18,7% | -27,8% |
| Sudeste: gasolina C | 15,4% | +8,9% | 17,3% | -3,5% |
| Sudeste: etanol hidratado | 6,2% | +1,0% | 23,8% | +19,9% |
| Sudeste: diesel B | 3,9% | +1,7% | 6,2% | +7,3% |
| Sul: gasolina C | 7,0% | -19,4% | 11,6% | -24,4% |
| Sul: etanol hidratado | 24,3% | +33,1% | 57,9% | +65,4% |
| Sul: diesel B | 8,8% | -13,6% | 9,0% | -9,3% |

Portão (agregados até 3%, setores e regiões até 10%):

- preços realizados: 1 de 6 agregados e 17 de 24 setores e regiões.
- preços endógenos: 1 de 6 agregados e 13 de 24 setores e regiões.
