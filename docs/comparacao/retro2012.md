# Teste retroativo desde 2012 (fase 5, etapa 1: demanda condicionada)

Gerado por `scripts/comparar_retro.py`. Leitura dos resultados em `docs/retro.md`.

Demandas setoriais e transporte rodoviário recalibrados no BEN de 2012 e rodados até 2025 com os motores realizados (`config/rodadas/retro2010.yaml`). Erros do modelo contra o BEN (consumo, 10³ tep) e contra as vendas da ANP (regiões, mil m³), 2013–2025. MAPE: erro absoluto médio; viés: erro médio com sinal.

Rodadas: sem tendência `20261222-161601-052213_retro2010`; tendência pré-amostra `20261222-161601-815212_retro2010`; sem tendência, vendas pela equação `20261222-161602-582234_retro2010`.

## Portão

Critério do plano: agregados nacionais até 3% de erro médio; setores e regiões até 10%.

| variante | agregados dentro | setores e regiões dentro | erro no ano base | portão |
|---|---:|---:|---:|---|
| sem tendência | 3 de 6 | 14 de 24 | 3e-05 | não cumprido |
| tendência pré-amostra | 4 de 6 | 12 de 24 | 3e-05 | não cumprido |
| sem tendência, vendas pela equação | 3 de 6 | 14 de 24 | 3e-05 | não cumprido |

## Agregados nacionais (consumo coberto pelo modelo)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Biomassa | 2,1% | +2,0% | +1,2% | 2,8% | -1,8% | -5,1% | 2,0% | +1,8% | +1,3% |
| Carvão e outros | 5,4% | -5,4% | -9,7% | 4,6% | +4,6% | +9,4% | 5,4% | -5,4% | -9,7% |
| Derivados de petróleo | 2,4% | +2,1% | +2,6% | 1,8% | +0,5% | +0,5% | 2,7% | +2,5% | +3,5% |
| Eletricidade | 6,4% | -6,4% | -11,5% | 1,0% | -0,5% | -0,5% | 6,4% | -6,4% | -11,5% |
| Gás natural | 6,1% | +1,9% | +17,1% | 16,1% | +16,0% | +48,0% | 6,1% | +1,9% | +17,1% |
| Consumo coberto (total) | 1,0% | -0,3% | -1,0% | 1,1% | +0,9% | +2,1% | 0,9% | -0,2% | -0,7% |

## Setores

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial | 1,4% | +1,4% | +1,9% | 4,5% | -4,3% | -6,2% | 1,4% | +1,4% | +1,9% |
| Comercial | 9,4% | -9,4% | -15,0% | 7,3% | -7,3% | -10,5% | 9,4% | -9,4% | -15,0% |
| Público | 6,7% | -6,7% | -5,5% | 3,8% | -3,4% | +1,5% | 6,7% | -6,7% | -5,5% |
| Agropecuário | 5,3% | +5,3% | +13,5% | 7,6% | +7,6% | +18,4% | 5,3% | +5,3% | +13,5% |
| Industrial | 1,4% | +1,3% | +2,0% | 5,8% | +5,8% | +11,1% | 1,4% | +1,3% | +2,0% |
| Não energético | 4,2% | +1,2% | +1,2% | 20,5% | +20,5% | +43,4% | 4,2% | +1,2% | +1,2% |
| Setor energético | 3,7% | -2,2% | +2,9% | 3,7% | -2,2% | +2,9% | 3,7% | -2,4% | +3,0% |
| Transportes: gás natural e eletricidade | 11,6% | +0,5% | +31,9% | 12,1% | -4,6% | +20,3% | 11,6% | +0,5% | +31,9% |
| Rodoviário (TDM-BR) | 3,0% | -1,7% | -7,4% | 5,0% | -4,9% | -13,2% | 2,9% | -1,3% | -6,4% |

## Indústria por segmento do BEN

O modelo calcula o consumo por grupo de fontes e o reparte pelos segmentos (DEM-10): a tendência e o efeito de preço são os do grupo de fontes, iguais em todos os segmentos.

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Indústria: cimento | 2,7% | +1,0% | -2,9% | 10,7% | -10,7% | -22,2% | 2,7% | +1,0% | -2,9% |
| Indústria: ferro-gusa e aço | 1,8% | +1,3% | +2,6% | 8,2% | +8,2% | +16,1% | 1,8% | +1,3% | +2,6% |
| Indústria: ferroligas | 5,7% | -4,5% | +3,9% | 6,7% | -6,6% | +0,3% | 5,7% | -4,5% | +3,9% |
| Indústria: mineração e pelotização | 19,2% | +18,4% | +20,8% | 21,8% | +21,0% | +27,3% | 19,2% | +18,4% | +20,8% |
| Indústria: não ferrosos | 14,4% | +14,2% | +28,0% | 16,6% | +16,5% | +33,9% | 14,4% | +14,2% | +28,0% |
| Indústria: química | 6,3% | +5,3% | +12,5% | 15,5% | +15,5% | +34,5% | 6,3% | +5,3% | +12,5% |
| Indústria: alimentos e bebidas | 2,3% | +2,3% | +2,8% | 6,8% | +6,8% | +11,8% | 2,3% | +2,3% | +2,8% |
| Indústria: têxtil | 3,4% | +2,6% | +12,2% | 12,3% | +12,3% | +32,9% | 3,4% | +2,6% | +12,2% |
| Indústria: papel e celulose | 1,4% | +0,0% | +4,5% | 6,6% | +6,6% | +18,0% | 1,4% | +0,0% | +4,5% |
| Indústria: cerâmica | 9,4% | +8,8% | +11,5% | 11,8% | +11,2% | +17,4% | 9,4% | +8,8% | +11,5% |
| Indústria: outros | 18,7% | -18,7% | -36,9% | 14,2% | -14,2% | -29,2% | 18,7% | -18,7% | -36,9% |

## Transporte rodoviário por combustível (BEN)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rodoviário: Gasolina A | 7,7% | +7,6% | -0,7% | 7,7% | +7,6% | -0,7% | 9,1% | +9,1% | +2,9% |
| Rodoviário: Etanol (anidro e hidratado) | 4,2% | -2,9% | -9,9% | 4,2% | -2,9% | -9,9% | 4,3% | -3,2% | -9,7% |
| Rodoviário: Diesel A | 6,5% | -6,5% | -10,2% | 13,0% | -13,0% | -21,6% | 6,5% | -6,5% | -10,2% |
| Rodoviário: Biodiesel | 6,5% | -6,5% | -10,2% | 13,0% | -13,0% | -21,6% | 6,5% | -6,5% | -10,2% |

## Frota de leves

Contra a frota estimada pela Anfavea (2016–2025). Com as vendas realizadas, a frota reproduz a da Anfavea por construção (as curvas de sucateamento foram calibradas nela).

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frota de leves (Anfavea) | 0,1% | +0,0% | -0,3% | 0,1% | +0,0% | -0,3% | 0,7% | +0,5% | +0,7% |

## Vendas por macrorregião (ANP)

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Norte: gasolina C | 3,6% | -2,6% | -10,1% | 3,6% | -2,6% | -10,1% | 3,1% | -1,7% | -7,8% |
| Norte: etanol hidratado | 22,8% | -22,4% | -41,3% | 22,8% | -22,4% | -41,3% | 23,9% | -23,6% | -42,7% |
| Norte: diesel B | 6,2% | -3,9% | -5,1% | 11,2% | -10,5% | -17,2% | 6,2% | -3,9% | -5,1% |
| Nordeste: gasolina C | 4,8% | -3,1% | -14,9% | 4,8% | -3,1% | -14,9% | 4,2% | -2,2% | -12,5% |
| Nordeste: etanol hidratado | 28,7% | -28,7% | -22,2% | 28,7% | -28,7% | -22,2% | 29,8% | -29,8% | -24,0% |
| Nordeste: diesel B | 3,6% | -2,5% | -5,7% | 9,3% | -9,3% | -17,7% | 3,6% | -2,5% | -5,7% |
| Centro-Oeste: gasolina C | 14,9% | +14,9% | +16,3% | 14,9% | +14,9% | +16,3% | 16,8% | +16,8% | +20,8% |
| Centro-Oeste: etanol hidratado | 22,0% | -22,0% | -29,4% | 22,0% | -22,0% | -29,4% | 23,3% | -23,3% | -31,1% |
| Centro-Oeste: diesel B | 14,4% | -14,4% | -24,9% | 20,1% | -20,1% | -34,5% | 14,4% | -14,4% | -24,9% |
| Sudeste: gasolina C | 16,9% | +16,9% | +8,9% | 16,9% | +16,9% | +8,9% | 19,0% | +19,0% | +13,5% |
| Sudeste: etanol hidratado | 12,1% | -12,1% | -12,0% | 12,1% | -12,1% | -12,0% | 13,6% | -13,6% | -14,0% |
| Sudeste: diesel B | 2,6% | +2,2% | +2,1% | 5,0% | -4,9% | -10,9% | 2,6% | +2,2% | +2,1% |
| Sul: gasolina C | 4,5% | +1,9% | -7,5% | 4,5% | +1,9% | -7,5% | 4,5% | +3,0% | -4,8% |
| Sul: etanol hidratado | 15,1% | +12,8% | +23,7% | 15,1% | +12,8% | +23,7% | 13,5% | +10,8% | +20,9% |
| Sul: diesel B | 11,2% | -11,2% | -13,6% | 17,2% | -17,2% | -24,6% | 11,2% | -11,2% | -13,6% |

## Setores por grupo de fontes

| série | MAPE (sem tendência) | viés | 2025 | MAPE (tendência pré-amostra) | viés | 2025 | MAPE (sem tendência, vendas pela equação) | viés | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Residencial: eletricidade | 8,6% | -8,6% | -16,9% | 2,7% | -2,5% | -6,2% | 8,6% | -8,6% | -16,9% |
| Residencial: gas_natural | 13,7% | -13,5% | -23,5% | 10,5% | +10,1% | +20,0% | 13,7% | -13,5% | -23,5% |
| Residencial: glp | 10,7% | +10,7% | +20,2% | 2,8% | +2,7% | +4,9% | 10,7% | +10,7% | +20,2% |
| Residencial: lenha | 16,5% | +16,5% | +39,1% | 18,3% | -16,8% | -26,6% | 16,5% | +16,5% | +39,1% |
| Residencial: outros | 35,5% | -35,5% | -53,5% | 18,8% | +18,7% | +47,0% | 35,5% | -35,5% | -53,5% |
| Comercial: eletricidade | 10,6% | -10,6% | -14,4% | 5,2% | -5,2% | -4,6% | 10,6% | -10,6% | -14,4% |
| Comercial: gas_natural | 64,6% | +64,6% | +82,0% | 19,2% | +5,3% | -21,5% | 64,6% | +64,6% | +82,0% |
| Comercial: glp | 13,9% | +1,3% | -29,6% | 14,7% | -12,6% | -47,7% | 13,9% | +1,3% | -29,6% |
| Comercial: outros | 17,4% | -17,1% | -31,6% | 47,4% | -47,4% | -74,2% | 17,4% | -17,1% | -31,6% |
| Público: eletricidade | 7,9% | -7,9% | -8,0% | 3,5% | -1,2% | +4,7% | 7,9% | -7,9% | -8,0% |
| Público: gas_natural | 101,1% | +101,1% | +548,8% | 63,5% | +60,1% | +363,1% | 101,1% | +101,1% | +548,8% |
| Público: glp | 3,7% | +1,5% | +15,8% | 38,0% | -38,0% | -56,4% | 3,7% | +1,5% | +15,8% |
| Público: outros | 100,7% | +100,7% | +32,1% | 70,9% | -70,5% | -99,0% | 100,7% | +100,7% | +32,1% |
| Agropecuário: eletricidade | 4,3% | -2,3% | +1,4% | 14,6% | +14,4% | +35,1% | 4,3% | -2,3% | +1,4% |
| Agropecuário: lenha | 2,6% | +1,1% | +11,4% | 3,4% | -2,1% | +4,9% | 2,6% | +1,1% | +11,4% |
| Agropecuário: oleo_diesel | 10,0% | +10,0% | +19,0% | 9,6% | +9,6% | +18,2% | 10,0% | +10,0% | +19,0% |
| Agropecuário: outros | 36,5% | +34,9% | +51,9% | 38,3% | -34,1% | -63,9% | 36,5% | +34,9% | +51,9% |
| Industrial: cana | 4,7% | +4,7% | +7,9% | 10,7% | +10,7% | +19,4% | 4,7% | +4,7% | +7,9% |
| Industrial: carvao | 2,7% | +0,8% | +3,7% | 11,0% | +10,9% | +23,2% | 2,7% | +0,8% | +3,7% |
| Industrial: derivados_petroleo | 20,3% | +19,8% | +54,3% | 5,4% | -5,1% | +1,8% | 20,3% | +19,8% | +54,3% |
| Industrial: eletricidade | 5,1% | -4,7% | -11,3% | 1,6% | +0,5% | -1,8% | 5,1% | -4,7% | -11,3% |
| Industrial: gas_natural | 5,6% | +5,5% | +5,1% | 31,3% | +31,3% | +55,1% | 5,6% | +5,5% | +5,1% |
| Industrial: glp | 17,0% | -17,0% | -15,9% | 8,9% | +4,6% | +28,4% | 17,0% | -17,0% | -15,9% |
| Industrial: lenha | 2,8% | +2,4% | +2,7% | 6,1% | -6,0% | -12,6% | 2,8% | +2,4% | +2,7% |
| Industrial: outros | 8,6% | -8,6% | -16,1% | 1,5% | +0,6% | +0,6% | 8,6% | -8,6% | -16,1% |
| Não energético: gas_natural | 63,8% | +60,8% | +183,3% | 87,7% | +87,3% | +265,7% | 63,8% | +60,8% | +183,3% |
| Não energético: nafta | 12,5% | +8,9% | +14,9% | 9,3% | -0,9% | -3,7% | 12,5% | +8,9% | +14,9% |
| Não energético: nao_energeticos_petroleo | 7,4% | -4,3% | -11,2% | 48,4% | +48,4% | +93,8% | 7,4% | -4,3% | -11,2% |
| Não energético: outros | 25,4% | -11,9% | -34,6% | 24,8% | -5,6% | -24,5% | 25,4% | -11,9% | -34,6% |
| Setor energético: cana | 4,8% | -1,2% | -11,3% | 4,8% | -1,2% | -11,3% | 5,0% | -1,5% | -11,2% |
| Setor energético: carvao | 10,3% | -9,0% | -12,7% | 10,3% | -9,0% | -12,7% | 10,3% | -9,0% | -12,7% |
| Setor energético: derivados_petroleo | 9,2% | -2,1% | +14,7% | 9,2% | -2,1% | +14,7% | 9,2% | -2,1% | +14,7% |
| Setor energético: eletricidade | 4,1% | +1,9% | +5,1% | 4,1% | +1,9% | +5,1% | 4,1% | +1,8% | +5,1% |
| Setor energético: gas_natural | 17,5% | -6,6% | +29,2% | 17,5% | -6,6% | +29,2% | 17,5% | -6,6% | +29,2% |
| Setor energético: oleo_diesel | 26,6% | +19,4% | +134,6% | 26,6% | +19,4% | +134,6% | 26,6% | +19,4% | +134,6% |
| Transportes: gás natural e eletricidade: eletricidade | 6,6% | -3,7% | -9,7% | 17,8% | +17,7% | +29,8% | 6,6% | -3,7% | -9,7% |
| Transportes: gás natural e eletricidade: gas_natural | 13,0% | +1,3% | +38,6% | 13,7% | -6,7% | +18,8% | 13,0% | +1,3% | +38,6% |
