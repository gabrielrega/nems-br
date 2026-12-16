# Estimação do TDM-BR (gerado)

Gerado por `scripts/calibrar_fase2.py`. Preços em R$ de 2025 (IPCA). Dados: vendas e preços
mensais por UF da ANP, PIB (IBGE, tabela 1620), população (IBGE até 2009 e PDE 2035 desde
2010), composição da frota do PDE 2035. Fatores de conversão: ANP, Anuário Estatístico 2026, fatores de conversão, densidades e poderes caloríficos inferiores.

## 1. Demanda do ciclo Otto (análoga ao VMT do TDM)

`le ~ le1 + ly + lc + covid + t` · 2002–2025, anual, Brasil · n = 23 · R² = 0.9921

| termo | coeficiente | erro-padrão |
|---|---:|---:|
| Intercept | 3.1332 | 0.7316 |
| le1 | 0.5277 | 0.1022 |
| ly | 0.6340 | 0.1153 |
| lc | -0.3195 | 0.1367 |
| covid | -0.0896 | 0.0135 |
| t | 0.0073 | 0.0029 |

Elasticidades de longo prazo: renda 1.34; custo
-0.68.

## 2. Demanda de diesel B

`ld ~ ld1 + lpib + lp + covid` · 2002–2025, anual, Brasil · n = 23 · R² = 0.9818

| termo | coeficiente | erro-padrão |
|---|---:|---:|
| Intercept | 2.1866 | 0.4652 |
| ld1 | 0.4767 | 0.0873 |
| lpib | 0.6823 | 0.1098 |
| lp | 0.0325 | 0.0408 |
| covid | 0.0154 | 0.0116 |

O coeficiente do preço saiu positivo e não significativo. O modelo usa zero: o diesel não
responde a preço nesta fase. Elasticidade-PIB de longo prazo: 1.30.

## 3. Escolha da frota flex (análoga ao FLEXSHR)

`logit ~ x + C(uf) + C(mes)` · 2010–2025, mensal, 27 UFs, ponderado pela energia · n = 5141

Coeficiente da diferença de preço (R$ por litro de gasolina C equivalente em energia):
**1.0738** (erro-padrão 0.1437).
No ponto médio de 2025, R$ 0,10 a mais de vantagem do etanol por litro equivalente aumenta a
participação do etanol entre os flex em cerca de 2.2
ponto percentual.

A participação `s` é a energia do etanol hidratado dividida pela energia Otto vezes a fração
flex da frota do ciclo Otto (0.784 em 2025). A fração flex é uma série única: a frota
circulante do Sindipeças até 2025 (aproximada, `dados/base/retro/historico_motores.yaml`) e,
depois, esse nível na proporção da frota do PDE 2035. Teor de anidro mês a mês pelas portarias
(`VIGENCIA_ANIDRO` em `src/nemsbr/tdm/constantes.py`).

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
| N | 3,604 | 473 | 6,925 | 0.111 | 6.604 | 5.134 |
| NE | 10,068 | 1,659 | 11,191 | 0.136 | 6.231 | 4.741 |
| CO | 4,023 | 3,405 | 10,441 | 0.484 | 6.273 | 4.346 |
| SE | 18,387 | 13,943 | 26,929 | 0.452 | 6.100 | 4.163 |
| S | 10,571 | 1,757 | 13,990 | 0.137 | 6.348 | 4.533 |

## Da ANP ao BEN

Razão entre o consumo rodoviário do BEN 2026 (ano base 2025) e a energia das vendas da ANP:
gasolina A 0.9969; etanol (anidro + hidratado)
1.0878; diesel A 0.7852; biodiesel
0.7687. No diesel, a razão é a parcela rodoviária das vendas totais.
No etanol, o BEN registra mais que as vendas das distribuidoras.
