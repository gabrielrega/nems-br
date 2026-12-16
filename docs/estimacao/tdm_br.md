# Estimação do TDM-BR (gerado)

Gerado por `scripts/calibrar_fase2.py`. Preços em R$ de 2025 (IPCA). Dados: vendas e preços
mensais por UF da ANP, PIB (IBGE, tabela 1620), população (IBGE até 2009 e PDE 2035 desde
2010), emplacamentos e frota estimada da Anfavea. Fatores de conversão: ANP, Anuário Estatístico 2026, fatores de conversão, densidades e poderes caloríficos inferiores.

## 0. Frota de veículos leves (análoga ao estoque do TDM)

Vendas: emplacamento de automóveis e comerciais leves novos por combustível, 1957–2025
(Anfavea, Anuários 2025 e 2026). Sobrevivência S(t) = 1 − exp(−exp(a + b·t)) com o `a` do
1º Inventário de Emissões por Veículos (MMA, 2011) e o `b` recalibrado na frota estimada pela
Anfavea (2016–2025): automóveis [1.798, -0.113837], comerciais leves
[1.618, -0.131358]. A frota Otto efetiva soma gasolina, etanol,
flex e 50% dos eletrificados (hipótese).

Vendas por habitante (FRT-3): `ln v = a + λ·ln v₋₁ + c·(k·exp(β·(Y − 1)) − ln p₋₁) + d·covid` · 2003–2025, anual, Brasil · n = 23
· R² = 0.9308

| termo | coeficiente | erro-padrão |
|---|---:|---:|
| a | -3.1189 | 0.5652 |
| lambda | 0.5294 | 0.0968 |
| c | 0.7944 | 0.1689 |
| k | -0.1501 | 0.1252 |
| beta | -7.5470 | 2.7114 |
| covid | -0.1238 | 0.0988 |

v: vendas de leves por habitante; p: frota de leves por habitante (FRT-2); Y: PIB per capita, 2025 = 1. O juro real (Selic deflacionada pelo IPCA) não saiu significativo numa versão log-linear e ficou de fora. Sem o termo de Gompertz (ln Y no lugar), a elasticidade-renda de longo prazo das vendas sai 5,4 e a frota explode na projeção.

Na projeção, os eletrificados vão de 11.2% das vendas de leves em 2025 a
14.8% em
2035, o que leva a frota eletrificada à participação do PDE
2035.

## 1. Intensidade de uso do ciclo Otto (análoga ao VMT por veículo do TDM)

`li ~ li1 + ly + lc + covid` · 2002–2025, anual, Brasil · n = 24 · R² = 0.8478

| termo | coeficiente | erro-padrão |
|---|---:|---:|
| Intercept | -4.3176 | 1.2500 |
| li1 | 0.3212 | 0.2119 |
| ly | 0.2396 | 0.0764 |
| lc | -0.1729 | 0.1286 |
| covid | -0.1200 | 0.0106 |

Energia Otto (gasolina C e etanol hidratado) por veículo da frota Otto efetiva. Elasticidades
de longo prazo: renda per capita 0.35; custo
-0.25. A motorização está na frota.

## 2. Demanda de diesel B

`ld ~ ld1 + lpib + lp + covid` · 2002–2025, anual, Brasil · n = 24 · R² = 0.9830

| termo | coeficiente | erro-padrão |
|---|---:|---:|
| Intercept | 1.7909 | 0.4598 |
| ld1 | 0.5552 | 0.0927 |
| lpib | 0.5971 | 0.1181 |
| lp | 0.0178 | 0.0398 |
| covid | 0.0098 | 0.0129 |

O coeficiente do preço saiu positivo e não significativo. O modelo usa zero: o diesel não
responde a preço nesta fase. Elasticidade-PIB de longo prazo: 1.34.

## 3. Escolha da frota flex (análoga ao FLEXSHR)

`logit ~ x + C(uf) + C(mes)` · 2010–2025, mensal, 27 UFs, ponderado pela energia · n = 5141

Coeficiente da diferença de preço (R$ por litro de gasolina C equivalente em energia):
**1.0737** (erro-padrão 0.1437).
No ponto médio de 2025, R$ 0,10 a mais de vantagem do etanol por litro equivalente aumenta a
participação do etanol entre os flex em cerca de 2.2
ponto percentual.

A participação `s` é a energia do etanol hidratado dividida pela energia Otto vezes a fração
flex da frota Otto efetiva (0.821 em 2025), que sai do estoque de veículos (seção 0). Teor
de anidro mês a mês pelas portarias (`VIGENCIA_ANIDRO` em `src/nemsbr/tdm/constantes.py`).

Com a amostra de 2020–2025 e a frota do PDE, o coeficiente era 0,505 (erro-padrão 0,070); o
teste retroativo mostrou que ele respondia pouco ao preço relativo de 2011–2017
(`docs/retro.md`). Na amostra 2010–2025 ele dobra e é robusto a efeitos de ano e a
tendências por UF. Os efeitos de ano mostram uma quebra de nível entre 2010 e 2011–2012 (crise
de oferta do etanol de 2011) que os preços não explicam; depois deles, ficam estáveis.

## Ano base por macrorregião (2025)

Câmbio médio de 2025: R$ 5.5879/US$. Paridade de importação implícita, R$/l:
gasolina A 2.547; diesel A 3.103.
Teor médio de anidro em 2025: 0.2825.

| região | gasolina C (mil m³) | etanol hidratado (mil m³) | diesel B (mil m³) | s flex | preço gasolina C | preço etanol |
|---|---:|---:|---:|---:|---:|---:|
| N | 3,604 | 473 | 6,925 | 0.106 | 6.604 | 5.134 |
| NE | 10,068 | 1,659 | 11,191 | 0.130 | 6.231 | 4.741 |
| CO | 4,023 | 3,405 | 10,441 | 0.463 | 6.273 | 4.346 |
| SE | 18,387 | 13,943 | 26,929 | 0.431 | 6.100 | 4.163 |
| S | 10,571 | 1,757 | 13,990 | 0.131 | 6.348 | 4.533 |

## Da ANP ao BEN

Razão entre o consumo rodoviário do BEN 2026 (ano base 2025) e a energia das vendas da ANP:
gasolina A 0.9969; etanol (anidro + hidratado)
1.0878; diesel A 0.7852; biodiesel
0.7687. No diesel, a razão é a parcela rodoviária das vendas totais.
No etanol, o BEN registra mais que as vendas das distribuidoras.
