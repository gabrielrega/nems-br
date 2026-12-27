# Teste retroativo desde 2012 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2012 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2013–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261226-205930-890723_retro2010`; tendência pré-amostra `20261226-205932-082178_retro2010`; sem tendência, vendas pela equação `20261226-205933-213845_retro2010`; sem tendência, diesel sem preço `20261226-205934-374591_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 3 de 6 | 16 de 24 | 3e-05 | não cumprido |
| tendência pré-amostra | 2 de 6 | 14 de 24 | 3e-05 | não cumprido |
| sem tendência, vendas pela equação | 3 de 6 | 16 de 24 | 3e-05 | não cumprido |
| sem tendência, diesel sem preço | 3 de 6 | 16 de 24 | 3e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Biomassa | 2,0% | +1,4% | -1,4% | 2,0% | +1,6% | -0,8% | 1,9% | +1,3% | -1,2% | 1,9% | +1,6% | -0,6% |
| Carvão e outros | 5,3% | -5,3% | -9,6% | 4,6% | +4,6% | +9,5% | 5,3% | -5,3% | -9,6% | 5,3% | -5,3% | -9,6% |
| Derivados de petróleo | 3,3% | +3,1% | +2,8% | 4,4% | +4,2% | +5,8% | 3,6% | +3,5% | +3,7% | 4,8% | +4,7% | +6,5% |
| Eletricidade | 1,3% | -1,3% | -3,7% | 1,2% | -1,1% | -3,1% | 1,3% | -1,3% | -3,7% | 1,3% | -1,3% | -3,7% |
| Gás natural | 6,8% | +4,0% | +21,0% | 17,0% | +16,9% | +49,7% | 6,8% | +4,0% | +21,0% | 6,8% | +4,0% | +21,0% |
| Consumo coberto (total) | 1,2% | +1,0% | +0,1% | 3,2% | +3,2% | +4,8% | 1,3% | +1,1% | +0,5% | 1,7% | +1,7% | +1,7% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial | 2,1% | -0,0% | -5,1% | 2,4% | +2,0% | -1,2% | 2,1% | -0,0% | -5,1% | 2,1% | -0,0% | -5,1% |
| Comercial | 2,8% | -0,3% | -1,2% | 5,9% | -5,9% | -10,7% | 2,8% | -0,3% | -1,2% | 2,8% | -0,3% | -1,2% |
| Público | 4,9% | -4,6% | +1,8% | 13,7% | -13,7% | -14,9% | 4,9% | -4,6% | +1,8% | 4,9% | -4,6% | +1,8% |
| Agropecuário | 5,3% | +5,3% | +13,5% | 7,6% | +7,6% | +18,4% | 5,3% | +5,3% | +13,5% | 5,3% | +5,3% | +13,5% |
| Industrial | 3,1% | +3,1% | +4,8% | 6,4% | +6,4% | +11,9% | 3,1% | +3,1% | +4,8% | 3,1% | +3,1% | +4,8% |
| Não energético | 4,2% | +1,2% | +1,2% | 20,5% | +20,5% | +43,4% | 4,2% | +1,2% | +1,2% | 4,2% | +1,2% | +1,2% |
| Setor energético | 3,7% | -2,4% | +2,5% | 3,7% | -2,4% | +2,5% | 3,7% | -2,6% | +2,7% | 3,7% | -2,4% | +2,5% |
| Transportes: gás natural e eletricidade | 11,6% | +0,5% | +31,9% | 12,1% | -4,6% | +20,3% | 11,6% | +0,5% | +31,9% | 11,6% | +0,5% | +31,9% |
| Rodoviário (TDM-BR) | 3,5% | +0,3% | -6,2% | 3,5% | +0,3% | -6,2% | 3,5% | +0,7% | -5,1% | 2,9% | +2,5% | -1,4% |

## Indústria por segmento do BEN

O modelo calcula o consumo por grupo de fontes e o reparte pelos segmentos (DEM-10): a tendência e o efeito de preço são os do grupo de fontes, iguais em todos os segmentos.

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Indústria: cimento | 2,7% | +1,0% | -2,9% | 11,8% | -11,8% | -24,2% | 2,7% | +1,0% | -2,9% | 2,7% | +1,0% | -2,9% |
| Indústria: ferro-gusa e aço | 1,8% | +1,3% | +2,6% | 7,4% | +7,4% | +14,6% | 1,8% | +1,3% | +2,6% | 1,8% | +1,3% | +2,6% |
| Indústria: ferroligas | 5,7% | -4,5% | +3,9% | 8,3% | -8,3% | -3,2% | 5,7% | -4,5% | +3,9% | 5,7% | -4,5% | +3,9% |
| Indústria: mineração e pelotização | 19,2% | +18,4% | +20,8% | 19,6% | +18,7% | +22,9% | 19,2% | +18,4% | +20,8% | 19,2% | +18,4% | +20,8% |
| Indústria: não ferrosos | 14,4% | +14,2% | +28,0% | 14,5% | +14,2% | +29,1% | 14,4% | +14,2% | +28,0% | 14,4% | +14,2% | +28,0% |
| Indústria: química | 6,3% | +5,3% | +12,5% | 12,9% | +12,9% | +29,0% | 6,3% | +5,3% | +12,5% | 6,3% | +5,3% | +12,5% |
| Indústria: alimentos e bebidas | 2,3% | +2,3% | +2,8% | 6,3% | +6,3% | +10,9% | 2,3% | +2,3% | +2,8% | 2,3% | +2,3% | +2,8% |
| Indústria: têxtil | 3,4% | +2,6% | +12,2% | 9,5% | +9,5% | +27,0% | 3,4% | +2,6% | +12,2% | 3,4% | +2,6% | +12,2% |
| Indústria: papel e celulose | 1,4% | +0,0% | +4,5% | 5,7% | +5,7% | +16,2% | 1,4% | +0,0% | +4,5% | 1,4% | +0,0% | +4,5% |
| Indústria: cerâmica | 9,4% | +8,8% | +11,5% | 10,0% | +9,3% | +13,8% | 9,4% | +8,8% | +11,5% | 9,4% | +8,8% | +11,5% |
| Indústria: outros | 5,2% | +1,4% | -7,8% | 5,9% | +4,9% | -1,0% | 5,2% | +1,4% | -7,8% | 5,2% | +1,4% | -7,8% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 8,0% | +8,0% | -0,2% | 8,0% | +8,0% | -0,2% | 9,6% | +9,6% | +3,5% | 8,0% | +8,0% | -0,2% |
| Rodoviário: Etanol (anidro e hidratado) | 4,4% | -3,4% | -10,7% | 4,4% | -3,4% | -10,7% | 4,5% | -3,7% | -10,4% | 4,4% | -3,4% | -10,7% |
| Rodoviário: Diesel A | 4,3% | -2,7% | -7,7% | 4,3% | -2,7% | -7,7% | 4,3% | -2,7% | -7,7% | 2,8% | +1,8% | +1,9% |
| Rodoviário: Biodiesel | 4,3% | -2,7% | -7,7% | 4,3% | -2,7% | -7,7% | 4,3% | -2,7% | -7,7% | 2,8% | +1,8% | +1,9% |

## Frota de leves

Contra a frota estimada pela Anfavea (2016–2025). Com as vendas realizadas, a frota reproduz a da Anfavea por construção (as curvas de sucateamento foram calibradas nela).

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frota de leves (Anfavea) | 0,1% | +0,0% | -0,3% | 0,1% | +0,0% | -0,3% | 0,7% | +0,6% | +0,8% | 0,1% | +0,0% | -0,3% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 6,3% | +6,3% | +2,0% | 6,3% | +6,3% | +2,0% | 7,3% | +7,3% | +4,7% | 6,3% | +6,3% | +2,0% |
| Norte: etanol hidratado | 17,9% | -15,6% | -33,5% | 17,9% | -15,6% | -33,5% | 19,1% | -16,9% | -34,9% | 17,9% | -15,6% | -33,5% |
| Norte: diesel B | 13,4% | +13,2% | +26,1% | 13,4% | +13,2% | +26,1% | 13,4% | +13,2% | +26,1% | 18,8% | +18,8% | +39,6% |
| Nordeste: gasolina C | 8,2% | +8,2% | +1,5% | 8,2% | +8,2% | +1,5% | 9,3% | +9,3% | +4,4% | 8,2% | +8,2% | +1,5% |
| Nordeste: etanol hidratado | 20,6% | -20,6% | -7,3% | 20,6% | -20,6% | -7,3% | 21,8% | -21,8% | -9,2% | 20,6% | -20,6% | -7,3% |
| Nordeste: diesel B | 6,0% | -2,6% | -10,8% | 6,0% | -2,6% | -10,8% | 6,0% | -2,6% | -10,8% | 4,3% | +2,5% | -0,6% |
| Centro-Oeste: gasolina C | 11,5% | +11,5% | +9,6% | 11,5% | +11,5% | +9,6% | 13,4% | +13,4% | +14,0% | 11,5% | +11,5% | +9,6% |
| Centro-Oeste: etanol hidratado | 24,2% | -24,2% | -33,5% | 24,2% | -24,2% | -33,5% | 25,4% | -25,4% | -34,9% | 24,2% | -24,2% | -33,5% |
| Centro-Oeste: diesel B | 6,3% | -0,1% | -6,5% | 6,3% | -0,1% | -6,5% | 6,3% | -0,1% | -6,5% | 5,6% | +4,2% | +2,2% |
| Sudeste: gasolina C | 15,2% | +15,2% | +6,6% | 15,2% | +15,2% | +6,6% | 17,3% | +17,3% | +11,3% | 15,2% | +15,2% | +6,6% |
| Sudeste: etanol hidratado | 13,3% | -13,3% | -13,8% | 13,3% | -13,3% | -13,8% | 14,8% | -14,8% | -15,7% | 13,3% | -13,3% | -13,8% |
| Sudeste: diesel B | 3,4% | -0,2% | -4,8% | 3,4% | -0,2% | -4,8% | 3,4% | -0,2% | -4,8% | 4,4% | +4,4% | +5,3% |
| Sul: gasolina C | 6,6% | -5,6% | -18,4% | 6,6% | -5,6% | -18,4% | 5,6% | -4,6% | -15,8% | 6,6% | -5,6% | -18,4% |
| Sul: etanol hidratado | 8,8% | +4,1% | +9,2% | 8,8% | +4,1% | +9,2% | 7,8% | +2,3% | +6,9% | 8,8% | +4,1% | +9,2% |
| Sul: diesel B | 5,8% | -5,4% | -12,7% | 5,8% | -5,4% | -12,7% | 5,8% | -5,4% | -12,7% | 3,0% | -1,7% | -3,7% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 2,6% | -1,9% | -8,7% | 4,6% | -4,6% | -13,4% | 2,6% | -1,9% | -8,7% | 2,6% | -1,9% | -8,7% |
| Residencial: gas_natural | 13,7% | -13,5% | -23,5% | 10,5% | +10,1% | +20,0% | 13,7% | -13,5% | -23,5% | 13,7% | -13,5% | -23,5% |
| Residencial: glp | 0,9% | +0,2% | +1,0% | 2,0% | +1,8% | +4,0% | 0,9% | +0,2% | +1,0% | 0,9% | +0,2% | +1,0% |
| Residencial: lenha | 8,0% | +7,8% | +6,1% | 12,3% | +12,3% | +14,4% | 8,0% | +7,8% | +6,1% | 8,0% | +7,8% | +6,1% |
| Residencial: outros | 35,5% | -35,5% | -53,5% | 18,8% | +18,7% | +47,0% | 35,5% | -35,5% | -53,5% | 35,5% | -35,5% | -53,5% |
| Comercial: eletricidade | 3,0% | -0,4% | +1,2% | 4,1% | -3,7% | -4,7% | 3,0% | -0,4% | +1,2% | 3,0% | -0,4% | +1,2% |
| Comercial: gas_natural | 64,6% | +64,6% | +82,0% | 19,2% | +5,3% | -21,5% | 64,6% | +64,6% | +82,0% | 64,6% | +64,6% | +82,0% |
| Comercial: glp | 13,9% | +1,3% | -29,6% | 14,7% | -12,6% | -47,7% | 13,9% | +1,3% | -29,6% | 13,9% | +1,3% | -29,6% |
| Comercial: outros | 17,4% | -17,1% | -31,6% | 47,4% | -47,4% | -74,2% | 17,4% | -17,1% | -31,6% | 17,4% | -17,1% | -31,6% |
| Público: eletricidade | 5,7% | -5,7% | -0,3% | 12,2% | -12,2% | -12,8% | 5,7% | -5,7% | -0,3% | 5,7% | -5,7% | -0,3% |
| Público: gas_natural | 101,1% | +101,1% | +548,8% | 63,5% | +60,1% | +363,1% | 101,1% | +101,1% | +548,8% | 101,1% | +101,1% | +548,8% |
| Público: glp | 3,7% | +1,5% | +15,8% | 38,0% | -38,0% | -56,4% | 3,7% | +1,5% | +15,8% | 3,7% | +1,5% | +15,8% |
| Público: outros | 100,7% | +100,7% | +32,1% | 70,9% | -70,5% | -99,0% | 100,7% | +100,7% | +32,1% | 100,7% | +100,7% | +32,1% |
| Agropecuário: eletricidade | 4,3% | -2,3% | +1,4% | 14,6% | +14,4% | +35,1% | 4,3% | -2,3% | +1,4% | 4,3% | -2,3% | +1,4% |
| Agropecuário: lenha | 2,6% | +1,1% | +11,4% | 3,4% | -2,1% | +4,9% | 2,6% | +1,1% | +11,4% | 2,6% | +1,1% | +11,4% |
| Agropecuário: oleo_diesel | 10,0% | +10,0% | +19,0% | 9,6% | +9,6% | +18,2% | 10,0% | +10,0% | +19,0% | 10,0% | +10,0% | +19,0% |
| Agropecuário: outros | 36,5% | +34,9% | +51,9% | 38,3% | -34,1% | -63,9% | 36,5% | +34,9% | +51,9% | 36,5% | +34,9% | +51,9% |
| Industrial: cana | 4,7% | +4,7% | +7,9% | 10,7% | +10,7% | +19,4% | 4,7% | +4,7% | +7,9% | 4,7% | +4,7% | +7,9% |
| Industrial: carvao | 2,7% | +1,0% | +4,0% | 11,1% | +11,0% | +23,3% | 2,7% | +1,0% | +4,0% | 2,7% | +1,0% | +4,0% |
| Industrial: derivados_petroleo | 22,4% | +21,9% | +58,6% | 5,1% | -4,7% | +2,2% | 22,4% | +21,9% | +58,6% | 22,4% | +21,9% | +58,6% |
| Industrial: eletricidade | 2,2% | -0,6% | -4,9% | 2,1% | +2,1% | -0,0% | 2,2% | -0,6% | -4,9% | 2,2% | -0,6% | -4,9% |
| Industrial: gas_natural | 9,2% | +9,2% | +11,3% | 32,9% | +32,9% | +57,7% | 9,2% | +9,2% | +11,3% | 9,2% | +9,2% | +11,3% |
| Industrial: glp | 12,8% | -12,8% | -8,6% | 10,1% | +6,6% | +31,6% | 12,8% | -12,8% | -8,6% | 12,8% | -12,8% | -8,6% |
| Industrial: lenha | 4,0% | +4,0% | +5,5% | 5,7% | -5,5% | -11,9% | 4,0% | +4,0% | +5,5% | 4,0% | +4,0% | +5,5% |
| Industrial: outros | 8,6% | -8,6% | -16,1% | 1,5% | +0,6% | +0,6% | 8,6% | -8,6% | -16,1% | 8,6% | -8,6% | -16,1% |
| Não energético: gas_natural | 63,8% | +60,8% | +183,3% | 87,7% | +87,3% | +265,7% | 63,8% | +60,8% | +183,3% | 63,8% | +60,8% | +183,3% |
| Não energético: nafta | 12,5% | +8,9% | +14,9% | 9,3% | -0,9% | -3,7% | 12,5% | +8,9% | +14,9% | 12,5% | +8,9% | +14,9% |
| Não energético: nao_energeticos_petroleo | 7,4% | -4,3% | -11,2% | 48,4% | +48,4% | +93,8% | 7,4% | -4,3% | -11,2% | 7,4% | -4,3% | -11,2% |
| Não energético: outros | 25,4% | -11,9% | -34,6% | 24,8% | -5,6% | -24,5% | 25,4% | -11,9% | -34,6% | 25,4% | -11,9% | -34,6% |
| Setor energético: cana | 4,9% | -1,8% | -12,1% | 4,9% | -1,8% | -12,1% | 5,1% | -2,0% | -11,9% | 4,9% | -1,8% | -12,1% |
| Setor energético: carvao | 10,3% | -9,0% | -12,7% | 10,3% | -9,0% | -12,7% | 10,3% | -9,0% | -12,7% | 10,3% | -9,0% | -12,7% |
| Setor energético: derivados_petroleo | 9,2% | -1,9% | +15,0% | 9,2% | -1,9% | +15,0% | 9,2% | -1,9% | +15,0% | 9,2% | -1,9% | +15,0% |
| Setor energético: eletricidade | 4,0% | +1,9% | +5,1% | 4,0% | +1,9% | +5,1% | 4,0% | +1,8% | +5,1% | 4,0% | +1,9% | +5,1% |
| Setor energético: gas_natural | 17,5% | -6,4% | +29,5% | 17,5% | -6,4% | +29,5% | 17,5% | -6,4% | +29,5% | 17,5% | -6,4% | +29,5% |
| Setor energético: oleo_diesel | 26,6% | +19,4% | +134,6% | 26,6% | +19,4% | +134,6% | 26,6% | +19,4% | +134,6% | 26,6% | +19,4% | +134,6% |
| Transportes: gás natural e eletricidade: eletricidade | 6,6% | -3,7% | -9,7% | 17,8% | +17,7% | +29,8% | 6,6% | -3,7% | -9,7% | 6,6% | -3,7% | -9,7% |
| Transportes: gás natural e eletricidade: gas_natural | 13,0% | +1,3% | +38,6% | 13,7% | -6,7% | +18,8% | 13,0% | +1,3% | +38,6% | 13,0% | +1,3% | +38,6% |
