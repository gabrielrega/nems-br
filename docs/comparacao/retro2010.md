# Teste retroativo desde 2010 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2010 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2011–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261216-152955-822359_retro2010`; tendência pré-amostra `20261216-152956-852895_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 0 de 6 | 6 de 24 | 3e-05 | não cumprido |
| tendência pré-amostra | 1 de 6 | 4 de 24 | 3e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Biomassa | 7,1% | +7,1% | +10,1% | 11,7% | +11,7% | +19,0% |
| Carvão e outros | 19,8% | -19,8% | -32,7% | 17,4% | -17,4% | -25,4% |
| Derivados de petróleo | 5,6% | -5,6% | -5,5% | 12,8% | -12,8% | -18,0% |
| Eletricidade | 11,6% | -11,6% | -19,1% | 6,4% | -6,4% | -9,9% |
| Gás natural | 6,1% | -1,3% | +11,8% | 30,8% | +30,8% | +89,7% |
| Consumo coberto (total) | 4,5% | -4,4% | -5,6% | 2,9% | -2,8% | -1,1% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Residencial | 5,1% | +5,1% | +5,9% | 3,5% | -2,5% | -6,8% |
| Comercial | 13,8% | -13,8% | -20,4% | 13,3% | -13,3% | -18,6% |
| Público | 5,3% | -5,1% | -4,5% | 3,9% | +2,1% | +10,8% |
| Agropecuário | 4,3% | +4,1% | +12,5% | 2,7% | +2,1% | +9,1% |
| Industrial | 9,8% | -9,8% | -17,9% | 3,5% | -2,7% | -3,1% |
| Não energético | 6,7% | +6,2% | +6,2% | 14,5% | +14,5% | +25,8% |
| Setor energético | 18,4% | +18,4% | +53,9% | 21,6% | +21,6% | +61,9% |
| Transportes: gás natural e eletricidade | 13,8% | +10,4% | +45,2% | 138,8% | +138,8% | +434,6% |
| Rodoviário (TDM-BR) | 11,9% | -11,9% | -16,2% | 17,2% | -17,2% | -25,2% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 29,7% | -29,7% | -38,5% | 26,8% | -26,8% | -33,5% |
| Rodoviário: Etanol (anidro e hidratado) | 9,1% | +7,3% | +3,3% | 11,8% | +11,8% | +11,7% |
| Rodoviário: Diesel A | 8,3% | -8,3% | -12,0% | 22,3% | -22,3% | -36,3% |
| Rodoviário: Biodiesel | 8,3% | -8,3% | -12,0% | 22,3% | -22,3% | -36,3% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 25,4% | -25,4% | -32,5% | 22,3% | -22,3% | -27,0% |
| Norte: etanol hidratado | 22,5% | +18,0% | -13,0% | 25,0% | +22,8% | -5,8% |
| Norte: diesel B | 10,9% | -10,9% | -11,9% | 24,5% | -24,5% | -36,3% |
| Nordeste: gasolina C | 32,9% | -32,9% | -44,5% | 30,2% | -30,2% | -39,9% |
| Nordeste: etanol hidratado | 37,7% | +33,7% | +42,3% | 41,8% | +39,3% | +53,9% |
| Nordeste: diesel B | 10,6% | -10,6% | -13,4% | 24,3% | -24,3% | -37,4% |
| Centro-Oeste: gasolina C | 24,3% | -24,3% | -23,8% | 21,1% | -21,1% | -17,5% |
| Centro-Oeste: etanol hidratado | 13,3% | +6,1% | -5,6% | 14,3% | +10,5% | +2,2% |
| Centro-Oeste: diesel B | 21,5% | -21,5% | -32,4% | 33,0% | -33,0% | -51,1% |
| Sudeste: gasolina C | 32,7% | -32,7% | -42,4% | 29,9% | -29,9% | -37,7% |
| Sudeste: etanol hidratado | 38,0% | +38,0% | +41,5% | 43,9% | +43,9% | +53,2% |
| Sudeste: diesel B | 2,1% | -0,6% | +0,5% | 16,1% | -16,1% | -27,3% |
| Sul: gasolina C | 24,3% | -24,3% | -34,0% | 21,2% | -21,2% | -28,6% |
| Sul: etanol hidratado | 62,7% | +62,7% | +88,7% | 70,3% | +70,3% | +104,2% |
| Sul: diesel B | 12,1% | -12,1% | -15,1% | 25,3% | -25,3% | -38,6% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 9,8% | -9,8% | -19,2% | 6,7% | -6,7% | -13,6% |
| Residencial: gas_natural | 20,9% | -20,9% | -31,7% | 19,0% | +18,2% | +43,9% |
| Residencial: glp | 13,5% | +13,5% | +25,0% | 6,5% | -6,5% | -12,7% |
| Residencial: lenha | 31,1% | +31,1% | +59,7% | 8,4% | +8,3% | +11,9% |
| Residencial: outros | 41,1% | -41,1% | -61,1% | 11,2% | -10,8% | -9,8% |
| Comercial: eletricidade | 14,6% | -14,6% | -19,7% | 10,4% | -10,4% | -12,0% |
| Comercial: gas_natural | 72,4% | +72,4% | +101,2% | 46,9% | +46,9% | +51,5% |
| Comercial: glp | 24,9% | -24,9% | -48,4% | 50,1% | -50,1% | -78,2% |
| Comercial: outros | 11,6% | -8,3% | -26,1% | 51,9% | -51,9% | -82,8% |
| Público: eletricidade | 10,5% | -10,5% | -11,9% | 4,1% | -0,5% | +7,5% |
| Público: gas_natural | 165,7% | +165,7% | +818,9% | 433,9% | +433,9% | +2307,6% |
| Público: glp | 58,9% | +58,1% | +85,8% | 16,8% | +10,4% | -6,2% |
| Público: outros | 93,1% | +93,1% | +33,9% | 63,6% | -60,2% | -96,5% |
| Agropecuário: eletricidade | 17,7% | -17,7% | -15,5% | 9,5% | -8,8% | +2,4% |
| Agropecuário: lenha | 7,9% | +7,9% | +18,9% | 17,9% | +17,9% | +40,0% |
| Agropecuário: oleo_diesel | 9,6% | +9,6% | +19,4% | 3,3% | -1,3% | -1,9% |
| Agropecuário: outros | 204,0% | +204,0% | +251,5% | 71,2% | +71,2% | +14,8% |
| Industrial: cana | 11,0% | -4,6% | -17,9% | 21,1% | +21,1% | +28,4% |
| Industrial: carvao | 10,7% | -10,7% | -10,2% | 23,8% | -23,8% | -34,1% |
| Industrial: derivados_petroleo | 13,6% | +12,6% | +38,3% | 14,4% | -14,4% | -16,7% |
| Industrial: eletricidade | 11,1% | -11,1% | -23,6% | 5,6% | -5,3% | -13,8% |
| Industrial: gas_natural | 9,2% | -8,4% | -11,6% | 21,4% | +20,6% | +45,4% |
| Industrial: glp | 36,2% | -36,2% | -39,2% | 38,0% | -38,0% | -42,4% |
| Industrial: lenha | 9,5% | -9,5% | -14,5% | 14,8% | -14,8% | -24,1% |
| Industrial: outros | 29,3% | -29,0% | -52,9% | 7,1% | -2,3% | -9,6% |
| Não energético: gas_natural | 146,7% | +146,7% | +357,3% | 174,6% | +174,6% | +446,2% |
| Não energético: nafta | 13,1% | +11,4% | +18,5% | 11,5% | -5,9% | -14,0% |
| Não energético: nao_energeticos_petroleo | 7,3% | +1,3% | -6,6% | 39,6% | +39,6% | +67,7% |
| Não energético: outros | 34,3% | -33,8% | -52,3% | 47,3% | -47,3% | -71,1% |
| Setor energético: cana | 30,1% | +30,1% | +69,0% | 35,7% | +35,7% | +82,5% |
| Setor energético: carvao | 12,7% | -12,5% | -17,0% | 12,7% | -12,5% | -17,0% |
| Setor energético: derivados_petroleo | 25,5% | +25,5% | +48,0% | 25,5% | +25,5% | +48,0% |
| Setor energético: eletricidade | 11,4% | -9,7% | -1,5% | 10,3% | -7,3% | +3,7% |
| Setor energético: gas_natural | 15,7% | -5,9% | +29,6% | 15,7% | -5,9% | +29,6% |
| Setor energético: oleo_diesel | 109,0% | +108,8% | +468,1% | 109,0% | +108,8% | +468,1% |
| Transportes: gás natural e eletricidade: eletricidade | 10,4% | -9,0% | -15,7% | 13,2% | +12,4% | +24,4% |
| Transportes: gás natural e eletricidade: gas_natural | 16,1% | +12,7% | +55,0% | 153,7% | +153,7% | +500,4% |
