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

Regra: a estimativa própria vale se |t| ≥ 1.7 e 0 ≤ ε ≤ 2. Senão, a literatura (eletricidade residencial: 0,539, longo prazo, Schmidt e Lima, 2004, *Revista Brasileira de Economia* 58(1)). Senão, 0 no residencial (o consumo segue os domicílios) e 1 nos demais (consumo proporcional à atividade, como o IDM, que multiplica a produção pelo consumo por unidade).

| setor | grupo | ε | origem |
|---|---|---:|---|
| residencial | eletricidade | 0.539 | literatura (Schmidt e Lima, 2004) |
| residencial | gas_natural | 0.000 | regra: segue o número de domicílios |
| residencial | glp | 0.000 | regra: segue o número de domicílios |
| residencial | lenha | 0.000 | regra: lenha não responde à renda (a queda está na tendência) |
| residencial | outros | 0.000 | regra: segue o número de domicílios |
| comercial | eletricidade | 1.126 | estimada |
| comercial | gas_natural | 1.000 | regra: proporcional à atividade (IDM) |
| comercial | glp | 1.000 | regra: proporcional à atividade (IDM) |
| comercial | outros | 1.000 | regra: proporcional à atividade (IDM) |
| publico | eletricidade | 0.503 | estimada |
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

## 3. Indústria por segmento

Produção: BEN, tabela 7.8 (mil t), e PIM-PF do IBGE (índice). O consumo por unidade é o consumo total do segmento no BEN dividido pela produção. A classe é a do valor adicionado do PDE 2035 que move o segmento na projeção (hipótese: o PDE não lista os segmentos de cada classe).

| segmento | consumo em 2025 (10³ tep) | produção 2025/2010 | consumo por unidade 2025/2010 | tep/t em 2025 | classe do PDE |
|---|---:|---:|---:|---:|---|
| Cimento | 4,835 | 1.13 | 1.00 | 0.072 | transformação intensiva |
| Ferro-gusa e aço | 16,043 | 1.01 | 0.96 | 0.480 | transformação intensiva |
| Ferroligas | 1,876 | 1.18 | 0.94 | 1.440 | transformação intensiva |
| Mineração e pelotização | 2,621 | 0.99 | 0.83 | – | extrativa |
| Não ferrosos e outros da metalurgia | 5,744 | 0.72 | 1.23 | 1.371 | transformação intensiva |
| Química | 4,854 | 0.98 | 0.90 | – | transformação intensiva |
| Alimentos e bebidas | 26,201 | 0.99 | 1.14 | – | demais da transformação |
| Têxtil | 758 | 0.61 | 1.02 | – | demais da transformação |
| Papel e celulose | 16,367 | 1.71 | 0.94 | 0.401 | transformação intensiva |
| Cerâmica | 3,899 | 0.98 | 0.89 | – | transformação intensiva |
| Outras indústrias | 8,993 | 0.86 | 1.52 | – | demais da transformação |

## 4. Ano base e ligações

Consumo de eletricidade fora do TDM em 2025: 57,434 mil tep. Razão carga/consumo do PDE em 2035 (2025 = 1): 1.0311.
Gás natural em 2025, milhões m³/d: consumo final do BEN 41.50; demanda de mercado 65.73, dos quais térmica 12.00 (PDE, figura 7-6) e não térmica 53.73 (inclui cogeração e autoprodução, que o BEN conta como transformação).
