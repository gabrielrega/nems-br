# Teste retroativo com preços endógenos desde 2012 (fase 5, etapa 2)

Gerado por `scripts/comparar_precos.py`. Leitura em `docs/retro.md`.

Os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV saem dos módulos da projeção, com o Brent, o câmbio e a oferta de etanol realizados e as equações calibradas em 2012. Os demais motores são os da etapa 1, sem tendência. Erros em 2013–2025.

Rodadas: preços realizados `20261222-170309-434032_retro2010`; endógenos `20261222-170310-180776_retro2010_precos`.

## Preços ao consumidor

Contra a ANP, em R$ de 2025. Passeio aleatório: o preço de 2012 mantido.

| produto | erro médio | viés | erro em 2025 | erro médio do passeio aleatório | em 2025 |
|---|---:|---:|---:|---:|---:|
| Gasolina C | 11,5% | -10,6% | -13,8% | 6,7% | -8,3% |
| Etanol hidratado | 6,7% | -3,2% | -11,0% | 6,4% | -6,6% |
| Diesel B | 29,4% | -29,4% | -40,8% | 17,1% | -28,5% |
| GLP (botijão) | 22,0% | -21,6% | -29,9% | 15,7% | -24,3% |
| GNV | 26,3% | -25,8% | -33,4% | 15,2% | -23,2% |

| R$ de 2025 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gasolina C (R$/l), realizado | 5,70 | 5,50 | 5,74 | 6,39 | 5,82 | 6,89 | 6,22 | 6,22 |
| Gasolina C (R$/l), modelo | 5,70 | 5,63 | 4,57 | 5,38 | 4,85 | 6,70 | 5,75 | 5,36 |
| Etanol hidratado (R$/l), realizado | 3,99 | 3,78 | 4,09 | 4,20 | 4,02 | 5,08 | 4,07 | 4,27 |
| Etanol hidratado (R$/l), modelo | 3,99 | 4,10 | 3,81 | 4,08 | 3,75 | 4,75 | 3,97 | 3,80 |
| Diesel B (R$/l), realizado | 4,36 | 4,64 | 4,70 | 5,07 | 4,65 | 7,57 | 6,24 | 6,10 |
| Diesel B (R$/l), modelo | 4,36 | 4,17 | 2,80 | 3,69 | 3,09 | 5,14 | 4,07 | 3,61 |
| GLP (botijão) (R$/GJ), realizado | 137,32 | 133,27 | 142,51 | 166,05 | 161,74 | 210,14 | 182,31 | 181,37 |
| GLP (botijão) (R$/GJ), modelo | 137,32 | 133,61 | 104,87 | 125,94 | 113,25 | 158,55 | 137,42 | 127,08 |
| GNV (R$/GJ), realizado | 90,42 | 87,38 | 88,02 | 99,34 | 107,31 | 144,43 | 124,01 | 117,71 |
| GNV (R$/GJ), modelo | 90,42 | 86,06 | 52,23 | 77,03 | 62,09 | 115,41 | 90,54 | 78,37 |

## Consumo

Contra o BEN (regiões: vendas da ANP), com preços realizados (etapa 1) e endógenos.

| série | erro médio, realizados | em 2025 | erro médio, endógenos | em 2025 |
|---|---:|---:|---:|---:|
| Residencial | 2,1% | -5,1% | 2,2% | -5,6% |
| Comercial | 2,8% | -1,2% | 2,8% | -1,1% |
| Público | 6,7% | -5,5% | 6,5% | -5,2% |
| Agropecuário | 5,3% | +13,5% | 5,3% | +13,5% |
| Industrial | 1,4% | +2,0% | 1,5% | +2,0% |
| Não energético | 4,2% | +1,2% | 4,2% | +1,2% |
| Setor energético | 3,7% | +2,9% | 8,7% | +1,1% |
| Transportes: gás natural e eletricidade | 11,6% | +31,9% | 12,8% | +45,7% |
| Rodoviário: Gasolina A | 7,7% | -0,7% | 18,2% | +6,4% |
| Rodoviário: Etanol (anidro e hidratado) | 4,2% | -9,9% | 12,5% | -13,0% |
| Rodoviário: Diesel A | 6,5% | -10,2% | 6,5% | -10,2% |
| Rodoviário: Biodiesel | 6,5% | -10,2% | 6,5% | -10,2% |
| Rodoviário (TDM-BR) | 3,0% | -7,4% | 3,4% | -6,1% |
| Biomassa | 2,0% | -1,7% | 3,4% | -3,5% |
| Carvão e outros | 5,4% | -9,7% | 5,4% | -9,7% |
| Derivados de petróleo | 1,9% | +1,5% | 4,4% | +3,6% |
| Eletricidade | 3,0% | -6,5% | 3,2% | -6,6% |
| Gás natural | 6,1% | +17,1% | 6,1% | +18,4% |
| Consumo coberto (total) | 1,0% | -1,3% | 1,0% | -0,9% |
| Norte: gasolina C | 3,6% | -10,1% | 4,7% | -5,6% |
| Norte: etanol hidratado | 22,8% | -41,3% | 38,9% | -56,4% |
| Norte: diesel B | 6,2% | -5,1% | 6,2% | -5,1% |
| Nordeste: gasolina C | 4,8% | -14,9% | 6,8% | -8,8% |
| Nordeste: etanol hidratado | 28,7% | -22,2% | 48,2% | -44,0% |
| Nordeste: diesel B | 3,6% | -5,7% | 3,6% | -5,7% |
| Centro-Oeste: gasolina C | 14,9% | +16,3% | 27,2% | +23,2% |
| Centro-Oeste: etanol hidratado | 22,0% | -29,4% | 41,3% | -34,8% |
| Centro-Oeste: diesel B | 14,4% | -24,9% | 14,4% | -24,9% |
| Sudeste: gasolina C | 16,9% | +8,9% | 32,7% | +16,9% |
| Sudeste: etanol hidratado | 12,1% | -12,0% | 33,4% | -18,7% |
| Sudeste: diesel B | 2,6% | +2,1% | 2,6% | +2,1% |
| Sul: gasolina C | 4,5% | -7,5% | 10,1% | -0,0% |
| Sul: etanol hidratado | 15,1% | +23,7% | 34,9% | -6,4% |
| Sul: diesel B | 11,2% | -13,6% | 11,2% | -13,6% |

Portão (agregados até 3%, setores e regiões até 10%):

- preços realizados: 3 de 6 agregados e 14 de 24 setores e regiões.
- preços endógenos: 1 de 6 agregados e 13 de 24 setores e regiões.
