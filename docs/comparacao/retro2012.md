# Teste retroativo desde 2012 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2012 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2013–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261216-153150-035493_retro2010`; tendência pré-amostra `20261216-153151-121436_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 0 de 6 | 13 de 24 | 3e-05 | não cumprido |
| tendência pré-amostra | 3 de 6 | 12 de 24 | 3e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Biomassa | 3,6% | -1,4% | +0,1% | 4,1% | +2,9% | +9,9% |
| Carvão e outros | 18,3% | -18,1% | -29,3% | 10,2% | -9,7% | -13,5% |
| Derivados de petróleo | 3,1% | -2,9% | -1,9% | 2,2% | -0,2% | +4,1% |
| Eletricidade | 8,2% | -8,2% | -14,6% | 2,4% | -2,2% | -3,6% |
| Gás natural | 6,9% | -1,4% | +11,5% | 12,5% | +10,9% | +38,1% |
| Consumo coberto (total) | 5,0% | -4,9% | -5,8% | 1,7% | -0,1% | +4,3% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Residencial | 1,4% | +1,4% | +1,9% | 4,5% | -4,3% | -6,3% |
| Comercial | 9,4% | -9,4% | -15,0% | 7,3% | -7,3% | -10,5% |
| Público | 6,7% | -6,7% | -5,5% | 3,8% | -3,4% | +1,5% |
| Agropecuário | 5,3% | +5,3% | +13,5% | 7,6% | +7,6% | +18,4% |
| Industrial | 7,9% | -7,5% | -14,8% | 3,5% | -1,4% | -3,1% |
| Não energético | 4,2% | +1,2% | +1,2% | 20,5% | +20,5% | +43,4% |
| Setor energético | 7,7% | +4,8% | +33,2% | 14,8% | +14,8% | +57,8% |
| Transportes: gás natural e eletricidade | 11,6% | +0,5% | +31,9% | 12,1% | -4,6% | +20,3% |
| Rodoviário (TDM-BR) | 9,5% | -9,5% | -13,2% | 5,7% | -5,7% | -5,9% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 13,7% | -13,7% | -18,7% | 4,8% | -0,7% | +5,5% |
| Rodoviário: Etanol (anidro e hidratado) | 10,9% | -10,6% | -14,6% | 6,1% | +2,8% | +10,9% |
| Rodoviário: Diesel A | 6,4% | -6,4% | -9,5% | 11,9% | -11,9% | -19,4% |
| Rodoviário: Biodiesel | 6,4% | -6,4% | -9,5% | 11,9% | -11,9% | -19,4% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 18,9% | -18,9% | -23,8% | 6,9% | -6,9% | -1,1% |
| Norte: etanol hidratado | 15,1% | -8,3% | -32,5% | 13,0% | +4,9% | -12,3% |
| Norte: diesel B | 5,9% | -3,8% | -4,4% | 10,2% | -9,4% | -14,8% |
| Nordeste: gasolina C | 21,5% | -21,5% | -30,2% | 10,0% | -10,0% | -9,4% |
| Nordeste: etanol hidratado | 18,2% | -16,7% | -8,6% | 18,0% | -4,2% | +18,7% |
| Nordeste: diesel B | 3,3% | -2,3% | -5,0% | 8,1% | -8,1% | -15,4% |
| Centro-Oeste: gasolina C | 8,8% | -8,0% | -2,6% | 8,8% | +6,2% | +26,4% |
| Centro-Oeste: etanol hidratado | 21,6% | -21,6% | -29,5% | 11,9% | -10,0% | -8,5% |
| Centro-Oeste: diesel B | 14,3% | -14,3% | -24,4% | 19,2% | -19,2% | -32,6% |
| Sudeste: gasolina C | 9,5% | -7,7% | -12,0% | 8,3% | +6,3% | +14,2% |
| Sudeste: etanol hidratado | 13,7% | -12,0% | -9,9% | 11,9% | +1,2% | +17,0% |
| Sudeste: diesel B | 2,6% | +2,4% | +2,9% | 3,9% | -3,7% | -8,3% |
| Sul: gasolina C | 17,1% | -17,1% | -24,1% | 5,5% | -4,8% | -1,5% |
| Sul: etanol hidratado | 23,4% | +22,1% | +37,7% | 42,0% | +42,0% | +78,8% |
| Sul: diesel B | 11,0% | -11,0% | -12,9% | 16,2% | -16,2% | -22,4% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 8,6% | -8,6% | -16,9% | 2,8% | -2,6% | -6,3% |
| Residencial: gas_natural | 13,7% | -13,5% | -23,5% | 10,6% | +10,2% | +20,1% |
| Residencial: glp | 10,7% | +10,7% | +20,2% | 2,8% | +2,7% | +4,8% |
| Residencial: lenha | 16,5% | +16,5% | +39,1% | 18,3% | -16,7% | -26,5% |
| Residencial: outros | 35,5% | -35,5% | -53,5% | 18,9% | +18,8% | +47,2% |
| Comercial: eletricidade | 10,6% | -10,6% | -14,4% | 5,2% | -5,2% | -4,6% |
| Comercial: gas_natural | 64,6% | +64,6% | +82,0% | 19,2% | +5,3% | -21,5% |
| Comercial: glp | 13,9% | +1,3% | -29,6% | 14,7% | -12,6% | -47,7% |
| Comercial: outros | 17,4% | -17,1% | -31,6% | 47,4% | -47,4% | -74,2% |
| Público: eletricidade | 7,9% | -7,9% | -8,0% | 3,5% | -1,2% | +4,7% |
| Público: gas_natural | 101,1% | +101,1% | +548,8% | 63,5% | +60,1% | +363,1% |
| Público: glp | 3,7% | +1,5% | +15,8% | 38,0% | -38,0% | -56,4% |
| Público: outros | 100,7% | +100,7% | +32,1% | 70,9% | -70,5% | -99,0% |
| Agropecuário: eletricidade | 4,3% | -2,3% | +1,4% | 14,6% | +14,4% | +35,1% |
| Agropecuário: lenha | 2,6% | +1,1% | +11,4% | 3,4% | -2,1% | +4,9% |
| Agropecuário: oleo_diesel | 10,0% | +10,0% | +19,0% | 9,6% | +9,6% | +18,2% |
| Agropecuário: outros | 36,5% | +34,9% | +51,9% | 38,3% | -34,1% | -63,9% |
| Industrial: cana | 12,0% | -2,1% | -15,1% | 14,1% | +13,0% | +11,4% |
| Industrial: carvao | 5,8% | -5,1% | -3,9% | 4,3% | -3,6% | -1,1% |
| Industrial: derivados_petroleo | 15,7% | +14,9% | +38,5% | 6,8% | +3,9% | +15,8% |
| Industrial: eletricidade | 10,1% | -9,7% | -21,2% | 6,6% | -6,0% | -14,9% |
| Industrial: gas_natural | 4,5% | -0,7% | -4,1% | 21,9% | +21,9% | +38,9% |
| Industrial: glp | 20,9% | -20,9% | -21,2% | 7,3% | -2,2% | +16,6% |
| Industrial: lenha | 8,7% | -8,2% | -12,2% | 17,7% | -17,5% | -28,6% |
| Industrial: outros | 34,6% | -34,6% | -53,6% | 18,2% | -18,2% | -27,3% |
| Não energético: gas_natural | 63,8% | +60,8% | +183,3% | 87,7% | +87,3% | +265,7% |
| Não energético: nafta | 12,5% | +8,9% | +14,9% | 9,3% | -0,9% | -3,7% |
| Não energético: nao_energeticos_petroleo | 7,4% | -4,3% | -11,2% | 48,4% | +48,4% | +93,8% |
| Não energético: outros | 25,4% | -11,9% | -34,6% | 24,8% | -5,6% | -24,5% |
| Setor energético: cana | 11,3% | +9,9% | +38,6% | 26,6% | +26,6% | +78,6% |
| Setor energético: carvao | 10,3% | -9,0% | -12,7% | 10,3% | -9,0% | -12,7% |
| Setor energético: derivados_petroleo | 9,2% | -2,1% | +14,7% | 9,2% | -2,1% | +14,7% |
| Setor energético: eletricidade | 6,0% | +3,2% | +12,4% | 13,2% | +12,9% | +33,3% |
| Setor energético: gas_natural | 17,5% | -6,6% | +29,2% | 17,5% | -6,6% | +29,2% |
| Setor energético: oleo_diesel | 70,6% | +68,1% | +327,9% | 70,6% | +68,1% | +327,9% |
| Transportes: gás natural e eletricidade: eletricidade | 6,6% | -3,7% | -9,7% | 17,8% | +17,7% | +29,8% |
| Transportes: gás natural e eletricidade: gas_natural | 13,0% | +1,3% | +38,6% | 13,7% | -6,7% | +18,8% |
