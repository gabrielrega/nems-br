# Preço mundial do carvão

Dados e testes: `scripts/montar_base_carvao_mundial.py`. O preço mundial é o do carvão térmico da Austrália (FMI, no FRED).

## Quem segue o preço mundial

O custo variável das usinas vem do ONS, de 2013 a 2025, em R$ de 2025. Cada ano é levado a todos os seguintes por uma regra; o número é o erro médio em log.

| Usinas | Custo constante | Combustível segue o preço mundial em reais (peso 0,9) | Elasticidade medida |
|---|---:|---:|---:|
| Carvão importado: Pecém I e II, Itaqui | 0,50 | **0,09** | 0,82 |
| Carvão nacional: Jorge Lacerda A2, B e C | **0,12** | 0,48 | 0,11 |

Sem 2021 e 2022, a ordem é a mesma (0,33 contra 0,09; 0,12 contra 0,28).

**Siderurgia.** O carvão e o coque por tonelada de aço não respondem ao preço (2002–2025, em diferenças: 0,00 no ano e −0,01 no
seguinte, com erro-padrão de 0,01). A escolha entre coque e carvão vegetal também não (−0,04, com erro-padrão de 0,05). Por isso, o preço
não entra na demanda da indústria.

## O que ficou no modelo

- **ELE-12:** no Norte e no Nordeste, 90% do custo da usina a carvão segue o preço mundial em reais. No Sul, fica constante.
- **`carvao_mundial`:** o preço em relação a 2025, desde 2026 (padrão 1). De 2009 a 2025, foi de 0,69 (2020) a 3,76 (2022).
- **WHM-26:** nas rodadas ligadas, vale também a trajetória da EIA para o carvão que o Japão importa: +6% em 2030, +14% em 2035 e +23% em 2050. Com a W3
  ligada, a demanda mundial de carvão move esse preço (W3-14). Na `fase5` sozinha, ele é constante.

## Efeito

- Na referência, quase nada: essas usinas já ficam no mínimo de geração, porque o gás é mais barato.
- `carvao_mundial: 3` só encarece a tarifa residencial em 0,1%.
- `carvao_mundial: 0.6` as traz de volta em 2026 e 2035, de 76 para 1.301 MW médios; as emissões do país sobem 6 e 11 Mt de CO2.

## Limites

- O nível do custo de 2025 é o mesmo em todo o país (R$ 339/MWh), a média das dez usinas.
- A decisão é de tudo ou nada: o despacho tem um só custo para o carvão importado.
- O teste retroativo não usa o preço do carvão.
