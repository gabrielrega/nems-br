# Teste retroativo com preços endógenos desde 2012 (fase 5, etapa 2)

Gerado por `scripts/comparar_precos.py`. Leitura em `docs/retro.md`.

Os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV saem dos módulos da projeção, com o Brent, o câmbio e a oferta de etanol realizados e as equações calibradas em 2012. Os demais motores são os da etapa 1, sem tendência. Erros em 2013–2025.

Rodadas: preços realizados `20261227-191304-970226_retro`; endógenos `20261227-191305-883971_retro_precos`.

## Preços ao consumidor

Contra a ANP, em R$ de 2025. Passeio aleatório: o preço de 2012 mantido.

| produto | erro médio | viés | erro em 2025 | erro médio do passeio aleatório | em 2025 |
|---|---:|---:|---:|---:|---:|
| Gasolina C | 11,5% | -10,6% | -13,9% | 6,7% | -8,3% |
| Etanol hidratado | 6,9% | -3,4% | -11,4% | 6,4% | -6,6% |
| Diesel B | 29,4% | -29,4% | -40,8% | 17,1% | -28,5% |
| GLP (botijão) | 22,0% | -21,6% | -29,9% | 15,7% | -24,3% |
| GNV | 25,3% | -24,8% | -32,5% | 15,2% | -23,2% |

| R$ de 2025 | 2012 | 2014 | 2016 | 2018 | 2020 | 2022 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gasolina C (R$/l), realizado | 5,70 | 5,50 | 5,74 | 6,39 | 5,82 | 6,89 | 6,22 | 6,22 |
| Gasolina C (R$/l), modelo | 5,70 | 5,63 | 4,57 | 5,38 | 4,85 | 6,70 | 5,75 | 5,36 |
| Etanol hidratado (R$/l), realizado | 3,99 | 3,78 | 4,09 | 4,20 | 4,02 | 5,08 | 4,07 | 4,27 |
| Etanol hidratado (R$/l), modelo | 3,99 | 4,09 | 3,80 | 4,08 | 3,74 | 4,74 | 3,96 | 3,79 |
| Diesel B (R$/l), realizado | 4,36 | 4,64 | 4,70 | 5,07 | 4,65 | 7,57 | 6,24 | 6,10 |
| Diesel B (R$/l), modelo | 4,36 | 4,17 | 2,80 | 3,69 | 3,09 | 5,14 | 4,07 | 3,61 |
| GLP (botijão) (R$/GJ), realizado | 137,32 | 133,27 | 142,51 | 166,05 | 161,74 | 210,14 | 182,31 | 181,37 |
| GLP (botijão) (R$/GJ), modelo | 137,32 | 133,61 | 104,87 | 125,94 | 113,25 | 158,55 | 137,42 | 127,08 |
| GNV (R$/GJ), realizado | 90,42 | 87,38 | 88,02 | 99,34 | 107,31 | 144,43 | 124,01 | 117,71 |
| GNV (R$/GJ), modelo | 90,42 | 86,30 | 53,81 | 78,02 | 64,36 | 115,95 | 91,45 | 79,49 |

## Consumo

Contra o BEN (regiões: vendas da ANP), com preços realizados (etapa 1) e endógenos.

| série | erro médio, realizados | em 2025 | erro médio, endógenos | em 2025 |
|---|---:|---:|---:|---:|
| Residencial | 1,4% | -1,7% | 1,5% | -2,2% |
| Comercial | 2,8% | -1,2% | 2,8% | -1,1% |
| Público | 4,9% | +1,8% | 4,7% | +2,1% |
| Agropecuário | 5,3% | +13,5% | 5,3% | +13,5% |
| Industrial | 3,1% | +4,8% | 3,1% | +4,9% |
| Não energético | 4,2% | +1,2% | 4,2% | +1,2% |
| Setor energético | 3,6% | +4,3% | 8,4% | +2,8% |
| Transportes: gás natural e eletricidade | 11,6% | +31,9% | 12,7% | +45,2% |
| Rodoviário: Gasolina A | 8,0% | -0,2% | 18,3% | +6,6% |
| Rodoviário: Etanol (anidro e hidratado) | 4,4% | -10,7% | 12,6% | -13,2% |
| Rodoviário: Diesel A | 4,3% | -7,7% | 7,0% | +5,3% |
| Rodoviário: Biodiesel | 4,3% | -7,7% | 7,0% | +5,3% |
| Rodoviário (TDM-BR) | 3,5% | -6,2% | 6,3% | +1,7% |
| Biomassa | 2,0% | -1,4% | 2,8% | -2,0% |
| Carvão e outros | 5,3% | -9,6% | 5,3% | -9,6% |
| Derivados de petróleo | 3,3% | +2,8% | 9,1% | +9,7% |
| Eletricidade | 1,0% | -1,9% | 1,2% | -1,9% |
| Gás natural | 7,5% | +23,7% | 7,8% | +24,9% |
| Consumo coberto (total) | 1,3% | +0,6% | 2,5% | +3,1% |
| Norte: gasolina C | 6,3% | +2,0% | 9,9% | +7,0% |
| Norte: etanol hidratado | 17,9% | -33,5% | 32,8% | -49,6% |
| Norte: diesel B | 13,4% | +26,1% | 23,9% | +43,9% |
| Nordeste: gasolina C | 8,2% | +1,5% | 14,6% | +8,5% |
| Nordeste: etanol hidratado | 20,6% | -7,3% | 41,6% | -32,0% |
| Nordeste: diesel B | 6,0% | -10,8% | 8,4% | +2,7% |
| Centro-Oeste: gasolina C | 11,5% | +9,6% | 23,2% | +15,6% |
| Centro-Oeste: etanol hidratado | 24,2% | -33,5% | 42,6% | -37,6% |
| Centro-Oeste: diesel B | 6,3% | -6,5% | 9,7% | +5,3% |
| Sudeste: gasolina C | 15,2% | +6,6% | 30,5% | +13,8% |
| Sudeste: etanol hidratado | 13,3% | -13,8% | 33,8% | -19,3% |
| Sudeste: diesel B | 3,4% | -4,8% | 9,2% | +8,8% |
| Sul: gasolina C | 6,6% | -18,4% | 8,5% | -11,9% |
| Sul: etanol hidratado | 8,8% | +9,2% | 36,6% | -16,0% |
| Sul: diesel B | 5,8% | -12,7% | 4,6% | -0,6% |

Portão (agregados até 3%, setores e regiões até 10%):

- preços realizados: 3 de 6 agregados e 16 de 24 setores e regiões.
- preços endógenos: 3 de 6 agregados e 14 de 24 setores e regiões.
