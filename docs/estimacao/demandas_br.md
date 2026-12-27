# Estimação das demandas setoriais (gerado)

Gerado por `scripts/calibrar_demandas.py`. Dados: BEN 2026 (ano base 2025), consumo por setor e fonte; valor adicionado em volume do IBGE (tabela 1620, média anual); população do IBGE.

## 1. Elasticidade da atividade

`Δln(consumo) ~ Δln(atividade) + covid` · 2001–2025, anual, Brasil. No residencial, consumo e PIB por habitante. A dummy vale 1 em 2020 e 2021.

| setor | grupo | atividade | ε | erro-padrão | t | n |
|---|---|---|---:|---:|---:|---:|
| residencial | eletricidade | PIB per capita | 0.025 | 0.227 | 0.11 | 17 |
| residencial | glp | PIB per capita | -0.355 | 0.251 | -1.41 | 17 |
| comercial | eletricidade | VA serviços | 1.126 | 0.293 | 3.85 | 25 |
| comercial | glp | VA serviços | 3.814 | 2.157 | 1.77 | 25 |
| publico | eletricidade | VA serviços | 0.503 | 0.259 | 1.94 | 25 |
| publico | glp | VA serviços | 0.246 | 1.006 | 0.25 | 25 |

Em primeiras diferenças, a estimativa capta a resposta de curto e médio prazo; a tendência de longo prazo (eletrificação, eficiência, saída da lenha) fica na tendência calibrada no PDE.

## 2. Elasticidades usadas

Regra: a estimativa própria vale se |t| ≥ 1.7 e 0 ≤ ε ≤ 2. Senão, a literatura (eletricidade residencial: 0,539, longo prazo, Schmidt e Lima, 2004, *Revista Brasileira de Economia* 58(1)). Senão, 0 no residencial (o consumo segue os domicílios; o GLP, a população) e 1 nos demais (consumo proporcional à atividade, como o IDM, que multiplica a produção pelo consumo por unidade).

| setor | grupo | ε | origem |
|---|---|---:|---|
| residencial | eletricidade | 0.539 | literatura (Schmidt e Lima, 2004) |
| residencial | gas_natural | 0.000 | regra: segue o número de domicílios |
| residencial | glp | 0.000 | regra: segue a população |
| residencial | lenha | -1.458 | estimada em níveis, por habitante |
| residencial | outros | 0.000 | regra: segue o número de domicílios |
| comercial | eletricidade | 1.126 | estimada |
| comercial | gas_natural | 1.000 | regra: proporcional à atividade (IDM) |
| comercial | glp | 1.000 | regra: proporcional à atividade (IDM) |
| comercial | outros | 1.000 | regra: proporcional à atividade (IDM) |
| publico | eletricidade | 0.988 | estimada em níveis |
| publico | gas_natural | 1.000 | regra: proporcional à atividade (IDM) |
| publico | glp | 1.000 | regra: proporcional à atividade (IDM) |
| publico | outros | 1.000 | regra: proporcional à atividade (IDM) |
| agropecuario | eletricidade | 1.000 | regra: proporcional à atividade (IDM) |
| agropecuario | lenha | 1.000 | regra: proporcional à atividade (IDM) |
| agropecuario | oleo_diesel | 1.000 | regra: proporcional à atividade (IDM) |
| agropecuario | outros | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | cana | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | carvao | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | derivados_petroleo | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | eletricidade | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | gas_natural | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | glp | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | lenha | 1.000 | regra: proporcional à atividade (IDM) |
| industrial | outros | 1.000 | regra: proporcional à atividade (IDM) |
| nao_energetico | gas_natural | 1.000 | regra: proporcional à atividade (IDM) |
| nao_energetico | nafta | 1.000 | regra: proporcional à atividade (IDM) |
| nao_energetico | nao_energeticos_petroleo | 1.000 | regra: proporcional à atividade (IDM) |
| nao_energetico | outros | 1.000 | regra: proporcional à atividade (IDM) |
| transportes_complemento | eletricidade | 1.000 | regra: proporcional à atividade (IDM) |
| transportes_complemento | gas_natural | 1.000 | regra: proporcional à atividade (IDM) |

Lenha das casas: `ln(lenha por habitante) − 0,20·ln(preço do GLP) ~ ln(PIB per capita) + covid`, em níveis, 2002–2025: -1.46 (erro-padrão Newey-West 0.11, n = 24). A regra acima não vale para ela porque a elasticidade é negativa. Escolha e ressalvas em `coccao_residencial.md`.

Eletricidade dos prédios públicos: `ln(consumo) ~ ln(VA dos serviços) + covid`, em níveis, 2001–2025: 0.99 (erro-padrão Newey-West 0.04, n = 25). A da seção 1 é de curto prazo. Teste em `eletricidade_setores.md`.

## 3. Estoques dos edifícios

`ln(consumo) − ε·ln(atividade) ~ θ·ln(estoque) + covid`, em níveis, com ε fixo no valor da seção 2; erro-padrão Newey-West. Escolha e ressalvas em `eletricidade_edificios.md`.

| consumo | estoque | θ | erro-padrão | t | n |
|---|---|---:|---:|---:|---:|
| residencial, eletricidade | estoque de eletrodomésticos por domicílio | 0.294 | 0.032 | 9.14 | 24 |
| comercial, eletricidade | área construída comercial | 0.513 | 0.029 | 17.83 | 20 |

Na projeção, as vendas de eletrodomésticos por domicílio seguem o PIB per capita com elasticidade 1.91 (primeiras diferenças, erro-padrão 1.00, n = 25). A área comercial perde 1.5% ao ano e recebe obra nova proporcional ao valor adicionado dos serviços, com a razão de 2019–2023. Na referência, de 2025 a 2035, o estoque por domicílio cresce +1,9% ao ano e a área, +2,1%. A tendência desconta o estoque de referência em todos os anos: como ele não satura e a elasticidade das vendas é pouco precisa, só age quando um cenário se afasta da referência.

## 4. Produção dos segmentos industriais na referência

O PDE 2035 publica o consumo de energia por segmento, não a produção. A produção é o consumo dividido pelo consumo específico: o da figura 9-6 onde existe; nos demais, uma variação comum, a que faz a soma reproduzir o efeito intensidade da figura 2-3. O açúcar é o da figura 8-5. Taxas médias de 2025–2035, % ao ano; depois de 2035 continuam (açúcar: a de 2030–2035).

| segmento | consumo no PDE | consumo por unidade | produção | origem do consumo por unidade | consumo de 2025 no BEN (10³ tep) |
|---|---:|---:|---:|---|---:|
| cimento | +2,0% | -0,9% | +2,9% | figura 9-6 | 4,835 |
| ferro-gusa e aço | +2,3% | -0,3% | +2,7% | figura 9-6 | 16,043 |
| ferroligas | +2,4% | -0,5% | +2,9% | figura 9-6 | 1,876 |
| mineração e pelotização | +1,8% | -1,5% | +3,4% | resíduo | 2,621 |
| não ferrosos | +1,2% | -1,5% | +2,8% | resíduo | 5,744 |
| química | +1,9% | -1,5% | +3,5% | resíduo | 4,854 |
| açúcar (derivados da cana) | +0,3% | -0,4% | +0,8% | figura 9-6 | 19,050 |
| alimentos e bebidas, exceto derivados da cana | +2,4% | -1,5% | +4,0% | resíduo | 7,151 |
| têxtil | +2,2% | -1,5% | +3,8% | resíduo | 758 |
| papel e celulose | +2,6% | -0,4% | +3,0% | figura 9-6 | 16,367 |
| cerâmica | +1,3% | -1,5% | +2,8% | resíduo | 3,899 |
| outros | +2,0% | -1,5% | +3,6% | resíduo | 8,993 |

Média pesada pelo consumo de 2025: +2,7% ao ano, contra +2,6% do valor adicionado da transformação.

## 5. Ano base e ligações

Consumo de eletricidade fora do TDM em 2025: 57,434 mil tep. Razão carga/consumo do PDE em 2035 (2025 = 1): 1.0311.
Gás natural em 2025, milhões m³/d: consumo final do BEN 41.50; demanda de mercado 65.73, dos quais térmica 20.63 (serviço público, BEN) e não térmica 45.11 (inclui cogeração e autoprodução, que o BEN conta como transformação).
