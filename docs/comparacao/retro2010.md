# Teste retroativo desde 2010 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2010 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2011–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261222-154758-121460_retro2010`; tendência pré-amostra `20261222-154758-821042_retro2010`; sem tendência, vendas pela equação `20261222-154759-530577_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 1 de 6 | 8 de 24 | 3e-05 | não cumprido |
| tendência pré-amostra | 1 de 6 | 6 de 24 | 3e-05 | não cumprido |
| sem tendência, vendas pela equação | 1 de 6 | 9 de 24 | 3e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Biomassa | 25,1% | +25,1% | +34,0% | 28,3% | +28,3% | +41,1% | 24,2% | +24,2% | +33,4% |
| Carvão e outros | 6,2% | -6,2% | -10,8% | 1,7% | -1,5% | +0,0% | 6,2% | -6,2% | -10,8% |
| Derivados de petróleo | 2,7% | -2,2% | -2,5% | 10,7% | -10,7% | -17,5% | 2,5% | -1,8% | -1,5% |
| Eletricidade | 9,1% | -9,1% | -14,5% | 4,2% | -4,2% | -5,5% | 9,2% | -9,2% | -14,5% |
| Gás natural | 5,5% | +1,6% | +17,0% | 32,1% | +32,1% | +91,9% | 5,5% | +1,6% | +17,0% |
| Consumo coberto (total) | 3,7% | +3,7% | +5,5% | 4,5% | +4,5% | +8,6% | 3,6% | +3,6% | +5,7% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial | 5,1% | +5,1% | +5,9% | 3,6% | -2,6% | -7,0% | 5,1% | +5,1% | +5,9% |
| Comercial | 13,8% | -13,8% | -20,4% | 13,3% | -13,3% | -18,6% | 13,8% | -13,8% | -20,4% |
| Público | 5,3% | -5,1% | -4,5% | 3,9% | +2,1% | +10,8% | 5,3% | -5,1% | -4,5% |
| Agropecuário | 4,3% | +4,1% | +12,5% | 2,7% | +2,1% | +9,1% | 4,3% | +4,1% | +12,5% |
| Industrial | 1,1% | -0,6% | +0,2% | 7,2% | +7,0% | +16,8% | 1,1% | -0,6% | +0,2% |
| Não energético | 6,7% | +6,2% | +6,2% | 14,5% | +14,5% | +25,8% | 6,7% | +6,2% | +6,2% |
| Setor energético | 41,0% | +41,0% | +84,3% | 41,0% | +41,0% | +84,3% | 39,5% | +39,5% | +83,0% |
| Transportes: gás natural e eletricidade | 13,8% | +10,4% | +45,2% | 138,8% | +138,8% | +434,6% | 13,8% | +10,4% | +45,2% |
| Rodoviário (TDM-BR) | 3,0% | -2,0% | -7,6% | 9,5% | -9,5% | -20,5% | 2,9% | -1,9% | -6,7% |

## Indústria por segmento do BEN

O modelo calcula o consumo por grupo de fontes e o reparte pelos segmentos (DEM-10): a tendência e o efeito de preço são os do grupo de fontes, iguais em todos os segmentos.

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Indústria: cimento | 3,8% | +3,3% | -0,3% | 14,7% | -14,7% | -29,7% | 3,8% | +3,3% | -0,3% |
| Indústria: ferro-gusa e aço | 2,5% | +2,4% | +4,0% | 3,9% | +3,9% | +7,0% | 2,5% | +2,4% | +4,0% |
| Indústria: ferroligas | 4,4% | -2,2% | +6,2% | 4,7% | -2,8% | +5,4% | 4,4% | -2,2% | +6,2% |
| Indústria: mineração e pelotização | 17,0% | +16,1% | +21,2% | 15,6% | +13,9% | +19,6% | 17,0% | +16,1% | +21,2% |
| Indústria: não ferrosos | 9,4% | +0,6% | +14,3% | 9,7% | +0,1% | +14,9% | 9,4% | +0,6% | +14,3% |
| Indústria: química | 5,3% | +2,4% | +10,7% | 14,2% | +13,2% | +34,6% | 5,3% | +2,4% | +10,7% |
| Indústria: alimentos e bebidas | 1,4% | -1,1% | -0,5% | 17,9% | +17,9% | +38,5% | 1,4% | -1,1% | -0,5% |
| Indústria: têxtil | 11,1% | -11,1% | -2,2% | 7,4% | -2,4% | +16,6% | 11,1% | -11,1% | -2,2% |
| Indústria: papel e celulose | 1,5% | +1,3% | +6,0% | 11,8% | +11,8% | +27,8% | 1,5% | +1,3% | +6,0% |
| Indústria: cerâmica | 9,3% | +8,9% | +12,8% | 14,3% | +14,2% | +24,4% | 9,3% | +8,9% | +12,8% |
| Indústria: outros | 22,6% | -22,6% | -41,8% | 18,0% | -18,0% | -33,9% | 22,6% | -22,6% | -41,8% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 18,1% | -18,1% | -31,4% | 18,1% | -18,1% | -31,4% | 16,5% | -16,5% | -27,2% |
| Rodoviário: Etanol (anidro e hidratado) | 40,4% | +40,4% | +35,2% | 40,4% | +40,4% | +35,2% | 38,3% | +38,3% | +33,9% |
| Rodoviário: Diesel A | 8,4% | -8,4% | -12,4% | 23,2% | -23,2% | -38,1% | 8,4% | -8,4% | -12,4% |
| Rodoviário: Biodiesel | 8,4% | -8,4% | -12,4% | 23,2% | -23,2% | -38,1% | 8,4% | -8,4% | -12,4% |

## Frota de leves

Contra a frota estimada pela Anfavea (2016–2025). Com as vendas realizadas, a frota reproduz a da Anfavea por construção (as curvas de sucateamento foram calibradas nela).

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frota de leves (Anfavea) | 0,1% | +0,0% | -0,3% | 0,1% | +0,0% | -0,3% | 0,5% | +0,2% | +0,5% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 10,1% | -10,1% | -19,5% | 10,1% | -10,1% | -19,5% | 9,8% | -9,8% | -17,4% |
| Norte: etanol hidratado | 54,9% | +54,9% | +15,7% | 54,9% | +54,9% | +15,7% | 51,1% | +51,1% | +12,7% |
| Norte: diesel B | 11,1% | -11,1% | -12,4% | 25,4% | -25,4% | -38,0% | 11,1% | -11,1% | -12,4% |
| Nordeste: gasolina C | 19,6% | -19,6% | -34,6% | 19,6% | -19,6% | -34,6% | 18,9% | -18,9% | -32,2% |
| Nordeste: etanol hidratado | 77,0% | +77,0% | +90,9% | 77,0% | +77,0% | +90,9% | 72,7% | +72,7% | +86,0% |
| Nordeste: diesel B | 10,7% | -10,7% | -13,9% | 25,3% | -25,3% | -39,1% | 10,7% | -10,7% | -13,9% |
| Centro-Oeste: gasolina C | 12,9% | -12,5% | -16,3% | 12,9% | -12,5% | -16,3% | 11,5% | -10,5% | -11,0% |
| Centro-Oeste: etanol hidratado | 42,0% | +42,0% | +27,1% | 42,0% | +42,0% | +27,1% | 38,5% | +38,5% | +23,7% |
| Centro-Oeste: diesel B | 21,6% | -21,6% | -32,8% | 33,8% | -33,8% | -52,5% | 21,6% | -21,6% | -32,8% |
| Sudeste: gasolina C | 24,8% | -24,8% | -40,9% | 24,8% | -24,8% | -40,9% | 22,1% | -22,1% | -34,8% |
| Sudeste: etanol hidratado | 88,8% | +88,8% | +94,5% | 88,8% | +88,8% | +94,5% | 84,0% | +84,0% | +89,3% |
| Sudeste: diesel B | 2,4% | -0,7% | -0,0% | 17,1% | -17,1% | -29,3% | 2,4% | -0,7% | -0,0% |
| Sul: gasolina C | 9,3% | -9,1% | -22,0% | 9,3% | -9,1% | -22,0% | 8,5% | -8,2% | -19,0% |
| Sul: etanol hidratado | 120,6% | +120,6% | +156,0% | 120,6% | +120,6% | +156,0% | 114,8% | +114,8% | +149,3% |
| Sul: diesel B | 12,2% | -12,2% | -15,5% | 26,3% | -26,3% | -40,3% | 12,2% | -12,2% | -15,5% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 9,8% | -9,8% | -19,2% | 6,9% | -6,9% | -14,0% | 9,8% | -9,8% | -19,2% |
| Residencial: gas_natural | 20,9% | -20,9% | -31,7% | 19,6% | +18,8% | +45,2% | 20,9% | -20,9% | -31,7% |
| Residencial: glp | 13,5% | +13,5% | +25,0% | 6,7% | -6,7% | -13,2% | 13,5% | +13,5% | +25,0% |
| Residencial: lenha | 31,1% | +31,1% | +59,7% | 8,5% | +8,4% | +12,1% | 31,1% | +31,1% | +59,7% |
| Residencial: outros | 41,1% | -41,1% | -61,1% | 11,4% | -11,0% | -10,1% | 41,1% | -41,1% | -61,1% |
| Comercial: eletricidade | 14,6% | -14,6% | -19,7% | 10,4% | -10,4% | -12,0% | 14,6% | -14,6% | -19,7% |
| Comercial: gas_natural | 72,4% | +72,4% | +101,2% | 46,9% | +46,9% | +51,5% | 72,4% | +72,4% | +101,2% |
| Comercial: glp | 24,9% | -24,9% | -48,4% | 50,1% | -50,1% | -78,2% | 24,9% | -24,9% | -48,4% |
| Comercial: outros | 11,6% | -8,3% | -26,1% | 51,9% | -51,9% | -82,8% | 11,6% | -8,3% | -26,1% |
| Público: eletricidade | 10,5% | -10,5% | -11,9% | 4,1% | -0,5% | +7,5% | 10,5% | -10,5% | -11,9% |
| Público: gas_natural | 165,7% | +165,7% | +818,9% | 433,9% | +433,9% | +2307,6% | 165,7% | +165,7% | +818,9% |
| Público: glp | 58,9% | +58,1% | +85,8% | 16,8% | +10,4% | -6,2% | 58,9% | +58,1% | +85,8% |
| Público: outros | 93,1% | +93,1% | +33,9% | 63,6% | -60,2% | -96,5% | 93,1% | +93,1% | +33,9% |
| Agropecuário: eletricidade | 17,7% | -17,7% | -15,5% | 9,5% | -8,8% | +2,4% | 17,7% | -17,7% | -15,5% |
| Agropecuário: lenha | 7,9% | +7,9% | +18,9% | 17,9% | +17,9% | +40,0% | 7,9% | +7,9% | +18,9% |
| Agropecuário: oleo_diesel | 9,6% | +9,6% | +19,4% | 3,3% | -1,3% | -1,9% | 9,6% | +9,6% | +19,4% |
| Agropecuário: outros | 204,0% | +204,0% | +251,5% | 71,2% | +71,2% | +14,8% | 204,0% | +204,0% | +251,5% |
| Industrial: cana | 2,4% | +1,6% | +4,9% | 26,8% | +26,8% | +56,5% | 2,4% | +1,6% | +4,9% |
| Industrial: carvao | 2,7% | -1,5% | +1,1% | 2,6% | -1,8% | +0,6% | 2,7% | -1,5% | +1,1% |
| Industrial: derivados_petroleo | 23,3% | +23,3% | +62,6% | 10,6% | -10,6% | -9,6% | 23,3% | +23,3% | +62,6% |
| Industrial: eletricidade | 7,3% | -7,3% | -14,1% | 1,7% | -1,6% | -3,8% | 7,3% | -7,3% | -14,1% |
| Industrial: gas_natural | 5,2% | -3,0% | -3,0% | 24,2% | +23,2% | +48,8% | 5,2% | -3,0% | -3,0% |
| Industrial: glp | 33,2% | -33,2% | -34,7% | 21,9% | -21,9% | -11,9% | 33,2% | -33,2% | -34,7% |
| Industrial: lenha | 2,5% | +2,2% | +2,7% | 2,1% | +1,2% | +0,8% | 2,5% | +2,2% | +2,7% |
| Industrial: outros | 6,2% | -5,2% | -13,9% | 9,6% | +9,6% | +13,5% | 6,2% | -5,2% | -13,9% |
| Não energético: gas_natural | 146,7% | +146,7% | +357,3% | 174,6% | +174,6% | +446,2% | 146,7% | +146,7% | +357,3% |
| Não energético: nafta | 13,1% | +11,4% | +18,5% | 11,5% | -5,9% | -14,0% | 13,1% | +11,4% | +18,5% |
| Não energético: nao_energeticos_petroleo | 7,3% | +1,3% | -6,6% | 39,6% | +39,6% | +67,7% | 7,3% | +1,3% | -6,6% |
| Não energético: outros | 34,3% | -33,8% | -52,3% | 47,3% | -47,3% | -71,1% | 34,3% | -33,8% | -52,3% |
| Setor energético: cana | 69,7% | +69,7% | +120,2% | 69,7% | +69,7% | +120,2% | 67,2% | +67,2% | +118,1% |
| Setor energético: carvao | 12,7% | -12,5% | -17,0% | 12,7% | -12,5% | -17,0% | 12,7% | -12,5% | -17,0% |
| Setor energético: derivados_petroleo | 25,5% | +25,5% | +48,0% | 25,5% | +25,5% | +48,0% | 25,5% | +25,5% | +48,0% |
| Setor energético: eletricidade | 9,4% | +7,3% | +18,1% | 9,4% | +7,3% | +18,1% | 8,8% | +6,2% | +17,2% |
| Setor energético: gas_natural | 15,7% | -5,9% | +29,6% | 15,7% | -5,9% | +29,6% | 15,7% | -5,9% | +29,6% |
| Setor energético: oleo_diesel | 109,0% | +108,8% | +468,1% | 109,0% | +108,8% | +468,1% | 109,0% | +108,8% | +468,1% |
| Transportes: gás natural e eletricidade: eletricidade | 10,4% | -9,0% | -15,7% | 13,2% | +12,4% | +24,4% | 10,4% | -9,0% | -15,7% |
| Transportes: gás natural e eletricidade: gas_natural | 16,1% | +12,7% | +55,0% | 153,7% | +153,7% | +500,4% | 16,1% | +12,7% | +55,0% |
