# Teste retroativo desde 2010 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2010 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2011–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261225-201043-739902_retro2010`; tendência pré-amostra `20261225-201044-740120_retro2010`; sem tendência, vendas pela equação `20261225-201045-838818_retro2010`; sem tendência, diesel sem preço `20261225-201047-039616_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 1 de 6 | 17 de 24 | 3e-05 | não cumprido |
| tendência pré-amostra | 3 de 6 | 16 de 24 | 3e-05 | não cumprido |
| sem tendência, vendas pela equação | 1 de 6 | 17 de 24 | 3e-05 | não cumprido |
| sem tendência, diesel sem preço | 1 de 6 | 17 de 24 | 3e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Biomassa | 3,9% | +3,9% | +1,4% | 12,8% | +12,8% | +18,7% | 3,5% | +3,5% | +1,1% | 4,1% | +4,1% | +1,9% |
| Carvão e outros | 6,1% | -6,1% | -10,6% | 1,7% | -1,4% | +0,1% | 6,1% | -6,1% | -10,6% | 6,1% | -6,1% | -10,6% |
| Derivados de petróleo | 3,4% | +3,4% | +3,2% | 2,1% | +0,7% | -1,2% | 3,7% | +3,7% | +4,1% | 4,1% | +4,1% | +5,9% |
| Eletricidade | 3,9% | -3,9% | -6,9% | 2,9% | -2,9% | -5,0% | 3,9% | -3,9% | -6,9% | 3,9% | -3,9% | -6,9% |
| Gás natural | 6,5% | +4,2% | +21,9% | 34,0% | +34,0% | +95,4% | 6,5% | +4,2% | +21,9% | 6,5% | +4,2% | +21,9% |
| Consumo coberto (total) | 1,4% | +1,3% | +0,3% | 5,1% | +5,1% | +8,8% | 1,3% | +1,3% | +0,6% | 1,6% | +1,6% | +1,5% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial | 3,1% | +2,1% | -3,2% | 6,8% | +6,8% | +4,9% | 3,1% | +2,1% | -3,2% | 3,1% | +2,1% | -3,2% |
| Comercial | 3,3% | -2,1% | -3,1% | 9,6% | -9,6% | -15,7% | 3,3% | -2,1% | -3,1% | 3,3% | -2,1% | -3,1% |
| Público | 5,3% | -5,1% | -4,5% | 3,9% | +2,1% | +10,8% | 5,3% | -5,1% | -4,5% | 5,3% | -5,1% | -4,5% |
| Agropecuário | 4,3% | +4,1% | +12,5% | 2,7% | +2,1% | +9,1% | 4,3% | +4,1% | +12,5% | 4,3% | +4,1% | +12,5% |
| Industrial | 2,0% | +1,6% | +3,7% | 8,3% | +8,2% | +18,6% | 2,0% | +1,6% | +3,7% | 2,0% | +1,6% | +3,7% |
| Não energético | 6,7% | +6,2% | +6,2% | 14,5% | +14,5% | +25,8% | 6,7% | +6,2% | +6,2% | 6,7% | +6,2% | +6,2% |
| Setor energético | 4,0% | +3,9% | +9,6% | 4,0% | +3,9% | +9,6% | 3,5% | +3,3% | +9,2% | 4,0% | +3,9% | +9,6% |
| Transportes: gás natural e eletricidade | 13,8% | +10,4% | +45,2% | 138,8% | +138,8% | +434,6% | 13,8% | +10,4% | +45,2% | 13,8% | +10,4% | +45,2% |
| Rodoviário (TDM-BR) | 3,2% | -0,9% | -7,3% | 3,2% | -0,9% | -7,3% | 3,1% | -0,8% | -6,3% | 2,5% | +0,1% | -3,7% |

## Indústria por segmento do BEN

O modelo calcula o consumo por grupo de fontes e o reparte pelos segmentos (DEM-10): a tendência e o efeito de preço são os do grupo de fontes, iguais em todos os segmentos.

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Indústria: cimento | 3,8% | +3,3% | -0,3% | 15,7% | -15,7% | -31,3% | 3,8% | +3,3% | -0,3% | 3,8% | +3,3% | -0,3% |
| Indústria: ferro-gusa e aço | 2,5% | +2,4% | +4,0% | 3,3% | +3,2% | +5,7% | 2,5% | +2,4% | +4,0% | 2,5% | +2,4% | +4,0% |
| Indústria: ferroligas | 4,4% | -2,2% | +6,2% | 5,1% | -4,4% | +2,3% | 4,4% | -2,2% | +6,2% | 4,4% | -2,2% | +6,2% |
| Indústria: mineração e pelotização | 17,0% | +16,1% | +21,2% | 14,0% | +11,9% | +15,7% | 17,0% | +16,1% | +21,2% | 17,0% | +16,1% | +21,2% |
| Indústria: não ferrosos | 9,4% | +0,6% | +14,3% | 9,2% | -1,8% | +10,8% | 9,4% | +0,6% | +14,3% | 9,4% | +0,6% | +14,3% |
| Indústria: química | 5,3% | +2,4% | +10,7% | 11,8% | +10,7% | +29,4% | 5,3% | +2,4% | +10,7% | 5,3% | +2,4% | +10,7% |
| Indústria: alimentos e bebidas | 1,4% | -1,1% | -0,5% | 17,4% | +17,4% | +37,7% | 1,4% | -1,1% | -0,5% | 1,4% | -1,1% | -0,5% |
| Indústria: têxtil | 11,1% | -11,1% | -2,2% | 7,4% | -4,6% | +11,9% | 11,1% | -11,1% | -2,2% | 11,1% | -11,1% | -2,2% |
| Indústria: papel e celulose | 1,5% | +1,3% | +6,0% | 11,0% | +11,0% | +26,2% | 1,5% | +1,3% | +6,0% | 1,5% | +1,3% | +6,0% |
| Indústria: cerâmica | 9,3% | +8,9% | +12,8% | 12,6% | +12,4% | +20,8% | 9,3% | +8,9% | +12,8% | 9,3% | +8,9% | +12,8% |
| Indústria: outros | 4,8% | +2,4% | -6,4% | 7,1% | +6,8% | +2,2% | 4,8% | +2,4% | -6,4% | 4,8% | +2,4% | -6,4% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 5,8% | +4,5% | -3,7% | 5,8% | +4,5% | -3,7% | 6,2% | +5,7% | +0,3% | 5,8% | +4,5% | -3,7% |
| Rodoviário: Etanol (anidro e hidratado) | 4,1% | +2,7% | -4,2% | 4,1% | +2,7% | -4,2% | 3,8% | +1,6% | -4,7% | 4,1% | +2,7% | -4,2% |
| Rodoviário: Diesel A | 5,5% | -5,3% | -10,7% | 5,5% | -5,3% | -10,7% | 5,5% | -5,3% | -10,7% | 3,6% | -3,4% | -3,5% |
| Rodoviário: Biodiesel | 5,5% | -5,3% | -10,7% | 5,5% | -5,3% | -10,7% | 5,5% | -5,3% | -10,7% | 3,6% | -3,4% | -3,5% |

## Frota de leves

Contra a frota estimada pela Anfavea (2016–2025). Com as vendas realizadas, a frota reproduz a da Anfavea por construção (as curvas de sucateamento foram calibradas nela).

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frota de leves (Anfavea) | 0,1% | +0,0% | -0,3% | 0,1% | +0,0% | -0,3% | 0,6% | +0,3% | +0,7% | 0,1% | +0,0% | -0,3% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 3,5% | +2,3% | -3,2% | 3,5% | +2,3% | -3,2% | 3,3% | +2,7% | -0,6% | 3,5% | +2,3% | -3,2% |
| Norte: etanol hidratado | 13,0% | +5,9% | -17,3% | 13,0% | +5,9% | -17,3% | 13,2% | +3,4% | -20,1% | 13,0% | +5,9% | -17,3% |
| Norte: diesel B | 8,3% | -7,8% | -10,4% | 8,3% | -7,8% | -10,4% | 8,3% | -7,8% | -10,4% | 6,6% | -6,3% | -3,4% |
| Nordeste: gasolina C | 5,8% | -4,9% | -14,6% | 5,8% | -4,9% | -14,6% | 5,4% | -4,2% | -11,9% | 5,8% | -4,9% | -14,6% |
| Nordeste: etanol hidratado | 20,8% | +15,2% | +28,7% | 20,8% | +15,2% | +28,7% | 19,9% | +12,4% | +24,4% | 20,8% | +15,2% | +28,7% |
| Nordeste: diesel B | 8,1% | -8,1% | -12,8% | 8,1% | -8,1% | -12,8% | 8,1% | -8,1% | -12,8% | 5,8% | -5,8% | -5,1% |
| Centro-Oeste: gasolina C | 7,7% | +7,2% | +6,1% | 7,7% | +7,2% | +6,1% | 9,4% | +8,7% | +10,9% | 7,7% | +7,2% | +6,1% |
| Centro-Oeste: etanol hidratado | 14,0% | -11,7% | -24,8% | 14,0% | -11,7% | -24,8% | 15,8% | -13,7% | -27,4% | 14,0% | -11,7% | -24,8% |
| Centro-Oeste: diesel B | 19,0% | -19,0% | -30,9% | 19,0% | -19,0% | -30,9% | 19,0% | -19,0% | -30,9% | 17,5% | -17,5% | -25,9% |
| Sudeste: gasolina C | 15,4% | +15,4% | +8,9% | 15,4% | +15,4% | +8,9% | 17,3% | +17,3% | +14,3% | 15,4% | +15,4% | +8,9% |
| Sudeste: etanol hidratado | 6,2% | +1,3% | +1,0% | 6,2% | +1,3% | +1,0% | 6,5% | -1,2% | -2,4% | 6,2% | +1,3% | +1,0% |
| Sudeste: diesel B | 3,9% | +2,5% | +1,7% | 3,9% | +2,5% | +1,7% | 3,9% | +2,5% | +1,7% | 6,4% | +4,8% | +10,2% |
| Sul: gasolina C | 7,0% | -6,7% | -19,4% | 7,0% | -6,7% | -19,4% | 6,4% | -6,0% | -16,8% | 7,0% | -6,7% | -19,4% |
| Sul: etanol hidratado | 24,3% | +24,2% | +33,1% | 24,3% | +24,2% | +33,1% | 21,4% | +21,0% | +28,7% | 24,3% | +24,2% | +33,1% |
| Sul: diesel B | 8,8% | -8,8% | -13,6% | 8,8% | -8,8% | -13,6% | 8,8% | -8,8% | -13,6% | 7,5% | -7,5% | -6,9% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 2,5% | +0,0% | -7,2% | 3,4% | -3,1% | -12,6% | 2,5% | +0,0% | -7,2% | 2,5% | +0,0% | -7,2% |
| Residencial: gas_natural | 20,9% | -20,9% | -31,7% | 19,6% | +18,8% | +45,2% | 20,9% | -20,9% | -31,7% | 20,9% | -20,9% | -31,7% |
| Residencial: glp | 1,5% | +1,4% | +2,3% | 7,8% | -7,8% | -14,5% | 1,5% | +1,4% | +2,3% | 1,5% | +1,4% | +2,3% |
| Residencial: lenha | 12,3% | +12,3% | +11,4% | 39,0% | +39,0% | +64,4% | 12,3% | +12,3% | +11,4% | 12,3% | +12,3% | +11,4% |
| Residencial: outros | 41,1% | -41,1% | -61,1% | 11,4% | -11,0% | -10,1% | 41,1% | -41,1% | -61,1% | 41,1% | -41,1% | -61,1% |
| Comercial: eletricidade | 3,1% | -1,5% | -0,1% | 6,2% | -6,2% | -8,8% | 3,1% | -1,5% | -0,1% | 3,1% | -1,5% | -0,1% |
| Comercial: gas_natural | 72,4% | +72,4% | +101,2% | 46,9% | +46,9% | +51,5% | 72,4% | +72,4% | +101,2% | 72,4% | +72,4% | +101,2% |
| Comercial: glp | 24,9% | -24,9% | -48,4% | 50,1% | -50,1% | -78,2% | 24,9% | -24,9% | -48,4% | 24,9% | -24,9% | -48,4% |
| Comercial: outros | 11,6% | -8,3% | -26,1% | 51,9% | -51,9% | -82,8% | 11,6% | -8,3% | -26,1% | 11,6% | -8,3% | -26,1% |
| Público: eletricidade | 10,5% | -10,5% | -11,9% | 4,1% | -0,5% | +7,5% | 10,5% | -10,5% | -11,9% | 10,5% | -10,5% | -11,9% |
| Público: gas_natural | 165,7% | +165,7% | +818,9% | 433,9% | +433,9% | +2307,6% | 165,7% | +165,7% | +818,9% | 165,7% | +165,7% | +818,9% |
| Público: glp | 58,9% | +58,1% | +85,8% | 16,8% | +10,4% | -6,2% | 58,9% | +58,1% | +85,8% | 58,9% | +58,1% | +85,8% |
| Público: outros | 93,1% | +93,1% | +33,9% | 63,6% | -60,2% | -96,5% | 93,1% | +93,1% | +33,9% | 93,1% | +93,1% | +33,9% |
| Agropecuário: eletricidade | 17,7% | -17,7% | -15,5% | 9,5% | -8,8% | +2,4% | 17,7% | -17,7% | -15,5% | 17,7% | -17,7% | -15,5% |
| Agropecuário: lenha | 7,9% | +7,9% | +18,9% | 17,9% | +17,9% | +40,0% | 7,9% | +7,9% | +18,9% | 7,9% | +7,9% | +18,9% |
| Agropecuário: oleo_diesel | 9,6% | +9,6% | +19,4% | 3,3% | -1,3% | -1,9% | 9,6% | +9,6% | +19,4% | 9,6% | +9,6% | +19,4% |
| Agropecuário: outros | 204,0% | +204,0% | +251,5% | 71,2% | +71,2% | +14,8% | 204,0% | +204,0% | +251,5% | 204,0% | +204,0% | +251,5% |
| Industrial: cana | 2,4% | +1,6% | +4,9% | 26,8% | +26,8% | +56,5% | 2,4% | +1,6% | +4,9% | 2,4% | +1,6% | +4,9% |
| Industrial: carvao | 2,7% | -1,4% | +1,4% | 2,6% | -1,7% | +0,8% | 2,7% | -1,4% | +1,4% | 2,7% | -1,4% | +1,4% |
| Industrial: derivados_petroleo | 26,2% | +26,2% | +68,4% | 9,7% | -9,7% | -8,4% | 26,2% | +26,2% | +68,4% | 26,2% | +26,2% | +68,4% |
| Industrial: eletricidade | 2,4% | -2,3% | -6,6% | 1,6% | +1,3% | -0,0% | 2,4% | -2,3% | -6,6% | 2,4% | -2,3% | -6,6% |
| Industrial: gas_natural | 5,4% | +1,8% | +4,9% | 27,4% | +26,6% | +54,6% | 5,4% | +1,8% | +4,9% | 5,4% | +1,8% | +4,9% |
| Industrial: glp | 29,2% | -29,2% | -27,9% | 19,3% | -19,3% | -7,6% | 29,2% | -29,2% | -27,9% | 29,2% | -29,2% | -27,9% |
| Industrial: lenha | 4,2% | +4,2% | +6,2% | 2,5% | +2,3% | +2,4% | 4,2% | +4,2% | +6,2% | 4,2% | +4,2% | +6,2% |
| Industrial: outros | 6,2% | -5,2% | -13,8% | 9,6% | +9,6% | +13,5% | 6,2% | -5,2% | -13,8% | 6,2% | -5,2% | -13,8% |
| Não energético: gas_natural | 146,7% | +146,7% | +357,3% | 174,6% | +174,6% | +446,2% | 146,7% | +146,7% | +357,3% | 146,7% | +146,7% | +357,3% |
| Não energético: nafta | 13,1% | +11,4% | +18,5% | 11,5% | -5,9% | -14,0% | 13,1% | +11,4% | +18,5% | 13,1% | +11,4% | +18,5% |
| Não energético: nao_energeticos_petroleo | 7,3% | +1,3% | -6,6% | 39,6% | +39,6% | +67,7% | 7,3% | +1,3% | -6,6% | 7,3% | +1,3% | -6,6% |
| Não energético: outros | 34,3% | -33,8% | -52,3% | 47,3% | -47,3% | -71,1% | 34,3% | -33,8% | -52,3% | 34,3% | -33,8% | -52,3% |
| Setor energético: cana | 6,5% | +5,4% | -4,5% | 6,5% | +5,4% | -4,5% | 5,7% | +4,3% | -5,1% | 6,5% | +5,4% | -4,5% |
| Setor energético: carvao | 12,7% | -12,5% | -17,0% | 12,7% | -12,5% | -17,0% | 12,7% | -12,5% | -17,0% | 12,7% | -12,5% | -17,0% |
| Setor energético: derivados_petroleo | 25,4% | +25,4% | +48,0% | 25,4% | +25,4% | +48,0% | 25,4% | +25,4% | +48,0% | 25,4% | +25,4% | +48,0% |
| Setor energético: eletricidade | 15,1% | -14,3% | -12,1% | 15,1% | -14,3% | -12,1% | 15,4% | -14,6% | -12,2% | 15,1% | -14,3% | -12,1% |
| Setor energético: gas_natural | 15,7% | -6,0% | +29,6% | 15,7% | -6,0% | +29,6% | 15,7% | -6,0% | +29,6% | 15,7% | -6,0% | +29,6% |
| Setor energético: oleo_diesel | 52,3% | +51,8% | +209,6% | 52,3% | +51,8% | +209,6% | 52,3% | +51,8% | +209,6% | 52,3% | +51,8% | +209,6% |
| Transportes: gás natural e eletricidade: eletricidade | 10,4% | -9,0% | -15,7% | 13,2% | +12,4% | +24,4% | 10,4% | -9,0% | -15,7% | 10,4% | -9,0% | -15,7% |
| Transportes: gás natural e eletricidade: gas_natural | 16,1% | +12,7% | +55,0% | 153,7% | +153,7% | +500,4% | 16,1% | +12,7% | +55,0% | 16,1% | +12,7% | +55,0% |
