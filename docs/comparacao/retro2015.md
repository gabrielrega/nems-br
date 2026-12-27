# Teste retroativo desde 2015 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2015 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2016–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261227-135942-379940_retro2010`; tendência pré-amostra `20261227-135943-522641_retro2010`; sem tendência, vendas pela equação `20261227-135944-675135_retro2010`; sem tendência, diesel sem preço `20261227-135945-830312_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 3 de 6 | 20 de 24 | 4e-05 | não cumprido |
| tendência pré-amostra | 3 de 6 | 20 de 24 | 4e-05 | não cumprido |
| sem tendência, vendas pela equação | 3 de 6 | 20 de 24 | 4e-05 | não cumprido |
| sem tendência, diesel sem preço | 2 de 6 | 19 de 24 | 4e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Biomassa | 3,3% | +3,1% | +0,6% | 4,1% | -1,2% | -7,0% | 3,2% | +3,0% | +0,9% | 3,4% | +3,3% | +1,2% |
| Carvão e outros | 3,6% | -3,2% | -6,6% | 7,7% | +7,7% | +13,2% | 3,6% | -3,2% | -6,6% | 3,6% | -3,2% | -6,6% |
| Derivados de petróleo | 2,6% | +2,0% | +0,7% | 2,6% | +2,1% | +1,0% | 2,6% | +2,3% | +1,3% | 3,3% | +3,1% | +3,3% |
| Eletricidade | 0,7% | +0,1% | -0,8% | 1,7% | +1,5% | +2,0% | 0,7% | +0,1% | -0,8% | 0,7% | +0,1% | -0,8% |
| Gás natural | 8,6% | +5,3% | +21,2% | 10,0% | +6,9% | +25,0% | 8,6% | +5,3% | +21,2% | 8,6% | +5,3% | +21,2% |
| Consumo coberto (total) | 1,7% | +1,6% | +0,8% | 1,8% | +1,8% | +1,4% | 1,7% | +1,7% | +1,1% | 2,1% | +2,1% | +1,9% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial | 1,8% | -1,0% | -2,9% | 1,4% | -0,6% | -1,3% | 1,8% | -1,0% | -2,9% | 1,8% | -1,0% | -2,9% |
| Comercial | 4,9% | +4,9% | +3,4% | 6,1% | +6,1% | +5,9% | 4,9% | +4,9% | +3,4% | 4,9% | +4,9% | +3,4% |
| Público | 3,9% | +1,9% | +9,2% | 3,3% | +0,2% | +6,8% | 3,9% | +1,9% | +9,2% | 3,9% | +1,9% | +9,2% |
| Agropecuário | 2,5% | +1,6% | +9,2% | 2,7% | +1,9% | +10,0% | 2,5% | +1,6% | +9,2% | 2,5% | +1,6% | +9,2% |
| Industrial | 2,9% | +2,9% | +3,9% | 2,4% | +2,4% | +3,3% | 2,9% | +2,9% | +3,9% | 2,9% | +2,9% | +3,9% |
| Não energético | 4,2% | -0,3% | +0,6% | 7,9% | +7,1% | +15,9% | 4,2% | -0,3% | +0,6% | 4,2% | -0,3% | +0,6% |
| Setor energético | 7,1% | +7,1% | +12,7% | 7,1% | +7,1% | +12,7% | 6,9% | +6,9% | +13,0% | 7,1% | +7,1% | +12,7% |
| Transportes: gás natural e eletricidade | 15,7% | -9,7% | +21,5% | 34,1% | -34,1% | -30,9% | 15,7% | -9,7% | +21,5% | 15,7% | -9,7% | +21,5% |
| Rodoviário (TDM-BR) | 4,1% | -0,0% | -6,6% | 4,1% | -0,0% | -6,6% | 3,9% | +0,2% | -5,8% | 2,9% | +1,4% | -3,1% |

## Indústria por segmento do BEN

O modelo calcula o consumo por grupo de fontes e o reparte pelos segmentos (DEM-10): a tendência e o efeito de preço são os do grupo de fontes, iguais em todos os segmentos.

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Indústria: cimento | 2,8% | -1,0% | -4,9% | 10,0% | -10,0% | -20,0% | 2,8% | -1,0% | -4,9% | 2,8% | -1,0% | -4,9% |
| Indústria: ferro-gusa e aço | 3,7% | +3,7% | +4,8% | 12,5% | +12,5% | +21,6% | 3,7% | +3,7% | +4,8% | 3,7% | +3,7% | +4,8% |
| Indústria: ferroligas | 4,8% | +0,1% | +8,6% | 4,6% | -4,1% | +0,9% | 4,8% | +0,1% | +8,6% | 4,8% | +0,1% | +8,6% |
| Indústria: mineração e pelotização | 24,2% | +24,2% | +20,6% | 23,3% | +23,3% | +19,7% | 24,2% | +24,2% | +20,6% | 24,2% | +24,2% | +20,6% |
| Indústria: não ferrosos | 11,2% | +5,8% | +15,9% | 10,6% | +4,6% | +14,2% | 11,2% | +5,8% | +15,9% | 11,2% | +5,8% | +15,9% |
| Indústria: química | 7,8% | +7,0% | +13,7% | 10,0% | +9,4% | +18,7% | 7,8% | +7,0% | +13,7% | 7,8% | +7,0% | +13,7% |
| Indústria: alimentos e bebidas | 1,8% | +1,8% | +2,1% | 4,2% | -4,2% | -8,5% | 1,8% | +1,8% | +2,1% | 1,8% | +1,8% | +2,1% |
| Indústria: têxtil | 4,4% | +3,8% | +13,0% | 5,6% | +5,3% | +16,1% | 4,4% | +3,8% | +13,0% | 4,4% | +3,8% | +13,0% |
| Indústria: papel e celulose | 1,9% | -1,0% | +3,7% | 1,8% | +0,2% | +6,1% | 1,9% | -1,0% | +3,7% | 1,9% | -1,0% | +3,7% |
| Indústria: cerâmica | 5,2% | +3,9% | +4,2% | 4,0% | +1,4% | +0,2% | 5,2% | +3,9% | +4,2% | 5,2% | +3,9% | +4,2% |
| Indústria: outros | 6,5% | +3,4% | -6,9% | 6,4% | +3,2% | -6,9% | 6,5% | +3,4% | -6,9% | 6,5% | +3,4% | -6,9% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 6,2% | -0,2% | -10,0% | 6,2% | -0,2% | -10,0% | 5,5% | +0,7% | -7,5% | 6,2% | -0,2% | -10,0% |
| Rodoviário: Etanol (anidro e hidratado) | 6,1% | +5,1% | -1,7% | 6,1% | +5,1% | -1,7% | 5,7% | +4,8% | -1,0% | 6,1% | +5,1% | -1,7% |
| Rodoviário: Diesel A | 4,8% | -1,8% | -6,8% | 4,8% | -1,8% | -6,8% | 4,8% | -1,8% | -6,8% | 2,3% | +1,1% | +0,2% |
| Rodoviário: Biodiesel | 4,8% | -1,8% | -6,8% | 4,8% | -1,8% | -6,8% | 4,8% | -1,8% | -6,8% | 2,3% | +1,1% | +0,2% |

## Frota de leves

Contra a frota estimada pela Anfavea (2016–2025). Com as vendas realizadas, a frota reproduz a da Anfavea por construção (as curvas de sucateamento foram calibradas nela).

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frota de leves (Anfavea) | 0,1% | +0,0% | -0,3% | 0,1% | +0,0% | -0,3% | 0,5% | -0,1% | +0,4% | 0,1% | +0,0% | -0,3% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 4,6% | +4,2% | -0,7% | 4,6% | +4,2% | -0,7% | 4,7% | +4,7% | +1,4% | 4,6% | +4,2% | -0,7% |
| Norte: etanol hidratado | 18,0% | +17,6% | -2,1% | 18,0% | +17,6% | -2,1% | 17,4% | +16,7% | -2,5% | 18,0% | +17,6% | -2,1% |
| Norte: diesel B | 9,9% | +9,5% | +18,1% | 9,9% | +9,5% | +18,1% | 9,9% | +9,5% | +18,1% | 12,7% | +12,7% | +26,7% |
| Nordeste: gasolina C | 9,0% | +8,9% | +1,9% | 9,0% | +8,9% | +1,9% | 9,6% | +9,6% | +4,3% | 9,0% | +8,9% | +1,9% |
| Nordeste: etanol hidratado | 34,8% | +34,0% | +64,3% | 34,8% | +34,0% | +64,3% | 34,0% | +32,9% | +63,5% | 34,8% | +34,0% | +64,3% |
| Nordeste: diesel B | 6,8% | -0,4% | -8,8% | 6,8% | -0,4% | -8,8% | 6,8% | -0,4% | -8,8% | 4,4% | +2,9% | -1,7% |
| Centro-Oeste: gasolina C | 6,4% | +4,2% | -0,1% | 6,4% | +4,2% | -0,1% | 6,4% | +5,3% | +3,1% | 6,4% | +4,2% | -0,1% |
| Centro-Oeste: etanol hidratado | 5,9% | +0,7% | -6,5% | 5,9% | +0,7% | -6,5% | 6,7% | -0,2% | -6,9% | 5,9% | +0,7% | -6,5% |
| Centro-Oeste: diesel B | 7,1% | +0,6% | -6,4% | 7,1% | +0,6% | -6,4% | 7,1% | +0,6% | -6,4% | 4,8% | +3,2% | -0,5% |
| Sudeste: gasolina C | 8,4% | -3,6% | -17,0% | 8,4% | -3,6% | -17,0% | 7,5% | -2,4% | -14,1% | 8,4% | -3,6% | -17,0% |
| Sudeste: etanol hidratado | 8,5% | +7,7% | +6,5% | 8,5% | +7,7% | +6,5% | 8,5% | +6,8% | +6,0% | 8,5% | +7,7% | +6,5% |
| Sudeste: diesel B | 4,0% | -0,3% | -4,7% | 4,0% | -0,3% | -4,7% | 4,0% | -0,3% | -4,7% | 2,8% | +2,8% | +2,6% |
| Sul: gasolina C | 7,1% | -5,9% | -16,7% | 7,1% | -5,9% | -16,7% | 6,4% | -5,3% | -14,7% | 7,1% | -5,9% | -16,7% |
| Sul: etanol hidratado | 47,4% | +47,4% | +53,0% | 47,4% | +47,4% | +53,0% | 46,0% | +46,0% | +52,3% | 47,4% | +47,4% | +53,0% |
| Sul: diesel B | 7,2% | -7,2% | -12,8% | 7,2% | -7,2% | -12,8% | 7,2% | -7,2% | -12,8% | 4,8% | -4,8% | -6,1% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 | MAPE (sem tendência, diesel sem preço) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 1,3% | +0,1% | -1,9% | 1,4% | +1,1% | -0,1% | 1,3% | +0,1% | -1,9% | 1,3% | +0,1% | -1,9% |
| Residencial: gas_natural | 17,9% | -17,9% | -24,4% | 5,8% | -4,0% | +0,4% | 17,9% | -17,9% | -24,4% | 17,9% | -17,9% | -24,4% |
| Residencial: glp | 1,0% | +0,4% | +0,9% | 3,3% | +3,3% | +6,3% | 1,0% | +0,4% | +0,9% | 1,0% | +0,4% | +0,9% |
| Residencial: lenha | 4,9% | -0,4% | -2,1% | 11,9% | -9,2% | -17,8% | 4,9% | -0,4% | -2,1% | 4,9% | -0,4% | -2,1% |
| Residencial: outros | 23,6% | -23,6% | -39,5% | 21,7% | +21,7% | +41,9% | 23,6% | -23,6% | -39,5% | 23,6% | -23,6% | -39,5% |
| Comercial: eletricidade | 6,8% | +6,8% | +7,7% | 8,8% | +8,8% | +11,3% | 6,8% | +6,8% | +7,7% | 6,8% | +6,8% | +7,7% |
| Comercial: gas_natural | 10,0% | +2,5% | +6,7% | 36,7% | -36,3% | -58,1% | 10,0% | +2,5% | +6,7% | 10,0% | +2,5% | +6,7% |
| Comercial: glp | 13,5% | -10,9% | -36,9% | 13,0% | +4,6% | -14,1% | 13,5% | -10,9% | -36,9% | 13,5% | -10,9% | -36,9% |
| Comercial: outros | 12,9% | -12,9% | -24,5% | 34,5% | -34,5% | -57,1% | 12,9% | -12,9% | -24,5% | 12,9% | -12,9% | -24,5% |
| Público: eletricidade | 3,7% | +1,4% | +7,8% | 4,6% | +2,9% | +10,7% | 3,7% | +1,4% | +7,8% | 3,7% | +1,4% | +7,8% |
| Público: gas_natural | 121,4% | +121,1% | +525,6% | 42,4% | +36,1% | +202,0% | 121,4% | +121,1% | +525,6% | 121,4% | +121,1% | +525,6% |
| Público: glp | 4,2% | +0,7% | +15,2% | 39,5% | -39,5% | -56,6% | 4,2% | +0,7% | +15,2% | 4,2% | +0,7% | +15,2% |
| Público: outros | 72,8% | +70,1% | -0,8% | 78,2% | -51,5% | -98,1% | 72,8% | +70,1% | -0,8% | 72,8% | +70,1% | -0,8% |
| Agropecuário: eletricidade | 4,7% | -3,3% | +1,5% | 14,6% | +13,1% | +33,9% | 4,7% | -3,3% | +1,5% | 4,7% | -3,3% | +1,5% |
| Agropecuário: lenha | 3,6% | +2,5% | +12,5% | 4,0% | -3,7% | +0,5% | 3,6% | +2,5% | +12,5% | 3,6% | +2,5% | +12,5% |
| Agropecuário: oleo_diesel | 4,0% | +3,4% | +10,9% | 2,4% | +0,4% | +5,3% | 4,0% | +3,4% | +10,9% | 4,0% | +3,4% | +10,9% |
| Agropecuário: outros | 21,8% | -21,8% | -12,8% | 67,3% | -67,3% | -84,9% | 21,8% | -21,8% | -12,8% | 21,8% | -21,8% | -12,8% |
| Industrial: cana | 4,9% | +4,9% | +7,2% | 2,6% | -2,5% | -6,1% | 4,9% | +4,9% | +7,2% | 4,9% | +4,9% | +7,2% |
| Industrial: carvao | 6,8% | +6,8% | +8,8% | 22,8% | +22,8% | +39,3% | 6,8% | +6,8% | +8,8% | 6,8% | +6,8% | +8,8% |
| Industrial: derivados_petroleo | 22,5% | +22,5% | +51,9% | 5,6% | +5,0% | +16,0% | 22,5% | +22,5% | +51,9% | 22,5% | +22,5% | +51,9% |
| Industrial: eletricidade | 3,7% | -3,7% | -7,4% | 4,3% | -4,3% | -8,5% | 3,7% | -3,7% | -7,4% | 3,7% | -3,7% | -7,4% |
| Industrial: gas_natural | 8,8% | +8,8% | +8,3% | 17,2% | +17,2% | +23,7% | 8,8% | +8,8% | +8,3% | 8,8% | +8,8% | +8,3% |
| Industrial: glp | 3,4% | -1,4% | +3,7% | 21,8% | +21,8% | +50,9% | 3,4% | -1,4% | +3,7% | 3,4% | -1,4% | +3,7% |
| Industrial: lenha | 2,1% | +1,0% | +2,2% | 8,5% | -8,2% | -14,4% | 2,1% | +1,0% | +2,2% | 2,1% | +1,0% | +2,2% |
| Industrial: outros | 9,0% | -9,0% | -14,3% | 5,0% | -5,0% | -7,2% | 9,0% | -9,0% | -14,3% | 9,0% | -9,0% | -14,3% |
| Não energético: gas_natural | 57,1% | +47,1% | +140,4% | 54,0% | +41,7% | +125,5% | 57,1% | +47,1% | +140,4% | 57,1% | +47,1% | +140,4% |
| Não energético: nafta | 13,0% | +9,2% | +16,0% | 7,7% | -1,0% | -2,6% | 13,0% | +9,2% | +16,0% | 13,0% | +9,2% | +16,0% |
| Não energético: nao_energeticos_petroleo | 8,3% | -3,1% | -10,1% | 23,8% | +23,1% | +38,4% | 8,3% | -3,1% | -10,1% | 8,3% | -3,1% | -10,1% |
| Não energético: outros | 33,5% | -28,8% | -43,2% | 26,9% | -19,8% | -27,3% | 33,5% | -28,8% | -43,2% | 33,5% | -28,8% | -43,2% |
| Setor energético: cana | 6,2% | +4,0% | -5,7% | 6,2% | +4,0% | -5,7% | 5,9% | +3,8% | -5,1% | 6,2% | +4,0% | -5,7% |
| Setor energético: carvao | 7,4% | -4,2% | -5,2% | 7,4% | -4,2% | -5,2% | 7,4% | -4,2% | -5,2% | 7,4% | -4,2% | -5,2% |
| Setor energético: derivados_petroleo | 18,1% | +17,0% | +33,8% | 18,1% | +17,0% | +33,8% | 18,1% | +17,0% | +33,8% | 18,1% | +17,0% | +33,8% |
| Setor energético: eletricidade | 6,5% | +6,4% | +8,3% | 6,5% | +6,4% | +8,3% | 6,5% | +6,3% | +8,4% | 6,5% | +6,4% | +8,3% |
| Setor energético: gas_natural | 20,7% | +7,9% | +48,7% | 20,7% | +7,9% | +48,7% | 20,7% | +7,9% | +48,7% | 20,7% | +7,9% | +48,7% |
| Setor energético: oleo_diesel | 54,5% | +54,5% | +181,0% | 54,5% | +54,5% | +181,0% | 54,5% | +54,5% | +181,0% | 54,5% | +54,5% | +181,0% |
| Transportes: gás natural e eletricidade: eletricidade | 6,0% | +5,1% | -1,2% | 9,5% | +9,4% | +6,2% | 6,0% | +5,1% | -1,2% | 6,0% | +5,1% | -1,2% |
| Transportes: gás natural e eletricidade: gas_natural | 17,6% | -10,9% | +25,2% | 38,6% | -38,6% | -36,9% | 17,6% | -10,9% | +25,2% | 17,6% | -10,9% | +25,2% |
